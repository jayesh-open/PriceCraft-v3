from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.schemas import QuoteCreate, QuoteUpdate, ApprovalAction, RejectAction
from app.services.calculator import calc_quote, validate_custom_pricing
from app.services.audit import log_audit, log_audit_with_diff
from app.services.workflow import execute_workflow
from bson import ObjectId
from datetime import datetime, timezone
import copy

router = APIRouter(prefix="/api/quotes", tags=["quotes"])

def ser(q):
    q["id"] = str(q["_id"])
    del q["_id"]
    return q

@router.get("/")
async def list_quotes(user=Depends(get_current_user)):
    db = get_db()
    role = user["role"]
    if role in ("admin", "sales_lead", "finance", "viewer"):
        quotes = await db.quotes.find().sort("created_at", -1).to_list(1000)
    elif role == "engineering":
        quotes = await db.quotes.find({"assignedEngineering": user["id"]}).sort("created_at", -1).to_list(1000)
    else:
        quotes = await db.quotes.find({"created_by": user["id"]}).sort("created_at", -1).to_list(1000)
    return [ser(q) for q in quotes]

@router.get("/{quote_id}")
async def get_quote(quote_id: str, user=Depends(get_current_user)):
    db = get_db()
    q = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not q:
        raise HTTPException(404, "Quote not found")
    return ser(q)

@router.post("/")
async def create_quote(body: QuoteCreate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    doc = body.model_dump()
    doc["status"] = "draft"
    doc["created_by"] = user["id"]
    doc["created_by_name"] = user["name"]
    doc["created_at"] = datetime.now(timezone.utc)
    doc["updated_at"] = datetime.now(timezone.utc)
    doc["componentApprovals"] = []
    doc["firstYearACV"] = None
    doc["recurringACV"] = None

    # If from a lead, link it
    if doc.get("leadId"):
        await db.leads.update_one({"_id": ObjectId(doc["leadId"])}, {"$set": {"status": "quote_created", "quoteId": None}})

    result = await db.quotes.insert_one(doc)
    qid = str(result.inserted_id)

    # Link back to lead
    if doc.get("leadId"):
        await db.leads.update_one({"_id": ObjectId(doc["leadId"])}, {"$set": {"quoteId": qid}})

    await log_audit(user["id"], "QUOTE_CREATED", f"Quote for {body.clientName} ({body.product})",
                    "quote", qid, user_name=user["name"], user_role=user["role"],
                    entity_name=f"{body.clientName} - {body.product}", request=request)
    doc["id"] = qid
    del doc["_id"]
    return doc

@router.put("/{quote_id}")
async def update_quote(quote_id: str, body: QuoteUpdate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    existing = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not existing:
        raise HTTPException(404, "Quote not found")
    if existing["created_by"] != user["id"] and user["role"] not in ("admin", "sales_lead"):
        raise HTTPException(403, "Cannot edit another user's quote")
    old_doc = copy.deepcopy(existing)
    old_doc["_id"] = str(old_doc["_id"])
    updates = body.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.quotes.update_one({"_id": ObjectId(quote_id)}, {"$set": updates})
    new_doc = {**old_doc, **updates}
    await log_audit_with_diff(user, "QUOTE_UPDATED", "quote", quote_id, old_doc, new_doc,
                               request=request, entity_name=f"{existing['clientName']} - {existing['product']}")
    return {"ok": True}

@router.post("/{quote_id}/submit")
async def submit_quote(quote_id: str, request: Request, user=Depends(get_current_user)):
    db = get_db()
    q = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not q:
        raise HTTPException(404, "Quote not found")

    pc = await db.pricing_config.find_one({"product": q["product"]})
    ar = await db.approval_rules.find_one({"product": q["product"]})

    new_status = "pending_approval"
    auto_approved = False
    calc_result = None
    component_approvals = []

    if pc and ar:
        calc_result = calc_quote(q, pc)
        # Build component approvals from rules
        comp_rules = ar.get("componentApprovals", {})
        if q.get("customPricing") and comp_rules:
            for comp_id, rule in comp_rules.items():
                if comp_id in (q.get("customPricing") or {}):
                    component_approvals.append({
                        "component": comp_id,
                        "requiredRole": rule.get("approverRole", "admin"),
                        "required": rule.get("required", True),
                        "status": "pending",
                        "approvedBy": None, "approvedAt": None
                    })

        if not q.get("customPricing"):
            if ar.get("autoApproveAboveFloor", True):
                new_status = "approved"
                auto_approved = True
        else:
            val = validate_custom_pricing(q["customPricing"], calc_result, ar)
            if val["auto_approved"] and not val["needs_approval"]:
                new_status = "approved"
                auto_approved = True

    update_fields = {
        "status": new_status,
        "submitted_at": datetime.now(timezone.utc),
        "componentApprovals": component_approvals,
    }
    if calc_result:
        update_fields["firstYearACV"] = calc_result.get("firstYearACV")
        update_fields["recurringACV"] = calc_result.get("recurringACV")

    if auto_approved:
        update_fields["approved_by"] = "system"
        update_fields["approved_at"] = datetime.now(timezone.utc)
        update_fields["approval_notes"] = "Auto-approved per pricing rules"

    await db.quotes.update_one({"_id": ObjectId(quote_id)}, {"$set": update_fields})
    action = "QUOTE_AUTO_APPROVED" if auto_approved else "QUOTE_SUBMITTED"
    await log_audit(user["id"], action, f"{q['clientName']} - {'auto-approved' if auto_approved else 'submitted for approval'}",
                    "quote", quote_id, user_name=user["name"], user_role=user["role"],
                    entity_name=f"{q['clientName']} - {q['product']}", request=request)

    # If auto-approved, trigger workflow
    if auto_approved:
        q["_id"] = ObjectId(quote_id)
        await execute_workflow(q, user)

    return {"ok": True, "status": new_status, "auto_approved": auto_approved}

@router.post("/{quote_id}/approve")
async def approve_quote(quote_id: str, body: ApprovalAction, request: Request, user=Depends(get_current_user)):
    db = get_db()
    q = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not q:
        raise HTTPException(404, "Quote not found")
    if q["status"] not in ("pending_approval",):
        raise HTTPException(400, "Quote is not pending approval")

    # Component-level approval
    if body.component:
        comp_approvals = q.get("componentApprovals", [])
        updated = False
        for ca in comp_approvals:
            if ca["component"] == body.component:
                ca["status"] = "approved"
                ca["approvedBy"] = user["id"]
                ca["approvedAt"] = datetime.now(timezone.utc).isoformat()
                updated = True
        if updated:
            all_done = all(c["status"] == "approved" for c in comp_approvals if c.get("required", True))
            update = {"componentApprovals": comp_approvals}
            if all_done:
                update["status"] = "approved"
                update["approved_by"] = user["id"]
                update["approved_by_name"] = user["name"]
                update["approved_at"] = datetime.now(timezone.utc)
                update["approval_notes"] = body.notes or ""
            await db.quotes.update_one({"_id": ObjectId(quote_id)}, {"$set": update})
            await log_audit(user["id"], "COMPONENT_APPROVED", f"{body.component} approved for {q['clientName']}",
                            "quote", quote_id, user_name=user["name"], user_role=user["role"],
                            entity_name=f"{q['clientName']} - {q['product']}", request=request)
            if all_done:
                await execute_workflow(q, user)
            return {"ok": True, "all_approved": all_done}

    # Full quote approval
    await db.quotes.update_one({"_id": ObjectId(quote_id)}, {"$set": {
        "status": "approved", "approved_by": user["id"], "approved_by_name": user["name"],
        "approved_at": datetime.now(timezone.utc), "approval_notes": body.notes or ""
    }})
    await log_audit(user["id"], "QUOTE_APPROVED", q["clientName"],
                    "quote", quote_id, user_name=user["name"], user_role=user["role"],
                    entity_name=f"{q['clientName']} - {q['product']}", request=request)
    await execute_workflow(q, user)
    return {"ok": True}

@router.post("/{quote_id}/reject")
async def reject_quote(quote_id: str, body: RejectAction, request: Request, user=Depends(get_current_user)):
    db = get_db()
    q = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not q:
        raise HTTPException(404, "Quote not found")
    await db.quotes.update_one({"_id": ObjectId(quote_id)}, {"$set": {
        "status": "rejected", "rejected_by": user["id"], "rejected_by_name": user["name"],
        "rejected_at": datetime.now(timezone.utc), "rejection_reason": body.reason
    }})
    await log_audit(user["id"], "QUOTE_REJECTED", f"{q['clientName']}: {body.reason}",
                    "quote", quote_id, user_name=user["name"], user_role=user["role"],
                    entity_name=f"{q['clientName']} - {q['product']}", request=request)
    return {"ok": True}

@router.post("/{quote_id}/revision")
async def request_revision(quote_id: str, body: ApprovalAction, request: Request, user=Depends(get_current_user)):
    db = get_db()
    q = await db.quotes.find_one({"_id": ObjectId(quote_id)})
    if not q:
        raise HTTPException(404, "Quote not found")
    await db.quotes.update_one({"_id": ObjectId(quote_id)}, {"$set": {
        "status": "revision_requested", "revision_by": user["id"],
        "revision_notes": body.notes or "", "revision_at": datetime.now(timezone.utc)
    }})
    await log_audit(user["id"], "REVISION_REQUESTED", q["clientName"],
                    "quote", quote_id, user_name=user["name"], user_role=user["role"],
                    entity_name=f"{q['clientName']} - {q['product']}", request=request)
    return {"ok": True}
