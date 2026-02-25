from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings
from app.core.database import get_db
from bson import ObjectId

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_scheme = HTTPBearer()

# System roles (seeded, cannot be deleted)
SYSTEM_ROLES = ["admin", "sales_lead", "sales_rep", "engineering", "finance", "viewer"]

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security_scheme)):
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    db = get_db()
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    user["id"] = str(user["_id"])
    del user["_id"]
    del user["password_hash"]
    return user

async def get_role_permissions(role_name: str) -> dict:
    """Fetch permissions for a role from the roles collection."""
    db = get_db()
    role_doc = await db.roles.find_one({"name": role_name})
    if not role_doc:
        return {}
    return role_doc.get("permissions", {})

async def check_permission(user: dict, resource: str, action: str) -> bool:
    """Check if user has permission for resource.action. Admin always has full access."""
    if user["role"] == "admin":
        return True
    perms = await get_role_permissions(user["role"])
    res_perms = perms.get(resource, {})
    val = res_perms.get(action, False)
    if isinstance(val, bool):
        return val
    if val in ("all", "own", "assigned", "team"):
        return True
    return False

def require_roles(*roles):
    """Legacy role checker — still works, checks role name."""
    async def role_checker(user=Depends(get_current_user)):
        if user["role"] == "admin":
            return user
        if user["role"] not in roles:
            # Also check dynamic permissions
            raise HTTPException(status_code=403, detail=f"Requires one of: {', '.join(roles)}")
        return user
    return role_checker

def require_permission(resource: str, action: str):
    """New permission-based access control."""
    async def perm_checker(user=Depends(get_current_user)):
        has_perm = await check_permission(user, resource, action)
        if not has_perm:
            raise HTTPException(status_code=403, detail=f"No permission: {resource}.{action}")
        return user
    return perm_checker
