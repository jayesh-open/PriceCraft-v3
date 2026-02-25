from fastapi import APIRouter, HTTPException, Request
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token
from app.models.schemas import RegisterRequest, LoginRequest, TokenResponse
from app.services.audit import log_audit
from datetime import datetime, timezone

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, request: Request):
    db = get_db()
    existing = await db.users.find_one({"email": req.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    # Validate role exists
    role_doc = await db.roles.find_one({"name": req.role})
    if not role_doc:
        raise HTTPException(status_code=400, detail=f"Invalid role: {req.role}")
    avatar = "".join([w[0].upper() for w in req.name.split()[:2]])
    user_doc = {
        "name": req.name, "email": req.email,
        "password_hash": hash_password(req.password),
        "role": req.role, "avatar": avatar,
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    token = create_access_token({"sub": user_id, "role": req.role})
    await log_audit(user_id, "USER_REGISTERED", f"New user: {req.name} ({req.role})",
                    "user", user_id, request.client.host, req.name, req.role, request=request)
    return TokenResponse(access_token=token, user={"id": user_id, "name": req.name, "email": req.email, "role": req.role, "avatar": avatar})

@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, request: Request):
    db = get_db()
    user = await db.users.find_one({"email": req.email})
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user_id = str(user["_id"])
    token = create_access_token({"sub": user_id, "role": user["role"]})
    await log_audit(user_id, "USER_LOGIN", f"Login: {user['name']}",
                    "user", user_id, request.client.host, user["name"], user["role"], request=request)
    return TokenResponse(access_token=token, user={"id": user_id, "name": user["name"], "email": user["email"], "role": user["role"], "avatar": user.get("avatar", "")})
