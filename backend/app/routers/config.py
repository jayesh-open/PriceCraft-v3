from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.schemas import PricingConfigUpdate, ApprovalRulesUpdate, LineItemCreate
from app.services.audit import log_audit, log_audit_with_diff
from bson import ObjectId
import copy

router = APIRouter(prefix="/api/config", tags=["config"])

# ── Pricing Config ──
@router.get("/pricing/{product}")
async def get_pricing_config(product: str, user=Depends(get_current_user)):
    db = get_db()
    doc = await db.pricing_config.find_one({"product": product}, {"_id": 0})
    if not doc:
        raise HTTPException(404, f"No pricing config for {product}")
    return doc

@router.get("/pricing")
async def list_pricing_configs(user=Depends(get_current_user)):
    db = get_db()
    return await db.pricing_config.find({}, {"_id": 0}).to_list(50)

@router.put("/pricing/{product}")
async def update_pricing_config(product: str, body: PricingConfigUpdate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    old = await db.pricing_config.find_one({"product": product})
    doc = body.model_dump()
    doc["product"] = product
    # Convert LineItem models to dicts
    doc["lineItems"] = [li if isinstance(li, dict) else li for li in doc.get("lineItems", [])]
    await db.pricing_config.update_one({"product": product}, {"$set": doc}, upsert=True)
    await log_audit(user["id"], "PRICING_UPDATED", f"Pricing config updated for {product}",
                    "config", product, user_name=user["name"], user_role=user["role"],
                    entity_name=product, request=request)
    return {"ok": True}

@router.post("/pricing/{product}/line-items")
async def add_line_item(product: str, body: LineItemCreate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    item = body.model_dump()
    result = await db.pricing_config.update_one(
        {"product": product},
        {"$push": {"lineItems": item}}
    )
    if result.modified_count == 0:
        raise HTTPException(404, f"Product {product} not found")
    await log_audit(user["id"], "LINE_ITEM_ADDED", f"Added '{body.label}' to {product}",
                    "config", product, user_name=user["name"], user_role=user["role"],
                    entity_name=f"{product} - {body.label}", request=request)
    return {"ok": True}

@router.delete("/pricing/{product}/line-items/{item_id}")
async def remove_line_item(product: str, item_id: str, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    result = await db.pricing_config.update_one(
        {"product": product},
        {"$pull": {"lineItems": {"id": item_id}}}
    )
    if result.modified_count == 0:
        raise HTTPException(404, "Line item not found")
    await log_audit(user["id"], "LINE_ITEM_REMOVED", f"Removed line item '{item_id}' from {product}",
                    "config", product, user_name=user["name"], user_role=user["role"],
                    entity_name=product, request=request)
    return {"ok": True}

# ── Approval Rules ──
@router.get("/rules/{product}")
async def get_approval_rules(product: str, user=Depends(get_current_user)):
    db = get_db()
    doc = await db.approval_rules.find_one({"product": product}, {"_id": 0})
    if not doc:
        raise HTTPException(404, f"No rules for {product}")
    return doc

@router.get("/rules")
async def list_approval_rules(user=Depends(get_current_user)):
    db = get_db()
    return await db.approval_rules.find({}, {"_id": 0}).to_list(50)

@router.put("/rules/{product}")
async def update_approval_rules(product: str, body: ApprovalRulesUpdate, request: Request, user=Depends(require_roles("admin"))):
    db = get_db()
    doc = body.model_dump()
    doc["product"] = product
    # Serialize componentApprovals
    if "componentApprovals" in doc:
        doc["componentApprovals"] = {k: (v if isinstance(v, dict) else v.model_dump()) for k, v in doc["componentApprovals"].items()}
    await db.approval_rules.update_one({"product": product}, {"$set": doc}, upsert=True)
    await log_audit(user["id"], "RULES_UPDATED", f"Approval rules updated for {product}",
                    "config", product, user_name=user["name"], user_role=user["role"],
                    entity_name=product, request=request)
    return {"ok": True}
