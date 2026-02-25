from fastapi import APIRouter, Depends
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.schemas import DashboardConfigUpdate

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

DEFAULT_WIDGETS = {
    "admin": ["revenue_pipeline", "lead_funnel", "quote_summary", "pending_approvals", "my_tasks", "project_status", "tat_report", "exception_report", "team_performance", "contract_status"],
    "sales_lead": ["revenue_pipeline", "lead_funnel", "quote_summary", "pending_approvals", "my_tasks", "project_status", "tat_report", "team_performance", "contract_status"],
    "sales_rep": ["revenue_pipeline", "lead_funnel", "quote_summary", "my_tasks", "contract_status"],
    "engineering": ["my_tasks", "project_status"],
    "finance": ["revenue_pipeline", "quote_summary", "pending_approvals", "exception_report", "revenue_forecast", "contract_status"],
    "viewer": ["quote_summary", "project_status"],
    "implementation_manager": ["my_tasks", "project_status", "tat_report"],
}

@router.get("/")
async def get_dashboard_data(user=Depends(get_current_user)):
    db = get_db()
    uid = user["id"]
    role = user["role"]

    # Quote stats
    pipeline = [{"$group": {"_id": "$status", "count": {"$sum": 1}, "totalACV": {"$sum": {"$ifNull": [{"$arrayElemAt": [{"$objectToArray": {"$ifNull": ["$firstYearACV", {}]}}, 0]}, 0]}}}}]
    q_stats = {}
    async for doc in db.quotes.aggregate(pipeline):
        q_stats[doc["_id"]] = doc["count"]
    total_quotes = sum(q_stats.values())

    # Lead stats
    l_pipeline = [{"$group": {"_id": "$status", "count": {"$sum": 1}}}]
    l_stats = {}
    async for doc in db.leads.aggregate(l_pipeline):
        l_stats[doc["_id"]] = doc["count"]

    # Revenue from approved quotes
    approved = await db.quotes.find({"status": "approved"}).to_list(1000)
    revenue_approved = 0
    revenue_pipeline_val = 0
    for q in approved:
        fy = q.get("firstYearACV", {})
        if isinstance(fy, dict):
            revenue_approved += fy.get("floor", 0)
    pending = await db.quotes.find({"status": "pending_approval"}).to_list(1000)
    for q in pending:
        fy = q.get("firstYearACV", {})
        if isinstance(fy, dict):
            revenue_pipeline_val += fy.get("floor", 0)

    # My tasks
    all_projects = await db.projects.find().to_list(500)
    my_tasks = []
    overdue_count = 0
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for p in all_projects:
        for t in p.get("tasks", []):
            if t.get("assignee") == uid and t.get("status") != "done":
                t["projectName"] = p.get("name", "")
                my_tasks.append(t)
                if t.get("dueDate") and t["dueDate"] < today:
                    overdue_count += 1

    # Project stats
    active_projects = sum(1 for p in all_projects if p.get("status") == "active")
    project_summaries = []
    for p in all_projects[:10]:
        ms = p.get("milestones", [])
        done = sum(1 for m in ms if m.get("status") == "done")
        project_summaries.append({"name": p.get("name", ""), "total": len(ms), "done": done, "pct": int(done / len(ms) * 100) if ms else 0})

    # Pending approvals for this user
    pending_for_me = []
    if role in ("admin", "sales_lead", "finance"):
        for q in pending:
            comps = q.get("componentApprovals", [])
            for c in comps:
                if c.get("requiredRole") == role and c.get("status") == "pending":
                    pending_for_me.append({"quoteId": str(q["_id"]), "client": q.get("clientName", ""), "component": c["component"]})
            if not comps:
                pending_for_me.append({"quoteId": str(q["_id"]), "client": q.get("clientName", ""), "component": None})

    return {
        "quoteStats": q_stats,
        "totalQuotes": total_quotes,
        "leadStats": l_stats,
        "totalLeads": sum(l_stats.values()),
        "revenueApproved": revenue_approved,
        "revenuePipeline": revenue_pipeline_val,
        "myTasks": my_tasks[:20],
        "myTaskCount": len(my_tasks),
        "overdueCount": overdue_count,
        "activeProjects": active_projects,
        "projectSummaries": project_summaries,
        "pendingForMe": pending_for_me,
        "pendingApprovalCount": len(pending_for_me),
    }

@router.get("/badge-counts")
async def get_badge_counts(user=Depends(get_current_user)):
    db = get_db()
    uid = user["id"]
    role = user["role"]

    pending_approvals = 0
    if role in ("admin", "sales_lead", "finance"):
        pending_approvals = await db.quotes.count_documents({"status": "pending_approval"})

    # My pending tasks
    all_proj = await db.projects.find({}, {"tasks": 1}).to_list(500)
    pending_tasks = 0
    for p in all_proj:
        for t in p.get("tasks", []):
            if t.get("assignee") == uid and t.get("status") not in ("done",):
                pending_tasks += 1

    new_leads = await db.leads.count_documents({"status": "new"})
    pending_quotes = await db.quotes.count_documents({"status": "pending_approval"})
    my_projects = 0
    for p in all_proj:
        for t in p.get("tasks", []):
            if t.get("assignee") == uid:
                my_projects += 1
                break

    total_pending = pending_approvals + pending_tasks
    return {
        "pendingActions": total_pending,
        "approvals": pending_approvals,
        "quotes": pending_quotes,
        "projects": my_projects,
        "leads": new_leads,
        "tasks": pending_tasks,
    }

@router.get("/pending-actions")
async def get_pending_actions(user=Depends(get_current_user)):
    db = get_db()
    uid = user["id"]
    role = user["role"]

    items = {"approvals": [], "tasks": [], "leads": [], "revisions": []}

    # Pending approvals
    if role in ("admin", "sales_lead", "finance"):
        pending = await db.quotes.find({"status": "pending_approval"}).to_list(100)
        for q in pending:
            items["approvals"].append({"id": str(q["_id"]), "type": "quote_approval", "title": f"Approve: {q.get('clientName','')} - {q.get('product','')}", "date": q.get("submitted_at")})

    # My tasks
    projects = await db.projects.find().to_list(500)
    for p in projects:
        for t in p.get("tasks", []):
            if t.get("assignee") == uid and t.get("status") not in ("done",):
                items["tasks"].append({"id": t.get("id", ""), "type": "task", "title": t.get("title", ""), "dueDate": t.get("dueDate"), "project": p.get("name", ""), "priority": t.get("priority", "medium")})

    # New leads assigned to me
    leads = await db.leads.find({"assigned_to": uid, "status": "new"}).to_list(50)
    for l in leads:
        items["leads"].append({"id": str(l["_id"]), "type": "lead", "title": f"New lead: {l.get('companyName','')}", "date": l.get("created_at")})

    # Revision requests on my quotes
    revisions = await db.quotes.find({"status": "revision_requested", "created_by": uid}).to_list(50)
    for r in revisions:
        items["revisions"].append({"id": str(r["_id"]), "type": "revision", "title": f"Revision: {r.get('clientName','')}", "notes": r.get("revision_notes", "")})

    total = sum(len(v) for v in items.values())
    return {"total": total, **items}

@router.get("/config")
async def get_dashboard_config(user=Depends(get_current_user)):
    db = get_db()
    cfg = await db.dashboard_configs.find_one({"user_id": user["id"]})
    if cfg:
        cfg["id"] = str(cfg["_id"])
        del cfg["_id"]
        return cfg
    defaults = DEFAULT_WIDGETS.get(user["role"], DEFAULT_WIDGETS.get("viewer", []))
    return {"user_id": user["id"], "widgets": [{"id": w, "position": i, "size": "medium", "visible": True} for i, w in enumerate(defaults)]}

@router.put("/config")
async def update_dashboard_config(body: DashboardConfigUpdate, user=Depends(get_current_user)):
    db = get_db()
    doc = {"user_id": user["id"], "widgets": [w.model_dump() for w in body.widgets]}
    await db.dashboard_configs.update_one({"user_id": user["id"]}, {"$set": doc}, upsert=True)
    return {"ok": True}
