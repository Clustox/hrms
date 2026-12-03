// ATS: the "Reason to drop" window and Remove, shared by the candidate form and the board card menu.

frappe.provide("hrms.ats");

hrms.ats.show_drop_dialog = function (job_applicant, on_done) {
	const can_manage = frappe.user.has_role("System Manager") || frappe.user.has_role("HR Manager");
	const dialog = new frappe.ui.Dialog({
		title: __("Reason to drop"),
		fields: [
			{ label: __("Reason"), fieldname: "reason", fieldtype: "Link", options: "Drop Reason", reqd: 1 },
			{ label: __("Note"), fieldname: "note", fieldtype: "Small Text" },
			...(can_manage ? [{ fieldname: "manage", fieldtype: "HTML" }] : []),
		],
		primary_action_label: __("Drop"),
		primary_action(values) {
			frappe
				.xcall("hrms.ats.pipeline.drop_applicant", {
					job_applicant,
					reason: values.reason,
					note: values.note,
				})
				.then(() => {
					dialog.hide();
					frappe.show_alert({ message: __("Candidate dropped"), indicator: "orange" });
					if (on_done) on_done();
				});
		},
	});
	if (can_manage) {
		dialog.get_field("manage").$wrapper.html(
			`<a href="/desk/drop-reason" target="_blank">${__("Manage drop reasons")}</a>`,
		);
	}
	dialog.show();
};

hrms.ats.confirm_remove = function (job_applicant, on_done) {
	frappe.confirm(
		__("Remove this candidate from the job? Their application is deleted. The candidate's profile stays."),
		() =>
			frappe.xcall("hrms.ats.pipeline.remove_applicant", { job_applicant }).then(() => {
				frappe.show_alert({ message: __("Candidate removed"), indicator: "red" });
				if (on_done) on_done();
			}),
	);
};
