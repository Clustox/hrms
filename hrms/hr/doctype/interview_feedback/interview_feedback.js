// Copyright (c) 2021, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Interview Feedback", {
	onload: function (frm) {
		frm.ignore_doctypes_on_cancel_all = ["Interview"];
		frm.trigger("own_feedback_only");

		frm.set_query("interview", function () {
			return {
				filters: {
					docstatus: ["!=", 2],
				},
			};
		});
	},

	own_feedback_only: function (frm) {
		// ATS: an interviewer from outside HR gives feedback as themselves, and cannot pick anyone else
		const staff = ["System Manager", "HR Manager", "HR User", "ATS Recruiter"];
		if (!frappe.user.has_role("ATS Guest") || frappe.user.has_role(staff)) return;
		frm.set_query("interviewer", () => ({ filters: { name: frappe.session.user } }));
		if (frm.is_new()) {
			frm.set_value("interviewer", frappe.session.user);
			frm.set_df_property("interviewer", "read_only", 1);
		}
	},

	interview_type: function (frm) {
		frappe.call({
			method: "hrms.hr.doctype.interview.interview.get_expected_skill_set",
			args: {
				interview_type: frm.doc.interview_type,
			},
			callback: function (r) {
				frm.set_value("skill_assessment", r.message);
			},
		});
	},

	interview: function (frm) {
		frappe.call({
			method: "hrms.hr.doctype.interview_feedback.interview_feedback.get_applicable_interviewers",
			args: {
				interview: frm.doc.interview || "",
			},
			callback: function (r) {
				frm.set_query("interviewer", function () {
					return {
						filters: {
							name: ["in", r.message],
						},
					};
				});
				frm.trigger("own_feedback_only");
			},
		});
	},

	interviewer: function (frm) {
		if (!frm.doc.interview) {
			frappe.throw(__("Select Interview first"));
			frm.set_value("interviewer", "");
		}
	},
});
