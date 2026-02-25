from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.schemas import WorkflowCreate, WorkflowUpdate
from app.services.audit import log_audit
from app.services.workflow import execute_workflow
from bson import ObjectId
from datetime import datetime, timezone

router = APIRouter(prefix="/api/workflows", tags=["workflows"])

def ser(w):
    w["id"] = str(w["_id"])
    del w["_id"]
    return w

@router.get("/")
async def list_workflows(user=Depends(get_current_user)):
    db = get_db()
    wfs = await db.workflow_templates.find().to_list(100)
    return [ser(w) for w in wfs]

@router.get("/{wf_id}")
async def get_workflow(wf_id: str, user=Depends(get_current_user)):
    db = get_db()
    w = await db.workflow_templates.find_one({"_id": ObjectId(wf_id)})
    if not w:
        raise HTTPException(404, "Workflow not found")
    return ser(w)

@router.post("/")
async def create_workflow(body: WorkflowCreate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    doc = body.model_dump()
    doc["created_by"] = user["id"]
    doc["created_at"] = datetime.now(timezone.utc)
    doc["steps"] = [s if isinstance(s, dict) else s for s in doc.get("steps", [])]
    result = await db.workflow_templates.insert_one(doc)
    wid = str(result.inserted_id)
    await log_audit(user["id"], "WORKFLOW_CREATED", body.name, "workflow", wid,
                    user_name=user["name"], user_role=user["role"], entity_name=body.name, request=request)
    doc["id"] = wid
    del doc["_id"]
    return doc

@router.put("/{wf_id}")
async def update_workflow(wf_id: str, body: WorkflowUpdate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    updates = body.model_dump(exclude_none=True)
    if "steps" in updates:
        updates["steps"] = [s if isinstance(s, dict) else s for s in updates["steps"]]
    await db.workflow_templates.update_one({"_id": ObjectId(wf_id)}, {"$set": updates})
    await log_audit(user["id"], "WORKFLOW_UPDATED", f"Workflow {wf_id}", "workflow", wf_id,
                    user_name=user["name"], user_role=user["role"], request=request)
    return {"ok": True}

@router.delete("/{wf_id}")
async def delete_workflow(wf_id: str, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    await db.workflow_templates.delete_one({"_id": ObjectId(wf_id)})
    await log_audit(user["id"], "WORKFLOW_DELETED", f"Workflow {wf_id}", "workflow", wf_id,
                    user_name=user["name"], user_role=user["role"], request=request)
    return {"ok": True}

@router.post("/{wf_id}/trigger/{quote_id}")
async def trigger_workflow(wf_id: str, quote_id: str, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    q = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not q:
        raise HTTPException(404, "Quote not found")
    pid = await execute_workflow(q, user)
    return {"ok": True, "projectId": pid}
