from fastapi import APIRouter, Depends, HTTPException, Request, Header
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.core.config import settings
from app.models.schemas import LeadCreate, LeadUpdate, LeadIntegrationConfig
from app.services.audit import log_audit
from bson import ObjectId
from datetime import datetime, timezone
from typing import Optional

router = APIRouter(prefix="/api/leads", tags=["leads"])

def ser(d):
    d["id"] = str(d["_id"])
    del d["_id"]
    return d

@router.get("/")
async def list_leads(user=Depends(get_current_user)):
    db = get_db()
    role = user["role"]
    if role in ("admin", "sales_lead"):
        leads = await db.leads.find().sort("created_at", -1).to_list(1000)
    else:
        leads = await db.leads.find({"assigned_to": user["id"]}).sort("created_at", -1).to_list(1000)
    return [ser(l) for l in leads]

@router.get("/{lead_id}")
async def get_lead(lead_id: str, user=Depends(get_current_user)):
    db = get_db()
    l = await db.leads.find_one({"_id": ObjectId(lead_id)})
    if not l:
        raise HTTPException(404, "Lead not found")
    return ser(l)

@router.post("/")
async def create_lead(body: LeadCreate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    doc = body.model_dump()
    doc["status"] = "new"
    doc["assigned_to"] = doc.pop("assignedTo", None) or user["id"]
    doc["quoteId"] = None
    doc["created_at"] = datetime.now(timezone.utc)
    doc["updated_at"] = datetime.now(timezone.utc)
    result = await db.leads.insert_one(doc)
    lid = str(result.inserted_id)
    await log_audit(user["id"], "LEAD_CREATED", f"Lead: {body.companyName}",
                    "lead", lid, user_name=user["name"], user_role=user["role"],
                    entity_name=body.companyName, request=request)
    doc["id"] = lid
    del doc["_id"]
    return doc

@router.put("/{lead_id}")
async def update_lead(lead_id: str, body: LeadUpdate, request: Request, user=Depends(get_current_user)):
    db = get_db()
    existing = await db.leads.find_one({"_id": ObjectId(lead_id)})
    if not existing:
        raise HTTPException(404, "Lead not found")
    updates = body.model_dump(exclude_none=True)
    if "assignedTo" in updates:
        updates["assigned_to"] = updates.pop("assignedTo")
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.leads.update_one({"_id": ObjectId(lead_id)}, {"$set": updates})
    await log_audit(user["id"], "LEAD_UPDATED", f"Updated lead: {existing['companyName']}",
                    "lead", lead_id, user_name=user["name"], user_role=user["role"],
                    entity_name=existing["companyName"], request=request)
    return {"ok": True}

@router.post("/{lead_id}/convert")
async def convert_lead_to_quote(lead_id: str, request: Request, user=Depends(get_current_user)):
    """Convert a lead into a draft quote."""
    db = get_db()
    lead = await db.leads.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(404, "Lead not found")
    if lead.get("quoteId"):
        raise HTTPException(400, "Lead already has a quote")
    # Create a draft quote from lead
    quote_doc = {
        "clientName": lead["companyName"],
        "product": lead.get("productInterest", ""),
        "status": "draft",
        "created_by": user["id"],
        "created_by_name": user["name"],
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "leadId": lead_id,
        "numBanks": 0, "erp": "NA", "erpIntegrationType": "NA", "erpCustomDays": 0,
        "initialSetup": "No", "setupDays": 0, "monthlyInvoices": 0,
        "numUsers": 0, "monthlyTransactions": 0, "paymentFrequency": "monthly",
        "customPricing": None, "componentApprovals": [],
    }
    result = await db.quotes.insert_one(quote_doc)
    qid = str(result.inserted_id)
    await db.leads.update_one({"_id": ObjectId(lead_id)}, {"$set": {"status": "quote_created", "quoteId": qid}})
    await log_audit(user["id"], "LEAD_CONVERTED", f"Converted lead {lead['companyName']} to quote",
                    "lead", lead_id, user_name=user["name"], user_role=user["role"],
                    entity_name=lead["companyName"], request=request)
    return {"ok": True, "quoteId": qid}

# ── Webhooks (no auth — use secret key) ──
async def _create_lead_from_webhook(data: dict, source: str, integration: dict):
    db = get_db()
    mapping = integration.get("fieldMapping", {})
    doc = {
        "companyName": data.get(mapping.get("company", "company"), data.get("company", "Unknown")),
        "contactName": data.get(mapping.get("name", "name"), data.get("name", "")),
        "email": data.get(mapping.get("email", "email"), data.get("email", "")),
        "phone": data.get(mapping.get("phone", "phone"), data.get("phone", "")),
        "source": source,
        "sourceId": data.get("id", ""),
        "productInterest": integration.get("defaultProduct", ""),
        "status": "new",
        "assigned_to": integration.get("defaultAssignee"),
        "notes": f"Auto-created from {source} webhook",
        "quoteId": None,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    result = await db.leads.insert_one(doc)
    return str(result.inserted_id)

@router.post("/webhook/unbounce")
async def webhook_unbounce(request: Request, x_webhook_secret: Optional[str] = Header(None)):
    db = get_db()
    integration = await db.lead_integrations.find_one({"type": "unbounce", "enabled": True})
    if not integration:
        raise HTTPException(404, "Unbounce integration not configured")
    if x_webhook_secret != integration.get("secretKey", settings.WEBHOOK_SECRET):
        raise HTTPException(403, "Invalid webhook secret")
    data = await request.json()
    lead_id = await _create_lead_from_webhook(data, "unbounce", integration)
    return {"ok": True, "leadId": lead_id}

@router.post("/webhook/google-sheets")
async def webhook_google_sheets(request: Request, x_webhook_secret: Optional[str] = Header(None)):
    db = get_db()
    integration = await db.lead_integrations.find_one({"type": "google_sheets", "enabled": True})
    if not integration:
        raise HTTPException(404, "Google Sheets integration not configured")
    if x_webhook_secret != integration.get("secretKey", settings.WEBHOOK_SECRET):
        raise HTTPException(403, "Invalid webhook secret")
    data = await request.json()
    lead_id = await _create_lead_from_webhook(data, "google_sheets", integration)
    return {"ok": True, "leadId": lead_id}

@router.post("/webhook/generic")
async def webhook_generic(request: Request, x_webhook_secret: Optional[str] = Header(None)):
    db = get_db()
    integration = await db.lead_integrations.find_one({"type": "generic", "enabled": True})
    if not integration:
        raise HTTPException(404, "Generic webhook not configured")
    if x_webhook_secret != integration.get("secretKey", settings.WEBHOOK_SECRET):
        raise HTTPException(403, "Invalid webhook secret")
    data = await request.json()
    lead_id = await _create_lead_from_webhook(data, "generic_webhook", integration)
    return {"ok": True, "leadId": lead_id}

# ── Integration Config ──
@router.get("/integrations")
async def list_integrations(user=Depends(require_roles("admin"))):
    db = get_db()
    intgs = await db.lead_integrations.find().to_list(20)
    return [ser(i) for i in intgs]

@router.put("/integrations/{intg_type}")
async def update_integration(intg_type: str, body: LeadIntegrationConfig, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    doc = body.model_dump()
    doc["type"] = intg_type
    if not doc.get("secretKey"):
        import secrets
        doc["secretKey"] = secrets.token_urlsafe(32)
    await db.lead_integrations.update_one({"type": intg_type}, {"$set": doc}, upsert=True)
    await log_audit(user["id"], "INTEGRATION_UPDATED", f"Updated {intg_type} integration",
                    "integration", intg_type, user_name=user["name"], user_role=user["role"],
                    entity_name=intg_type, request=request)
    return {"ok": True}
