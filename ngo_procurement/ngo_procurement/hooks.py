app_name = "ngo_procurement"
app_title = "NGO Procurement"
app_publisher = "Your Organisation"
app_description = "NGO procurement controls for ERPNext"
app_email = "admin@example.org"
app_license = "MIT"
required_apps = ["erpnext"]
after_install = "ngo_procurement.setup.make_fields"
after_migrate = "ngo_procurement.setup.make_fields"
before_uninstall = "ngo_procurement.setup.remove"
doctype_js = {"Material Request": "public/js/material_request.js"}
doc_events = {"Material Request": {
    "validate": "ngo_procurement.material_request.validate",
    "before_submit": "ngo_procurement.material_request.before_submit",
}}
