from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.database import get_db
from app.core.security import get_current_user, require_roles, SYSTEM_ROLES
from app.models.schemas import RoleCreate, RoleUpdateBody
from app.services.audit import log_audit
from bson import ObjectId

router = APIRouter(prefix="/api/roles", tags=["roles"])

def ser(r):
    r["id"] = str(r["_id"])
    del r["_id"]
    return r

@router.get("/")
async def list_roles(user=Depends(get_current_user)):
    db = get_db()
    roles = await db.roles.find().sort("name", 1).to_list(100)
    return [ser(r) for r in roles]

@router.get("/{role_id}")
async def get_role(role_id: str, user=Depends(get_current_user)):
    db = get_db()
    r = await db.roles.find_one({"_id": ObjectId(role_id)})
    if not r:
        raise HTTPException(404, "Role not found")
    return ser(r)

@router.post("/")
async def create_role(body: RoleCreate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    existing = await db.roles.find_one({"name": body.name})
    if existing:
        raise HTTPException(400, f"Role '{body.name}' already exists")
    doc = body.model_dump()
    doc["is_system"] = False
    doc["created_by"] = user["id"]
    doc["created_at"] = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    result = await db.roles.insert_one(doc)
    role_id = str(result.inserted_id)
    await log_audit(user["id"], "ROLE_CREATED", f"Created role: {body.label}",
                    "role", role_id, user_name=user["name"], user_role=user["role"],
                    entity_name=body.label, request=request)
    doc["id"] = role_id
    del doc["_id"]
    return doc

@router.put("/{role_id}")
async def update_role(role_id: str, body: RoleUpdateBody, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    existing = await db.roles.find_one({"_id": ObjectId(role_id)})
    if not existing:
        raise HTTPException(404, "Role not found")
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(400, "Nothing to update")
    await db.roles.update_one({"_id": ObjectId(role_id)}, {"$set": updates})
    await log_audit(user["id"], "ROLE_UPDATED", f"Updated role: {existing['label']}",
                    "role", role_id, user_name=user["name"], user_role=user["role"],
                    entity_name=existing["label"], request=request)
    return {"ok": True}

@router.delete("/{role_id}")
async def delete_role(role_id: str, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    existing = await db.roles.find_one({"_id": ObjectId(role_id)})
    if not existing:
        raise HTTPException(404, "Role not found")
    if existing.get("is_system", False):
        raise HTTPException(400, "Cannot delete system roles")
    # Check no users have this role
    user_count = await db.users.count_documents({"role": existing["name"]})
    if user_count > 0:
        raise HTTPException(400, f"Cannot delete: {user_count} users have this role. Reassign them first.")
    await db.roles.delete_one({"_id": ObjectId(role_id)})
    await log_audit(user["id"], "ROLE_DELETED", f"Deleted role: {existing['label']}",
                    "role", role_id, user_name=user["name"], user_role=user["role"],
                    entity_name=existing["label"], request=request)
    return {"ok": True}
