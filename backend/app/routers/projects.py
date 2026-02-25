from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.schemas import ProjectCreate, MilestoneUpdate, TaskCreate, TaskUpdate
from app.services.audit import log_audit
from bson import ObjectId
from datetime import datetime, timezone
import uuid

router = APIRouter(prefix="/api/projects", tags=["projects"])

def ser(p):
    p["id"] = str(p["_id"])
    del p["_id"]
    return p

@router.get("/")
async def list_projects(user=Depends(get_current_user)):
    db = get_db()
    role = user["role"]
    if role in ("admin", "sales_lead", "viewer"):
        projects = await db.projects.find().sort("created_at", -1).to_list(500)
    else:
        uid = user["id"]
        projects = await db.projects.find({"$or": [{"created_by": uid}, {"milestones.assignee": uid}, {"tasks.assignee": uid}]}).sort("created_at", -1).to_list(500)
    return [ser(p) for p in projects]

@router.get("/{project_id}")
async def get_project(project_id: str, user=Depends(get_current_user)):
    db = get_db()
    p = await db.projects.find_one({"_id": ObjectId(project_id)})
    if not p:
        raise HTTPException(404, "Project not found")
    return ser(p)

@router.post("/")
async def create_project(body: ProjectCreate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    doc = body.model_dump()
    for m in doc.get("milestones", []):
        m["id"] = str(uuid.uuid4())[:8]
    doc["tasks"] = []
    doc["status"] = "active"
    doc["created_by"] = user["id"]
    doc["created_at"] = datetime.now(timezone.utc)
    result = await db.projects.insert_one(doc)
    pid = str(result.inserted_id)
    await log_audit(user["id"], "PROJECT_CREATED", body.name, "project", pid,
                    user_name=user["name"], user_role=user["role"], entity_name=body.name, request=request)
    doc["id"] = pid
    del doc["_id"]
    return doc

@router.put("/{project_id}/milestones/{milestone_id}")
async def update_milestone(project_id: str, milestone_id: str, body: MilestoneUpdate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    updates = {}
    for field, val in body.model_dump(exclude_none=True).items():
        updates[f"milestones.$.{field}"] = val
    if not updates:
        raise HTTPException(400, "Nothing to update")
    result = await db.projects.update_one({"_id": ObjectId(project_id), "milestones.id": milestone_id}, {"$set": updates})
    if result.modified_count == 0:
        raise HTTPException(404, "Milestone not found")
    await log_audit(user["id"], "MILESTONE_UPDATED", f"Milestone {milestone_id}",
                    "milestone", milestone_id, user_name=user["name"], user_role=user["role"], request=request)
    return {"ok": True}

@router.post("/{project_id}/tasks")
async def add_task(project_id: str, body: TaskCreate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    task = body.model_dump()
    task["id"] = str(uuid.uuid4())[:8]
    task["status"] = "todo"
    task["created_at"] = datetime.now(timezone.utc).isoformat()
    result = await db.projects.update_one({"_id": ObjectId(project_id)}, {"$push": {"tasks": task}})
    if result.modified_count == 0:
        raise HTTPException(404, "Project not found")
    await log_audit(user["id"], "TASK_CREATED", task["title"], "task", task["id"],
                    user_name=user["name"], user_role=user["role"], entity_name=task["title"], request=request)
    return task

@router.put("/{project_id}/tasks/{task_id}")
async def update_task(project_id: str, task_id: str, body: TaskUpdate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    updates = {}
    for field, val in body.model_dump(exclude_none=True).items():
        updates[f"tasks.$.{field}"] = val
    if not updates:
        raise HTTPException(400, "Nothing to update")
    result = await db.projects.update_one({"_id": ObjectId(project_id), "tasks.id": task_id}, {"$set": updates})
    if result.modified_count == 0:
        raise HTTPException(404, "Task not found")
    await log_audit(user["id"], "TASK_UPDATED", f"Task {task_id}",
                    "task", task_id, user_name=user["name"], user_role=user["role"], request=request)
    return {"ok": True}
