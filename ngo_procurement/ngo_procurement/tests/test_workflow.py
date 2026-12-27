import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today


def insert(**data):
    return frappe.get_doc(data).insert(ignore_permissions=True)


def user(*roles):
    email = f"ngo-{frappe.scrub(roles[-1])}@example.com"
    if not frappe.db.exists("User", email):
        insert(doctype="User", email=email, first_name=roles[-1], send_welcome_email=0,
               roles=[{"role": r} for r in roles])
    return email


class TestApproval(FrappeTestCase):
    @classmethod
    def tearDownClass(cls):
        # Creating the workflow runs DDL, which commits. Leave enforcement off.
        frappe.set_user("Administrator")
        config = frappe.get_doc("NGO Procurement Settings")
        config.enabled = 0
        config.set("thresholds", [])
        config.save()
        frappe.db.commit()
        super().tearDownClass()

    def setUp(self):
        frappe.set_user("Administrator")
        self.company = frappe.db.get_value("Company", {}, "name")
        self.assertTrue(self.company, "Complete the ERPNext setup wizard first")
        key = frappe.generate_hash(length=8)
        self.donor = insert(doctype="NGO Donor", donor_name=key).name
        self.project = insert(doctype="Project", project_name=key, company=self.company).name
        self.line = insert(doctype="NGO Budget Line", budget_code=key, donor=self.donor,
                           project=self.project, company=self.company,
                           allocated_amount=5000).name
        self.item = insert(doctype="Item", item_code=key, stock_uom="Nos", is_stock_item=0,
                           item_group=frappe.db.get_value("Item Group", {"is_group": 0})).name
        config = frappe.get_doc("NGO Procurement Settings")
        config.enabled = config.enforce_budget = 1
        config.set("thresholds", [
            dict(up_to_amount=1000, procurement_method="Direct Purchase",
                 approver_role="Purchase User"),
            dict(up_to_amount=0, procurement_method="Competitive Bidding",
                 approver_role="Purchase Manager"),
        ])
        config.save()

    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        frappe.clear_cache()

    def request(self, value):
        date = add_days(today(), 7)
        return insert(doctype="Material Request", material_request_type="Purchase",
                      company=self.company, schedule_date=date, ngo_donor=self.donor,
                      ngo_project=self.project, ngo_budget_line=self.line,
                      items=[dict(item_code=self.item, qty=1, rate=value, uom="Nos",
                                  schedule_date=date)])

    def pending(self, value):
        return apply_workflow(self.request(value), "Submit for Approval")

    def test_threshold_routes_approval(self):
        doc = self.pending(2000)
        self.assertEqual(doc.ngo_procurement_method, "Competitive Bidding")
        frappe.set_user(user("Purchase User"))
        with self.assertRaises(frappe.ValidationError):
            apply_workflow(doc, "Approve")
        doc.reload()
        frappe.set_user(user("Purchase User", "Purchase Manager"))
        self.assertEqual(apply_workflow(doc, "Approve").docstatus, 1)

    def test_creator_cannot_approve(self):
        buyer = user("Purchase User")
        frappe.set_user(buyer)
        doc = self.pending(500)
        self.assertEqual(doc.owner, buyer)
        with self.assertRaises(frappe.ValidationError):
            apply_workflow(doc, "Approve")

    def test_direct_submit_blocked(self):
        with self.assertRaises(frappe.ValidationError):
            self.request(100).submit()

    def test_pending_request_is_locked(self):
        doc = self.pending(500)
        doc.items[0].rate = 900
        with self.assertRaises(frappe.ValidationError):
            doc.save()

    def test_over_budget_blocked(self):
        with self.assertRaises(frappe.ValidationError):
            self.pending(6000)
