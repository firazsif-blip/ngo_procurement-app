"""Pure business rules (no Frappe imports)."""

RANK = {"Direct Purchase": 1, "Request for Quotation": 2, "Competitive Bidding": 3, "Open Tender": 4}
SOLE = "Sole Source"


def check_tiers(tiers):
    if not tiers:
        return "Add at least one threshold."
    limits = [float(t.up_to_amount or 0) for t in tiers]
    if limits[-1] != 0:
        return "The last threshold must have Up To = 0 (no limit)."
    if any(x <= 0 for x in limits[:-1]) or limits[:-1] != sorted(set(limits[:-1])):
        return "Limits before the last row must be positive and strictly increasing."


def pick_tier(tiers, value):
    """Limits are inclusive: a value equal to Up To stays in that tier."""
    for t in tiers:
        if not t.up_to_amount or value <= t.up_to_amount:
            return t


def resolve(tiers, value, chosen):
    """Return (method, approver_role). Stricter choices are kept."""
    tier = pick_tier(tiers, value)
    if chosen == SOLE:
        return SOLE, tiers[-1].approver_role
    if RANK.get(chosen, 0) < RANK[tier.procurement_method]:
        chosen = tier.procurement_method
    return chosen, tier.approver_role
