import frappe
from frappe import _
from frappe.utils import flt

from ngo_procurement.rules import SOLE, resolve

PENDING, APPROVED = "Pending Approval", "Approved"


def settings():
    return frappe.get_cached_doc("NGO Procurement Settings")


def applies(doc):
    return settings().enabled and doc.material_request_type == "Purchase"


def validate(doc, method=None):
    if not applies(doc):
        return
    total = sum(flt(d.qty) * flt(d.rate) for d in doc.items)
    # A typed estimate may exceed the item total, never understate it.
    doc.ngo_estimated_value = max(flt(doc.ngo_estimated_value), total)
    doc.ngo_procurement_method, doc.ngo_approver_role = resolve(
        settings().thresholds, doc.ngo_estimated_value, doc.ngo_procurement_method
    )
    check_locked(doc)
    if doc.get("workflow_state") in (PENDING, APPROVED):
        check_complete(doc)


def snapshot(doc):
    fields = ("company", "ngo_donor", "ngo_project", "ngo_budget_line",
              "ngo_procurement_method", "ngo_approver_role", "ngo_justification")
    return (
        [doc.get(f) or "" for f in fields],
        flt(doc.ngo_estimated_value, 2),
        [(d.item_code, flt(d.qty, 6), flt(d.rate, 6)) for d in doc.items],
    )


def check_locked(doc):
    old = doc.get_doc_before_save()
    if (old and old.get("workflow_state") == PENDING
            and doc.get("workflow_state") in (PENDING, APPROVED)
            and snapshot(old) != snapshot(doc)):
        frappe.throw(_("Request is pending approval. Reject it before changing it."))


def check_complete(doc):
    required = ("ngo_donor", "ngo_project", "ngo_budget_line")
    missing = [doc.meta.get_label(f) for f in required if not doc.get(f)]
    if missing:
        frappe.throw(_("Required: {0}").format(", ".join(missing)))
    if doc.ngo_estimated_value <= 0:
        frappe.throw(_("Estimated Procurement Value must be greater than zero."))
    if doc.ngo_procurement_method == SOLE and not doc.ngo_justification:
        frappe.throw(_("Sole Source requires a justification."))
    check_budget(doc)


def check_budget(doc):
    # Row lock serialises concurrent approvals against one budget line.
    line = frappe.db.get_value(
        "NGO Budget Line", doc.ngo_budget_line,
        ["donor", "project", "company", "allocated_amount", "disabled"],
        as_dict=True, for_update=True,
    )
    if (line.disabled or line.donor != doc.ngo_donor
            or line.project != doc.ngo_project or line.company != doc.company):
        frappe.throw(_("Budget Line is disabled or does not match Donor, Project and Company."))
    if not settings().enforce_budget:
        return
    used = frappe.get_all(
        "Material Request",
        filters={"ngo_budget_line": doc.ngo_budget_line, "docstatus": 1,
                 "material_request_type": "Purchase", "name": ["!=", doc.name]},
        pluck="ngo_estimated_value",
    )
    available = flt(line.allocated_amount) - sum(map(flt, used))
    if doc.ngo_estimated_value > available:
        frappe.throw(_("Exceeds available budget of {0}.").format(available))


def before_submit(doc, method=None):
    if not applies(doc):
        return
    if doc.get("workflow_state") != APPROVED:
        frappe.throw(_("Purchase requests must be submitted through the approval workflow."))
    if doc.ngo_approver_role not in frappe.get_roles():
        frappe.throw(_("Approval requires the role {0}.").format(doc.ngo_approver_role),
                     frappe.PermissionError)
