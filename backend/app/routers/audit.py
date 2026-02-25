from fastapi import APIRouter, Depends, Query
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from typing import Optional

router = APIRouter(prefix="/api/audit-log", tags=["audit"])

@router.get("/")
async def list_audit_log(
    action: Optional[str] = None,
    entity_type: Optional[str] = None,
    user_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(100, le=500),
    skip: int = 0,
    user=Depends(require_roles("admin", "sales_lead"))
):
    db = get_db()
    query = {}
    if action:
        query["action"] = action
    if entity_type:
        query["entity_type"] = entity_type
    if user_id:
        query["user_id"] = user_id
    if search:
        query["$or"] = [
            {"details": {"$regex": search, "$options": "i"}},
            {"user_name": {"$regex": search, "$options": "i"}},
            {"entity_name": {"$regex": search, "$options": "i"}},
            {"action": {"$regex": search, "$options": "i"}},
        ]

    total = await db.audit_log.count_documents(query)
    logs = await db.audit_log.find(query).sort("timestamp", -1).skip(skip).limit(limit).to_list(limit)
    for l in logs:
        l["id"] = str(l["_id"])
        del l["_id"]
    return {"total": total, "logs": logs}

@router.get("/actions")
async def list_action_types(user=Depends(require_roles("admin"))):
    db = get_db()
    actions = await db.audit_log.distinct("action")
    return actions

@router.get("/entity-types")
async def list_entity_types(user=Depends(require_roles("admin"))):
    db = get_db()
    types = await db.audit_log.distinct("entity_type")
    return types
