import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from ngo_procurement.rules import RANK, SOLE

WORKFLOW = "NGO Material Request Approval"
FIELDS = (
    ("ngo_section", "Section Break", "NGO Procurement", None),
    ("ngo_donor", "Link", "Donor", "NGO Donor"),
    ("ngo_project", "Link", "Project", "Project"),
    ("ngo_budget_line", "Link", "Budget Line", "NGO Budget Line"),
    ("ngo_column", "Column Break", "", None),
    ("ngo_estimated_value", "Currency", "Estimated Procurement Value", None),
    ("ngo_procurement_method", "Select", "Procurement Method", "\n".join(["", *RANK, SOLE])),
    ("ngo_justification", "Small Text", "Sole Source Justification", None),
    ("ngo_approver_role", "Link", "Required Approver Role", "Role"),
)


def make_fields():
    fields, after = [], "items"
    for name, kind, label, options in FIELDS:
        fields.append(dict(fieldname=name, fieldtype=kind, label=label, options=options,
                           insert_after=after, read_only=int(name == "ngo_approver_role"),
                           no_copy=int(name == "ngo_approver_role")))
        after = name
    create_custom_fields({"Material Request": fields})


def ensure(doctype, field, value):
    if not frappe.db.exists(doctype, value):
        frappe.get_doc({"doctype": doctype, field: value}).insert(ignore_permissions=True)


def sync_workflow(settings):
    """Rebuild the workflow from the configured thresholds."""
    exists = frappe.db.exists("Workflow", WORKFLOW)
    if not settings.enabled:
        if exists:
            doc = frappe.get_doc("Workflow", WORKFLOW)
            doc.is_active = 0
            doc.save(ignore_permissions=True)
        return
    states = [("Draft", 0), ("Pending Approval", 0), ("Approved", 1), ("Cancelled", 2)]
    for state, _status in states:
        ensure("Workflow State", "workflow_state_name", state)
    for action in ("Submit for Approval", "Approve", "Reject", "Submit", "Cancel"):
        ensure("Workflow Action Master", "workflow_action_name", action)

    def move(state, action, target, role, condition=None, self_ok=1):
        return dict(state=state, action=action, next_state=target, allowed=role,
                    condition=condition, allow_self_approval=self_ok)

    purchase = 'doc.material_request_type == "Purchase"'
    other = 'doc.material_request_type != "Purchase"'
    moves = [move("Draft", "Submit for Approval", "Pending Approval", "All", purchase)]
    moves += [move("Draft", "Submit", "Approved", r, other)
              for r in ("Stock User", "Stock Manager", "Purchase User", "Purchase Manager")]
    for role in sorted({t.approver_role for t in settings.thresholds}):
        cond = f"doc.ngo_approver_role == {role!r}"
        moves.append(move("Pending Approval", "Approve", "Approved", role, cond, 0))
        moves.append(move("Pending Approval", "Reject", "Draft", role, cond, 0))
    moves.append(move("Approved", "Cancel", "Cancelled", "Purchase Manager"))

    doc = frappe.get_doc("Workflow", WORKFLOW) if exists else frappe.new_doc("Workflow")
    doc.update(dict(workflow_name=WORKFLOW, document_type="Material Request", is_active=1,
                    workflow_state_field="workflow_state", send_email_alert=0))
    doc.set("states", [dict(state=s, doc_status=str(d), allow_edit="All") for s, d in states])
    doc.set("transitions", moves)
    doc.save(ignore_permissions=True)


def remove():
    if frappe.db.exists("Workflow", WORKFLOW):
        frappe.delete_doc("Workflow", WORKFLOW, ignore_permissions=True)
    for field in FIELDS:
        name = "Material Request-" + field[0]
        if frappe.db.exists("Custom Field", name):
            frappe.delete_doc("Custom Field", name, ignore_permissions=True)
