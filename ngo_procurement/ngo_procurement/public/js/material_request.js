frappe.ui.form.on("Material Request", {
    setup(frm) {
        frm.set_query("ngo_budget_line", () => ({
            filters: {
                donor: frm.doc.ngo_donor,
                project: frm.doc.ngo_project,
                company: frm.doc.company,
                disabled: 0,
            },
        }));
    },
    ngo_donor: (frm) => frm.set_value("ngo_budget_line", null),
    ngo_project: (frm) => frm.set_value("ngo_budget_line", null),
});
