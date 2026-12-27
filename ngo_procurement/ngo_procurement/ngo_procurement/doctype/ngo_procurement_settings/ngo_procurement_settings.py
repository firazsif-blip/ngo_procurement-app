import frappe
from frappe.model.document import Document


class NGOProcurementSettings(Document):
    def validate(self):
        from ngo_procurement.rules import check_tiers

        if self.enabled:
            error = check_tiers(self.thresholds)
            if error:
                frappe.throw(error)

    def on_update(self):
        from ngo_procurement.setup import sync_workflow

        sync_workflow(self)
