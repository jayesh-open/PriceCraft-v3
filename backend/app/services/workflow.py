"""
Workflow Engine — triggers automated actions when quotes are approved.
Creates projects, milestones, and tasks from workflow templates.
"""
from datetime import datetime, timezone, timedelta
from app.core.database import get_db
from app.services.audit import log_audit
import uuid

async def execute_workflow(quote: dict, user: dict):
    """Find and execute matching workflow templates for an approved quote."""
    db = get_db()
    product = quote.get("product", "")

    # Find matching workflow template
    template = await db.workflow_templates.find_one({
        "trigger": "quote_approved",
        "$or": [{"product": product}, {"product": ""}, {"product": None}],
        "isDefault": True
    })
    if not template:
        template = await db.workflow_templates.find_one({"trigger": "quote_approved", "isDefault": True})
    if not template:
        return None

    steps = template.get("steps", [])
    if not steps:
        return None

    today = datetime.now(timezone.utc)
    today_str = today.strftime("%Y-%m-%d")
    project_doc = None
    milestones = []
    tasks = []
    milestone_map = {}  # step name -> milestone id

    for step in sorted(steps, key=lambda s: s.get("order", 0)):
        action = step.get("action", "")
        due_offset = step.get("dueDaysFromTrigger", 0)
        due_date = (today + timedelta(days=due_offset)).strftime("%Y-%m-%d")

        if action == "create_project":
            project_doc = {
                "name": f"{quote.get('clientName', 'Client')} - {product}",
                "clientName": quote.get("clientName", ""),
                "quoteId": str(quote.get("_id", quote.get("id", ""))),
                "status": "active",
                "created_by": user["id"],
                "created_at": today,
                "startDate": today_str,
                "endDate": (today + timedelta(days=90)).strftime("%Y-%m-%d"),
                "milestones": [],
                "tasks": [],
                "workflowId": str(template.get("_id", "")),
            }

        elif action == "create_milestone" and project_doc is not None:
            ms_id = str(uuid.uuid4())[:8]
            duration = step.get("durationDays", 14)
            end_date = (today + timedelta(days=due_offset + duration)).strftime("%Y-%m-%d")
            ms = {
                "id": ms_id,
                "name": step.get("name", "Milestone"),
                "startDate": due_date,
                "endDate": end_date,
                "status": "todo",
                "assignee": None,
            }
            # Try to find a user with the matching role to assign
            if step.get("assignRole"):
                assignee = await db.users.find_one({"role": step["assignRole"]})
                if assignee:
                    ms["assignee"] = str(assignee["_id"])
            milestones.append(ms)
            milestone_map[step.get("name", "")] = ms_id

        elif action == "create_task" and project_doc is not None:
            task_ms = step.get("milestone", "")
            ms_id = milestone_map.get(task_ms, milestones[0]["id"] if milestones else "m1")
            task = {
                "id": str(uuid.uuid4())[:8],
                "title": step.get("name", "Task"),
                "milestoneId": ms_id,
                "assignee": None,
                "status": "todo",
                "priority": step.get("priority", "medium"),
                "dueDate": due_date,
                "created_at": today.isoformat(),
            }
            if step.get("assignRole"):
                assignee = await db.users.find_one({"role": step["assignRole"]})
                if assignee:
                    task["assignee"] = str(assignee["_id"])
            tasks.append(task)

    if project_doc:
        project_doc["milestones"] = milestones
        project_doc["tasks"] = tasks
        result = await db.projects.insert_one(project_doc)
        project_id = str(result.inserted_id)
        await log_audit(
            user_id=user["id"], action="PROJECT_AUTO_CREATED",
            details=f"Auto-created from approved quote: {quote.get('clientName', '')}",
            entity_type="project", entity_id=project_id,
            user_name=user.get("name", ""), user_role=user.get("role", ""),
            entity_name=project_doc["name"]
        )
        return project_id
    return None
