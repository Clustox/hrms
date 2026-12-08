// Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
// License: GNU General Public License v3. See license.txt

// For license information, please see license.txt

// for communication
cur_frm.email_field = "email_id";

// ATS: fields the resume can fill, in the order they are reported
const RESUME_FIELDS = {
	applicant_name: "Full Name",
	email_id: "Email Address",
	phone_number: "Phone Number",
	candidate_title: "Last Job Title",
	candidate_employer: "Last Company",
	skills: "Skills",
	education: "Education",
	work_experience: "Work Experience",
};

frappe.ui.form.on("Job Applicant", {
	refresh: function (frm) {
		frm.set_query("job_title", function () {
			return {
				filters: {
					status: "Open",
				},
			};
		});
		frm._last_resume = frm.doc.resume_attachment || frm._last_resume;
		// ATS: a new applicant needs a job opening (older ones without one can still be saved)
		frm.set_df_property("job_title", "reqd", frm.is_new() || !!frm.doc.job_title ? 1 : 0);
		frm.events.show_resume(frm);
		frm.events.create_custom_buttons(frm);
		frm.events.add_resume_autofill_button(frm);
		frm.events.add_pipeline_buttons(frm);
		frm.events.add_guest_move_button(frm);
		frm.events.get_interview_for_dashboard(frm);

		if (!frm.toolbar.page.wrapper.find(".prev-doc").length) {
			frm.toolbar.make_navigation();
		}
	},

	resume_attachment: function (frm) {
		// a resume has just been attached. A new one replaces the data of the resume it replaces;
		// the first one only fills what is still empty.
		const resume = frm.doc.resume_attachment;
		if (!resume) return;
		const replacing = !!frm._last_resume && frm._last_resume !== resume;
		frm._last_resume = resume;
		frm.events.autofill_from_resume(frm, replacing, replacing);
	},

	add_resume_autofill_button: function (frm) {
		if (!frm.doc.resume_attachment || frm.doc.docstatus === 2) return;
		frm.add_custom_button(__("Auto-fill from Resume"), () => {
			const dialog = new frappe.ui.Dialog({
				title: __("Auto-fill from Resume"),
				fields: [
					{
						fieldtype: "HTML",
						options: `<p class="text-muted">${__(
							"Reads the attached resume and fills the name, email, phone, last job title, last company, skills, education and work experience. Check the values before you save.",
						)}</p>`,
					},
					{
						label: __("Replace fields that already have a value"),
						fieldname: "replace",
						fieldtype: "Check",
						default: 0,
					},
				],
				primary_action_label: __("Auto-fill"),
				primary_action(values) {
					dialog.hide();
					frm.events.autofill_from_resume(frm, !!values.replace);
				},
			});
			dialog.show();
		});
	},

	autofill_from_resume: function (frm, replace, clear_missing) {
		return frappe
			.xcall("hrms.ats.resume_profile.read_resume", { file_url: frm.doc.resume_attachment })
			.then((values) => {
				const filled = [];
				Object.keys(RESUME_FIELDS).forEach((field) => {
					const value = values[field];
					if (!value && clear_missing && !["applicant_name", "email_id"].includes(field) && frm.doc[field]) {
						frm.set_value(field, ""); // not in the new resume: drop the old resume's value
						return;
					}
					if (!value || (frm.doc[field] && !replace)) return;
					frm.set_value(field, value);
					filled.push(__(RESUME_FIELDS[field]));
				});
				frappe.show_alert({
					message: filled.length
						? __("Filled from the resume: {0}. Check them before you save.", [filled.join(", ")])
						: __("Nothing new to fill in from the resume"),
					indicator: filled.length ? "green" : "orange",
				});
			})
			.catch((error) => console.error(error));
	},

	show_resume: function (frm) {
		frm.toggle_display("resume_preview_html", false);
		frm.toggle_display("open_resume_button", false);
		if (frm.doc.resume_link) {
			const src_url = frappe.utils.escape_html(frm.doc.resume_link);
			if (src_url.endsWith(".pdf")) {
				frm.toggle_display("resume_preview_html", true);
				frm.events.show_pdf_preview(frm, src_url);
			} else {
				frm.toggle_display("open_resume_button", true);
			}
		}
	},
	show_pdf_preview: function (frm, src_url) {
		let $preview = $(`<div class="img_preview" style="padding-bottom:12px;">
			<object style="background:#323639;" width="100%">
				<embed
				style="background:#323639;"
				width="100%"
				height="1000px"
				src="${src_url}" type="application/pdf"
				>
			</object>
			</div>`);
		frm.get_field("resume_preview_html").$wrapper.html($preview);
	},
	open_resume_button: function (frm) {
		window.open(frm.doc.resume_link, "_blank", "noopener");
	},
	create_custom_buttons: function (frm) {
		if (!frm.doc.__islocal) {
			if (frm.doc.status == "Open") {
				frm.add_custom_button(__("Shortlist"), () => {
					frm.set_value("status", "Shortlisted");
					frm.save();
					frm.refresh();
				});
				frm.add_custom_button(__("Reject"), () => {
					frm.set_value("status", "Rejected");
					frm.save();
					frm.refresh();
				});
			}
			if (frm.doc.status !== "Rejected" && frm.doc.status !== "Accepted") {
				frm.add_custom_button(__("Schedule Interview"), () => {
					frm.events.show_schedule_interview_dialog(frm);
				});
			}
		}

		if (!frm.doc.__islocal && frm.doc.status == "Accepted") {
			if (frm.doc.__onload && frm.doc.__onload.job_offer) {
				$('[data-doctype="Employee Onboarding"]').find("button").show();
				$('[data-doctype="Job Offer"]').find("button").hide();
				frm.add_custom_button(__("View Job Offer"), function () {
					frappe.set_route("Form", "Job Offer", frm.doc.__onload.job_offer);
				});
			} else {
				$('[data-doctype="Employee Onboarding"]').find("button").hide();
				$('[data-doctype="Job Offer"]').find("button").show();
				frm.add_custom_button(__("Create Job Offer"), function () {
					frappe.route_options = {
						job_applicant: frm.doc.name,
						applicant_name: frm.doc.applicant_name,
						designation: frm.doc.job_opening || frm.doc.designation,
					};
					frappe.new_doc("Job Offer");
				});
			}
		}
	},

	add_guest_move_button: function (frm) {
		// ATS: a guest whose access allows it can move the candidate to another stage
		if (frm.is_new() || frappe.user.has_role(["System Manager", "HR Manager", "HR User", "ATS Recruiter"])) return;

		frappe.xcall("hrms.ats.guest_access.get_move_options", { job_applicant: frm.doc.name }).then((stages) => {
			if (!stages || !stages.length) return;
			frm.add_custom_button(__("Move to Stage"), () => {
				frappe.prompt(
					{ label: __("Stage"), fieldname: "stage", fieldtype: "Select", options: stages, reqd: 1 },
					(values) => {
						frappe
							.xcall("hrms.ats.guest_access.move_stage", { job_applicant: frm.doc.name, stage: values.stage })
							.then(() => frm.reload_doc());
					},
					__("Move Candidate"),
					__("Move"),
				);
			});
		});
	},

	add_pipeline_buttons: function (frm) {
		// ATS: drop a candidate with a reason, or bring a dropped candidate back
		if (frm.is_new() || !frm.doc.pipeline_stage) return;

		if (frm.doc.email_id) {
			frm.add_custom_button(
				__("Send Email"),
				() => {
					frappe.prompt(
						{
							label: __("Template"),
							fieldname: "template",
							fieldtype: "Link",
							options: "Email Template",
							reqd: 1,
						},
						(values) => {
							frappe
								.xcall("hrms.ats.mail.send_template_email", {
									job_applicant: frm.doc.name,
									template: values.template,
								})
								.then(() => {
									frappe.show_alert({ message: __("Email queued"), indicator: "green" });
									frm.reload_doc();
								});
						},
						__("Send Email to Candidate"),
						__("Send"),
					);
				},
				__("Pipeline"),
			);
		}

		if (frm.doc.candidate) {
			frm.add_custom_button(
				__("Download Resume (PDF)"),
				() =>
					window.open(
						"/api/method/hrms.ats.resume_profile.download_resume_pdf?candidate=" +
							encodeURIComponent(frm.doc.candidate),
					),
				__("Pipeline"),
			);
		}

		if (frm.doc.is_dropped) {
			frm.add_custom_button(
				__("Restore Candidate"),
				() => {
					frappe.xcall("hrms.ats.pipeline.restore_applicant", { job_applicant: frm.doc.name }).then(() => frm.reload_doc());
				},
				__("Pipeline"),
			);
			return;
		}

		if (frm.doc.status === "Hold") {
			frm.add_custom_button(
				__("Move Back"),
				() =>
					frappe
						.xcall("hrms.ats.pipeline.move_back_from_hold", { job_applicant: frm.doc.name })
						.then(() => frm.reload_doc()),
				__("Pipeline"),
			);
		}

		frm.add_custom_button(
			__("Drop"),
			() => hrms.ats.show_drop_dialog(frm.doc.name, () => frm.reload_doc()),
			__("Pipeline"),
		);
		frm.add_custom_button(
			__("Remove"),
			() => hrms.ats.confirm_remove(frm.doc.name, () => frappe.set_route("List", "Job Applicant")),
			__("Pipeline"),
		);
	},

	get_interview_for_dashboard: function (frm) {
		if (frm.doc.__islocal) return;

		$("div").remove(".form-dashboard-section.custom");
		frappe.call({
			method: "hrms.hr.doctype.job_applicant.job_applicant.get_interview_details",
			args: {
				job_applicant: frm.doc.name,
			},
			callback: function (r) {
				if (r.message) {
					frm.events.make_dashboard(frm, r.message);
				}
			},
		});
	},

	make_dashboard: function (frm, message) {
		frm.dashboard.add_section(
			frappe.render_template("job_applicant_dashboard", {
				data: message.interviews,
				number_of_stars: message.stars,
			}),
			__("Interview Summary"),
		);
	},

	show_schedule_interview_dialog: function (frm) {
		frappe.model.with_doctype("Interview Detail", () => frm.events.show_schedule_dialog(frm));
	},

	show_schedule_dialog: function (frm) {
		let d = new frappe.ui.Dialog({
			title: __("Schedule Interview"),
			fields: [
				{
					label: __("Interview Type"),
					fieldname: "interview_type",
					fieldtype: "Link",
					options: "Interview Type",
					reqd: 1,
					get_query: () => ({
						filters: frm.doc.designation
							? [["designation", "in", [frm.doc.designation, ""]]]
							: [],
					}),
					onchange() {
						const interview_type = d.get_value("interview_type");
						if (!interview_type) return;
						frappe.call({
							method: "hrms.hr.doctype.interview.interview.get_interviewers",
							args: { interview_type },
							callback(r) {
								d.set_value(
									"interviewers",
									(r.message || []).map((i) => ({ interviewer: i.interviewer })),
								);
							},
						});
					},
				},
				{
					label: __("From Time"),
					fieldname: "from_time",
					fieldtype: "Time",
					reqd: 1,
				},
				{ fieldtype: "Column Break" },
				{
					label: __("Scheduled On"),
					fieldname: "scheduled_on",
					fieldtype: "Date",
					reqd: 1,
					default: frappe.datetime.get_today(),
				},
				{
					label: __("To Time"),
					fieldname: "to_time",
					fieldtype: "Time",
					reqd: 1,
				},
				{
					fieldtype: "Section Break",
					label: __("Interviewers"),
				},
				{
					fieldname: "interviewers",
					fieldtype: "Table MultiSelect",
					options: "Interview Detail",
				},
			],
			primary_action_label: __("Schedule"),
			primary_action(values) {
				frappe.call({
					method: "hrms.hr.doctype.job_applicant.job_applicant.schedule_interview",
					args: {
						job_applicant: frm.doc.name,
						interview_type: values.interview_type,
						scheduled_on: values.scheduled_on,
						from_time: values.from_time || null,
						to_time: values.to_time || null,
						interviewers: values.interviewers || [],
					},
					callback(r) {
						if (r.message) {
							frappe.show_alert({
								message: __("Interview scheduled successfully"),
								indicator: "green",
							});
							d.hide();
							frm.events.get_interview_for_dashboard(frm);
						}
					},
				});
			},
		});
		d.show();
	},
});
