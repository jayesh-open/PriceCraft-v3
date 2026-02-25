from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.schemas import RoleUpdate
from app.services.audit import log_audit
from bson import ObjectId

router = APIRouter(prefix="/api/users", tags=["users"])

def ser(u):
    return {"id": str(u["_id"]), "name": u["name"], "email": u["email"], "role": u["role"], "avatar": u.get("avatar", ""), "created_at": u.get("created_at")}

@router.get("/me")
async def get_me(user=Depends(get_current_user)):
    return user

@router.get("/")
async def list_users(user=Depends(get_current_user)):
    db = get_db()
    users = await db.users.find({}, {"password_hash": 0}).to_list(500)
    return [ser(u) for u in users]

@router.put("/{user_id}/role")
async def update_role(user_id: str, body: RoleUpdate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    role_exists = await db.roles.find_one({"name": body.role})
    if not role_exists:
        raise HTTPException(400, f"Role '{body.role}' does not exist")
    old_user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not old_user:
        raise HTTPException(404, "User not found")
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"role": body.role}})
    await log_audit(user["id"], "ROLE_UPDATED", f"User {old_user['name']} role: {old_user['role']} → {body.role}",
                    "user", user_id, user_name=user["name"], user_role=user["role"],
                    entity_name=old_user["name"], request=request,
                    changes=[{"field": "role", "fieldLabel": "Role", "oldValue": old_user["role"], "newValue": body.role}])
    return {"ok": True}
