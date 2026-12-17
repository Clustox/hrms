// Copyright (c) 2021, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

frappe.ui.form.on("Interview", {
	refresh: function (frm) {
		frm.set_query("job_applicant", function () {
			let job_applicant_filters = {
				status: ["!=", "Rejected"],
			};
			if (frm.doc.designation) {
				job_applicant_filters.designation = frm.doc.designation;
			}
			return {
				filters: job_applicant_filters,
			};
		});

		frm.trigger("add_custom_buttons");
		frm.trigger("add_availability_button");
		if (frm.doc.__islocal) return;

		frappe.run_serially([
			() => frm.trigger("load_skills_average_rating"),
			() => frm.trigger("load_feedback"),
		]);
	},

	add_availability_button: function (frm) {
		// ATS: who is busy on the interview's day, from Frappe and from Google Calendar
		if (frm.doc.docstatus === 2) return;
		frm.add_custom_button(__("Check Availability"), () => {
			const interviewers = (frm.doc.interview_details || []).map((row) => row.interviewer).filter(Boolean);
			if (!frm.doc.scheduled_on || !interviewers.length) {
				return frappe.msgprint(__("Set the date and add the interviewers first."));
			}
			frappe
				.xcall("hrms.ats.interview_calendar.get_availability", {
					interviewers,
					scheduled_on: frm.doc.scheduled_on,
					interview: frm.is_new() ? null : frm.doc.name,
				})
				.then((r) => {
					const e = frappe.utils.escape_html;
					const rows = interviewers
						.map((who) => {
							const slots = r.slots.filter((s) => s.who === who);
							const hidden = r.hidden.includes(who);
							const body = slots.length
								? slots.map((s) => `<div>${e(s.from)} - ${e(s.to)} &nbsp; <span class="text-muted">${e(s.title)} · ${e(s.source)}</span></div>`).join("")
								: `<span class="text-success">${__("Free all day")}</span>`;
							const note = hidden ? `<br><span class="text-muted small">${__("Google would not show this calendar")}</span>` : "";
							return `<tr><td style="padding:6px 12px 6px 0;vertical-align:top"><b>${e(who)}</b>${note}</td><td style="padding:6px 0">${body}</td></tr>`;
						})
						.join("");
					const warning = r.google_connected
						? ""
						: `<p class="text-muted small">${__("Your Google Calendar is not connected, so only Frappe events are shown.")}</p>`;
					frappe.msgprint({
						title: __("Availability on {0}", [frappe.datetime.str_to_user(frm.doc.scheduled_on)]),
						message: `${warning}<table>${rows}</table>`,
						wide: true,
					});
				});
		});
	},

	add_custom_buttons: async function (frm) {
		if (frm.doc.docstatus === 2 || frm.doc.__islocal) return;

		if (frm.doc.resume_link) {
			frm.add_custom_button(__("View Resume"), () => window.open(frm.doc.resume_link, "_blank", "noopener"));
		}

		if (frm.doc.status === "Pending" && frm.perm[0] && frm.perm[0].write) {
			frm.add_custom_button(
				__("Reschedule Interview"),
				function () {
					frm.events.show_reschedule_dialog(frm);
					frm.refresh();
				},
				__("Actions"),
			);
		} else if (
			frm.doc.status === "Pending" &&
			(frm.doc.interview_details || []).some((r) => r.interviewer === frappe.session.user)
		) {
			// a read-only interviewer cannot move the interview, but can ask the recruiter to
			frm.add_custom_button(
				__("Request Reschedule"),
				() => frm.events.show_request_reschedule_dialog(frm),
				__("Actions"),
			);
		}

		const has_submitted_feedback = await frappe.db.get_value(
			"Interview Feedback",
			{
				interviewer: frappe.session.user,
				interview: frm.doc.name,
				docstatus: ["!=", 2],
			},
			"name",
		);

		if (has_submitted_feedback?.message?.name) return;

		const allow_feedback_submission = frm.doc.interview_details.some(
			(interviewer) => interviewer.interviewer === frappe.session.user,
		);

		if (allow_feedback_submission) {
			frm.page.set_primary_action(__("Submit Feedback"), () => {
				frm.trigger("submit_feedback");
			});
		} else {
			const button = frm.add_custom_button(__("Submit Feedback"), () => {
				frm.trigger("submit_feedback");
			});
			button
				.prop("disabled", true)
				.attr("title", __("Only interviewers can submit feedback"))
				.tooltip({ delay: { show: 600, hide: 100 }, trigger: "hover" });
		}
	},

	submit_feedback: function (frm) {
		frappe.call({
			method: "hrms.hr.doctype.interview.interview.get_expected_skill_set",
			args: {
				interview_type: frm.doc.interview_type,
			},
			callback: function (r) {
				frm.events.show_feedback_dialog(frm, r.message);
				frm.refresh();
			},
		});
	},

	show_request_reschedule_dialog: function (frm) {
		const d = new frappe.ui.Dialog({
			title: __("Request Reschedule"),
			fields: [
				{ label: __("Reason"), fieldname: "reason", fieldtype: "Small Text", reqd: 1 },
				{
					label: __("Preferred time (optional)"),
					fieldname: "preferred_time",
					fieldtype: "Data",
					description: __("For example: Thursday afternoon"),
				},
			],
			primary_action_label: __("Send Request"),
			primary_action(values) {
				frappe
					.call({
						method: "hrms.ats.reschedule_request.request_reschedule",
						args: { interview: frm.doc.name, ...values },
					})
					.then(() => {
						d.hide();
						frappe.show_alert({ message: __("Your request was sent to the recruiter."), indicator: "green" });
						frm.reload_doc();
					});
			},
		});
		d.show();
	},

	show_reschedule_dialog: function (frm) {
		let d = new frappe.ui.Dialog({
			title: "Reschedule Interview",
			fields: [
				{
					label: "Schedule On",
					fieldname: "scheduled_on",
					fieldtype: "Date",
					reqd: 1,
					default: frm.doc.scheduled_on,
				},
				{
					label: "From Time",
					fieldname: "from_time",
					fieldtype: "Time",
					reqd: 1,
					default: frm.doc.from_time,
				},
				{
					label: "To Time",
					fieldname: "to_time",
					fieldtype: "Time",
					reqd: 1,
					default: frm.doc.to_time,
				},
			],
			primary_action_label: "Reschedule",
			primary_action(values) {
				frm.call({
					method: "reschedule_interview",
					doc: frm.doc,
					args: {
						scheduled_on: values.scheduled_on,
						from_time: values.from_time,
						to_time: values.to_time,
					},
				}).then(() => {
					frm.refresh();
					d.hide();
				});
			},
		});
		d.show();
	},

	show_feedback_dialog: async function (frm, data) {
		let fields = await frm.events.get_fields_for_feedback();

		let d = new frappe.ui.Dialog({
			title: __("Submit Feedback"),
			fields: [
				{
					fieldname: "skill_set",
					fieldtype: "Table",
					label: __("Skill Assessment"),
					cannot_add_rows: false,
					in_editable_grid: true,
					reqd: 1,
					fields: fields,
					data: data,
				},
				{
					fieldname: "result",
					fieldtype: "Select",
					options: ["", "Recommend", "Reject", "Not Recommend"], // ATS: the recommendation
					label: __("Recommendation"),
					reqd: 1,
				},
				{
					fieldname: "feedback",
					fieldtype: "Small Text",
					label: __("Feedback"),
				},
			],
			size: "large",
			minimizable: true,
			static: true,
			primary_action: function (values) {
				frappe
					.call({
						method: "hrms.hr.doctype.interview.interview.create_interview_feedback",
						args: {
							data: values,
							interview_name: frm.doc.name,
							interviewer: frappe.session.user,
							job_applicant: frm.doc.job_applicant,
						},
					})
					.then(() => {
						frm.refresh();
					});
				d.hide();
			},
		});
		d.show();
		d.get_close_btn().show();
	},

	get_fields_for_feedback: async function () {
		return new Promise((resolve, reject) => {
			frappe.model.with_doctype("Skill Assessment", () => {
				let meta = frappe.get_meta("Skill Assessment");
				let fields = meta.fields.map((field) => {
					return {
						fieldtype: field.fieldtype,
						fieldname: field.fieldname,
						label: field.label,
						in_list_view: field.in_list_view,
						reqd: field.reqd,
						options: field.options,
					};
				});
				resolve(fields);
			});
		});
	},

	interview_type: function (frm) {
		frm.set_value("job_applicant", "");
		frm.trigger("set_applicable_interviewers");
	},

	job_applicant: function (frm) {
		if (!frm.doc.interview_type) {
			frm.set_value("job_applicant", "");
			frappe.throw(__("Select Interview Type First"));
		}

		if (frm.doc.job_applicant && !frm.doc.designation) {
			frm.add_fetch("job_applicant", "designation", "designation");
		}
	},

	set_applicable_interviewers(frm) {
		frappe.call({
			method: "hrms.hr.doctype.interview.interview.get_interviewers",
			args: {
				interview_type: frm.doc.interview_type || "",
			},
			callback: function (r) {
				frm.clear_table("interview_details");
				r.message.forEach((interviewer) =>
					frm.add_child("interview_details", interviewer),
				);
				refresh_field("interview_details");
			},
		});
	},

	load_skills_average_rating(frm) {
		frappe
			.call({
				method: "hrms.hr.doctype.interview.interview.get_skill_wise_average_rating",
				args: { interview: frm.doc.name },
			})
			.then((r) => {
				frm.skills_average_rating = r.message;
			});
	},

	load_feedback(frm) {
		frappe
			.call({
				method: "hrms.hr.doctype.interview.interview.get_feedback",
				args: { interview: frm.doc.name },
			})
			.then((r) => {
				frm.feedback = r.message;
				frm.events.calculate_reviews_per_rating(frm);
				frm.events.render_feedback(frm);
			});
	},

	render_feedback(frm) {
		frappe.require("interview.bundle.js", () => {
			const wrapper = $(frm.fields_dict.feedback_html.wrapper);
			const feedback_html = frappe.render_template("interview_feedback", {
				feedbacks: frm.feedback,
				average_rating: flt(frm.doc.average_rating * 5, 2),
				reviews_per_rating: frm.reviews_per_rating,
				skills_average_rating: frm.skills_average_rating,
			});
			$(wrapper).empty();
			$(feedback_html).appendTo(wrapper);
		});
	},

	calculate_reviews_per_rating(frm) {
		const reviews_per_rating = [0, 0, 0, 0, 0];
		frm.feedback.forEach((x) => {
			reviews_per_rating[Math.floor(x.total_score - 1)] += 1;
		});
		frm.reviews_per_rating = reviews_per_rating.map((x) =>
			flt((x * 100) / frm.feedback.length, 1),
		);
	},
});
