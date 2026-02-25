"""
Enhanced Audit Service — captures field-level diffs (who edited what).
"""
from datetime import datetime, timezone
from app.core.database import get_db
from typing import Optional

MONETARY_FIELDS = {"floor", "cap", "baseFee", "invoiceFee", "transactionFee",
                   "additionalUsers", "bankConnection", "erpIntegration", "customization",
                   "baseFeeFloor", "baseFeeCap", "firstYearACV", "recurringACV"}

def fmt_money(v):
    try:
        return f"₹{int(v):,}"
    except:
        return str(v)

def compute_diff(old_doc: dict, new_doc: dict, skip_fields: set = None) -> list:
    """Compare two dicts and return list of field changes."""
    skip = skip_fields or {"_id", "updated_at", "password_hash"}
    changes = []
    all_keys = set(list(old_doc.keys()) + list(new_doc.keys())) - skip
    for key in sorted(all_keys):
        old_val = old_doc.get(key)
        new_val = new_doc.get(key)
        if old_val != new_val:
            change = {
                "field": key,
                "fieldLabel": key.replace("_", " ").replace(".", " → ").title(),
                "oldValue": old_val,
                "newValue": new_val,
            }
            if key in MONETARY_FIELDS or (isinstance(old_val, (int, float)) and isinstance(new_val, (int, float))):
                change["formattedOld"] = fmt_money(old_val) if old_val else "—"
                change["formattedNew"] = fmt_money(new_val) if new_val else "—"
            changes.append(change)
    return changes

async def log_audit(user_id: str, action: str, details: str, entity_type: str,
                    entity_id: str, ip: str = "", user_name: str = "", user_role: str = "",
                    entity_name: str = "", changes: list = None, request=None):
    db = get_db()
    doc = {
        "user_id": user_id,
        "user_name": user_name,
        "user_role": user_role,
        "action": action,
        "details": details,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "entity_name": entity_name,
        "changes": changes or [],
        "ip": ip,
        "userAgent": "",
        "timestamp": datetime.now(timezone.utc),
    }
    if request:
        doc["ip"] = request.client.host if request.client else ""
        doc["userAgent"] = request.headers.get("user-agent", "")
    await db.audit_log.insert_one(doc)

async def log_audit_with_diff(user: dict, action: str, entity_type: str, entity_id: str,
                               old_doc: dict, new_doc: dict, request=None, entity_name: str = ""):
    """Log audit entry with automatic field-level diff."""
    changes = compute_diff(old_doc, new_doc)
    if not changes and action.endswith("_UPDATED"):
        return  # No actual changes, skip logging
    detail_parts = []
    for c in changes[:5]:
        if "formattedOld" in c:
            detail_parts.append(f"{c['fieldLabel']} ({c['formattedOld']} → {c['formattedNew']})")
        else:
            detail_parts.append(f"{c['fieldLabel']} changed")
    details = ", ".join(detail_parts) if detail_parts else action
    await log_audit(
        user_id=user["id"], action=action, details=details,
        entity_type=entity_type, entity_id=entity_id,
        user_name=user.get("name", ""), user_role=user.get("role", ""),
        entity_name=entity_name, changes=changes, request=request
    )
