"""
Dynamic Pricing Calculator v3 — iterates over lineItems instead of hardcoded fields.
Supports: includedInBase, first year vs recurring ACV, payment frequency discounts.
"""

def get_tier(tiers: list, monthly_invoices: int) -> dict:
    selected = tiers[0] if tiers else None
    for t in tiers:
        if monthly_invoices >= t.get("minInvoices", 0):
            selected = t
    return selected

def calc_line_item(item: dict, inputs: dict, tier: dict) -> dict:
    """Calculate floor and cap for a single dynamic line item."""
    unit = item.get("unit", "flat")
    floor_price = item.get("floor", 0)
    cap_price = item.get("cap", 0)
    included = item.get("includedInBase", 0)

    if unit == "flat":
        return {"floor": floor_price, "cap": cap_price}
    elif unit == "per_bank":
        qty = inputs.get("numBanks", 0)
        return {"floor": qty * floor_price, "cap": qty * cap_price}
    elif unit == "per_day":
        setup_days = inputs.get("setupDays", 0) if inputs.get("initialSetup") == "Yes" else 0
        erp_days = inputs.get("erpCustomDays", 0) if inputs.get("erpIntegrationType") == "Custom" else 0
        qty = setup_days + erp_days
        return {"floor": qty * floor_price, "cap": qty * cap_price}
    elif unit == "per_invoice":
        qty = max(inputs.get("monthlyInvoices", 0) - included, 0)
        return {"floor": qty * floor_price, "cap": qty * cap_price}
    elif unit == "per_user":
        qty = max(inputs.get("numUsers", 0) - included, 0)
        return {"floor": qty * floor_price, "cap": qty * cap_price}
    elif unit == "per_transaction":
        qty = max(inputs.get("monthlyTransactions", 0) - included, 0)
        return {"floor": qty * floor_price, "cap": qty * cap_price}
    else:
        return {"floor": 0, "cap": 0}

def calc_quote(inputs: dict, pricing_config: dict) -> dict:
    """Main calculator — dynamic line items with first year + recurring ACV."""
    line_items = pricing_config.get("lineItems", [])
    tiers = pricing_config.get("tiers", [])
    erp_pricing = pricing_config.get("erpPricing", {})
    payment_freq = inputs.get("paymentFrequency", "monthly")
    annual_discount = pricing_config.get("annualDiscountPct", 0)

    tier = get_tier(tiers, inputs.get("monthlyInvoices", 0))

    one_time_floor = 0
    one_time_cap = 0
    monthly_floor = 0
    monthly_cap = 0
    breakdown = {}

    for item in line_items:
        if not item.get("isActive", True):
            continue
        item_id = item.get("id", "")
        result = calc_line_item(item, inputs, tier)
        breakdown[item_id] = {
            "label": item.get("label", item_id),
            "category": item.get("category", "one_time"),
            "frequency": item.get("frequency", "one_time"),
            "floor": result["floor"],
            "cap": result["cap"],
            "unit": item.get("unit", "flat"),
            "includedInBase": item.get("includedInBase", 0),
        }
        if item.get("category") == "one_time":
            one_time_floor += result["floor"]
            one_time_cap += result["cap"]
        else:
            monthly_floor += result["floor"]
            monthly_cap += result["cap"]

    # Add ERP pricing as one-time
    erp_key = inputs.get("erp", "NA")
    erp_p = erp_pricing.get(erp_key, {"floor": 0, "cap": 0})
    erp_f = erp_p.get("floor", 0) if isinstance(erp_p, dict) else 0
    erp_c = erp_p.get("cap", 0) if isinstance(erp_p, dict) else 0
    one_time_floor += erp_f
    one_time_cap += erp_c
    breakdown["erp_integration_system"] = {"label": f"ERP ({erp_key})", "category": "one_time", "floor": erp_f, "cap": erp_c}

    # Add tier base fee as recurring
    if tier:
        bf_f = tier.get("baseFeeFloor", tier.get("floor", {}).get("baseFee", 0) if isinstance(tier.get("floor"), dict) else 0)
        bf_c = tier.get("baseFeeCap", tier.get("cap", {}).get("baseFee", 0) if isinstance(tier.get("cap"), dict) else 0)
        monthly_floor += bf_f
        monthly_cap += bf_c
        breakdown["tier_base_fee"] = {"label": "Tier Base Fee", "category": "recurring", "floor": bf_f, "cap": bf_c}

    # Payment frequency discount
    discount_mult = 1.0
    if payment_freq == "annual" and annual_discount > 0:
        discount_mult = 1 - (annual_discount / 100)

    monthly_floor_disc = monthly_floor * discount_mult
    monthly_cap_disc = monthly_cap * discount_mult

    first_year_acv_floor = one_time_floor + (monthly_floor_disc * 12)
    first_year_acv_cap = one_time_cap + (monthly_cap_disc * 12)
    recurring_acv_floor = monthly_floor_disc * 12
    recurring_acv_cap = monthly_cap_disc * 12

    return {
        "oneTime": {"floor": one_time_floor, "cap": one_time_cap},
        "monthly": {"floor": monthly_floor, "cap": monthly_cap},
        "monthlyDiscounted": {"floor": monthly_floor_disc, "cap": monthly_cap_disc},
        "firstYearACV": {"floor": first_year_acv_floor, "cap": first_year_acv_cap},
        "recurringACV": {"floor": recurring_acv_floor, "cap": recurring_acv_cap},
        "acv": {"floor": first_year_acv_floor, "cap": first_year_acv_cap},  # backward compat
        "paymentFrequency": payment_freq,
        "discountApplied": discount_mult < 1.0,
        "breakdown": breakdown,
    }

def validate_custom_pricing(custom_pricing: dict, calc_result: dict, rules: dict) -> dict:
    """Validate custom pricing against floor ACV — checks both first year and recurring."""
    # Sum custom one-time and recurring from dynamic keys
    custom_one_time = 0
    custom_monthly = 0
    breakdown = calc_result.get("breakdown", {})
    for key, val in (custom_pricing or {}).items():
        item_info = breakdown.get(key, {})
        if item_info.get("category") == "one_time":
            custom_one_time += val
        else:
            custom_monthly += val

    custom_first_year = custom_one_time + (custom_monthly * 12)
    custom_recurring = custom_monthly * 12
    floor_first_year = calc_result.get("firstYearACV", calc_result.get("acv", {})).get("floor", 0)
    floor_recurring = calc_result.get("recurringACV", {}).get("floor", 0)

    needs_approval = False
    auto_approved = False
    issues = []

    check_fy = rules.get("checkFirstYearACV", True)
    check_rec = rules.get("checkRecurringACV", True)

    if check_fy and custom_first_year < floor_first_year:
        needs_approval = True
        pct = ((floor_first_year - custom_first_year) / floor_first_year * 100) if floor_first_year > 0 else 0
        issues.append(f"First Year ACV (₹{custom_first_year:,.0f}) is {pct:.1f}% below floor (₹{floor_first_year:,.0f})")

    if check_rec and custom_recurring < floor_recurring:
        needs_approval = True
        pct = ((floor_recurring - custom_recurring) / floor_recurring * 100) if floor_recurring > 0 else 0
        issues.append(f"Recurring ACV (₹{custom_recurring:,.0f}) is {pct:.1f}% below floor (₹{floor_recurring:,.0f})")

    if not needs_approval:
        if rules.get("autoApproveAboveFloor", True):
            auto_approved = True
    else:
        max_disc = rules.get("maxDiscountPct", 0)
        if max_disc > 0:
            fy_pct = ((floor_first_year - custom_first_year) / floor_first_year * 100) if floor_first_year > 0 else 0
            if fy_pct <= max_disc:
                needs_approval = False
                auto_approved = True

    return {
        "needs_approval": needs_approval,
        "auto_approved": auto_approved,
        "customFirstYearACV": custom_first_year,
        "customRecurringACV": custom_recurring,
        "floorFirstYearACV": floor_first_year,
        "floorRecurringACV": floor_recurring,
        "issues": issues,
    }
