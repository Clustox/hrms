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
		frm.events.show_open_interviews(frm);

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
			if (frm.doc.status !== "Rejected" && frm.doc.status !== "Accepted" && !frm.events.at_offer_stage(frm)) {
				frm.add_custom_button(__("Schedule Interview"), () => {
					frm.events.show_schedule_interview_dialog(frm);
				});
			}
		}

		if (!frm.doc.__islocal && (frm.doc.status == "Accepted" || frm.events.at_offer_stage(frm))) {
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

	at_offer_stage: function (frm) {
		// ATS: the offer is made while the card is in Ready to Offer or Offer Placed. Those stages may map to
		// Shortlisted rather than Accepted, so the status alone no longer says it is time for an offer.
		return ["Ready to Offer", "Offer Placed"].includes(frm.doc.pipeline_stage);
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

	show_open_interviews: function (frm) {
		// A scheduled interview is shown at the top of the profile with a way to move it, so nobody books a second one.
		frm._open_interview_types = [];
		if (frm.doc.__islocal) return;

		frappe.xcall("hrms.hr.doctype.job_applicant.job_applicant.get_open_interviews", { job_applicant: frm.doc.name }).then((rows) => {
			frm._open_interview_types = (rows || []).map((row) => row.interview_type);
			frm.dashboard.clear_headline();
			if (!rows || !rows.length) return;

			const can_edit = frappe.model.can_write("Interview");
			const html = rows
				.map((row) => {
					const when = `${frappe.datetime.str_to_user(row.scheduled_on)}, ${(row.from_time || "").slice(0, 5)} to ${(row.to_time || "").slice(0, 5)}`;
					const who = (row.interviewers || []).length ? ` ${__("with")} ${frappe.utils.escape_html(row.interviewers.join(", "))}` : "";
					const link = `<a href="/desk/interview/${encodeURIComponent(row.name)}">${frappe.utils.escape_html(row.name)}</a>`;
					const move = can_edit
						? ` <a class="ats-reschedule" data-name="${frappe.utils.escape_html(row.name)}" data-date="${row.scheduled_on}" data-from="${row.from_time}" data-to="${row.to_time}" style="cursor:pointer"><b>${__("Reschedule")}</b></a>`
						: "";
					return `<div>${__("Interview scheduled")}: <b>${frappe.utils.escape_html(row.interview_type)}</b>, ${when}${who} (${link}).${move}</div>`;
				})
				.join("");
			frm.dashboard.set_headline_alert(html, "blue");
			frm.dashboard.wrapper.find(".ats-reschedule").on("click", (e) => {
				const el = $(e.currentTarget);
				frm.events.show_applicant_reschedule_dialog(frm, el.data("name"), el.data("date"), el.data("from"), el.data("to"));
			});
		});
	},

	show_applicant_reschedule_dialog: function (frm, interview, scheduled_on, from_time, to_time) {
		const d = new frappe.ui.Dialog({
			title: __("Reschedule Interview"),
			fields: [
				{ label: __("Date"), fieldname: "scheduled_on", fieldtype: "Date", reqd: 1, default: scheduled_on },
				{ label: __("From"), fieldname: "from_time", fieldtype: "Time", reqd: 1, default: from_time },
				{ label: __("To"), fieldname: "to_time", fieldtype: "Time", reqd: 1, default: to_time },
			],
			primary_action_label: __("Reschedule"),
			primary_action(values) {
				if (values.to_time <= values.from_time) {
					return frappe.msgprint(__("The end time must be after the start time."));
				}
				d.get_primary_btn().prop("disabled", true);
				frappe
					.xcall("hrms.hr.doctype.job_applicant.job_applicant.reschedule_interview", {
						interview,
						scheduled_on: values.scheduled_on,
						from_time: values.from_time,
						to_time: values.to_time,
					})
					.then(() => {
						d.hide();
						frm.events.show_open_interviews(frm);
						frm.events.get_interview_for_dashboard(frm);
					})
					.catch(() => d.get_primary_btn().prop("disabled", false));
			},
		});
		d.show();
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
		// Times are picked from a list in 15 minute steps (06:00 to 22:00), so the From and To
		// choices line up and nobody has to type a time. The end follows the start.
		const STEP = 15;
		const pad = (n) => String(n).padStart(2, "0");
		const to_value = (minutes) => `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}:00`;
		const to_minutes = (value) => {
			const [h, m] = (value || "00:00:00").split(":");
			return parseInt(h, 10) * 60 + parseInt(m, 10);
		};
		const label = (minutes) => {
			const h = Math.floor(minutes / 60);
			const suffix = h >= 12 ? "PM" : "AM";
			return `${pad(h % 12 === 0 ? 12 : h % 12)}:${pad(minutes % 60)} ${suffix}`;
		};
		const time_options = [];
		for (let m = 6 * 60; m <= 22 * 60; m += STEP) {
			time_options.push({ value: to_value(m), label: label(m) });
		}
		const now = new Date();
		let start = Math.ceil((now.getHours() * 60 + now.getMinutes() + 1) / 30) * 30;
		if (start < 9 * 60 || start > 20 * 60) start = 9 * 60;
		let duration = 60;

		const e = frappe.utils.escape_html;
		let check_timer = null;
		const hint = __("Choose the date, the time and the interviewers to see who is free.");

		const render_availability = (d, text) =>
			d.fields_dict.availability.$wrapper.html(`<div class="text-muted small">${text}</div>`);

		const check_availability = (d) => {
			clearTimeout(check_timer);
			check_timer = setTimeout(() => {
				const v = d.get_values(true) || {};
				const interviewers = (v.interviewers || []).map((r) => r.interviewer).filter(Boolean);
				if (!v.scheduled_on || !v.from_time || !v.to_time || !interviewers.length) {
					return render_availability(d, hint);
				}
				frappe
					.xcall("hrms.ats.interview_calendar.check_slot", {
						interviewers,
						scheduled_on: v.scheduled_on,
						from_time: v.from_time,
						to_time: v.to_time,
					})
					.then((r) => {
						const who = Object.keys(r.busy || {});
						let html = who.length
							? `<div class="text-danger"><b>${__("Not everyone is free at this time")}</b></div>` +
								who
									.map((w) => `<div><b>${e(w)}</b>: ${e((r.busy[w] || []).join(", "))}</div>`)
									.join("")
							: `<div class="text-success"><b>${__("All interviewers are free at this time")}</b></div>`;
						if (!r.google_connected) {
							const online = (d.get_value("interview_mode") || "Online") === "Online";
							html += `<div class="text-muted">${
								online
									? __(
											"Your Google Calendar is not connected, so only Frappe events were checked, and no Google Meet link or calendar invitation can be created.",
										)
									: __(
											"Your Google Calendar is not connected, so only Frappe events were checked, and no calendar invitation can be created.",
										)
							}</div>`;
						}
						d.fields_dict.availability.$wrapper.html(`<div class="small">${html}</div>`);
					});
			}, 400);
		};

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
						filters: [
							...(frm.doc.designation ? [["designation", "in", [frm.doc.designation, ""]]] : []),
							// a type that already has an interview waiting is rescheduled, not booked again
							...(frm._open_interview_types && frm._open_interview_types.length
								? [["name", "not in", frm._open_interview_types]]
								: []),
						],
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
				{ fieldtype: "Section Break", label: __("When") },
				{
					label: __("Date"),
					fieldname: "scheduled_on",
					fieldtype: "Date",
					reqd: 1,
					default: frappe.datetime.get_today(),
					onchange() {
						check_availability(d);
					},
				},
				{ fieldtype: "Column Break" },
				{
					label: __("From"),
					fieldname: "from_time",
					fieldtype: "Select",
					options: time_options,
					reqd: 1,
					default: to_value(start),
					onchange() {
						const from = to_minutes(d.get_value("from_time"));
						const to = Math.min(from + duration, 22 * 60);
						d.set_value("to_time", to_value(to));
						check_availability(d);
					},
				},
				{ fieldtype: "Column Break" },
				{
					label: __("To"),
					fieldname: "to_time",
					fieldtype: "Select",
					options: time_options,
					reqd: 1,
					default: to_value(start + duration),
					onchange() {
						const from = to_minutes(d.get_value("from_time"));
						const to = to_minutes(d.get_value("to_time"));
						if (to <= from) {
							frappe.show_alert({
								message: __("The end time must be after the start time."),
								indicator: "orange",
							});
							d.set_value("to_time", to_value(Math.min(from + duration, 22 * 60)));
							return;
						}
						duration = to - from;
						check_availability(d);
					},
				},
				{ fieldtype: "Section Break", label: __("Format") },
				{
					label: __("Interview Mode"),
					fieldname: "interview_mode",
					fieldtype: "Select",
					options: ["Online", "Onsite"],
					default: "Online",
					reqd: 1,
					onchange() {
						check_availability(d);
					},
				},
				{ fieldtype: "Column Break" },
				{
					label: __("Location"),
					fieldname: "interview_location",
					fieldtype: "Data",
					depends_on: "eval:doc.interview_mode=='Onsite'",
					mandatory_depends_on: "eval:doc.interview_mode=='Onsite'",
					description: __("The office, room or address."),
				},
				{
					fieldname: "online_note",
					fieldtype: "HTML",
					depends_on: "eval:doc.interview_mode=='Online'",
					options: `<div class="text-muted small">${__(
						"A Google Meet link is created, the slot is booked in your Google Calendar, and the link and the calendar invitation go to the interviewers and the candidate.",
					)}</div>`,
				},
				{ fieldtype: "Section Break", label: __("Interviewers") },
				{
					fieldname: "interviewers",
					fieldtype: "Table MultiSelect",
					options: "Interview Detail",
					onchange() {
						check_availability(d);
					},
				},
				{ fieldtype: "Section Break", label: __("Availability") },
				{ fieldname: "availability", fieldtype: "HTML" },
			],
			primary_action_label: __("Schedule"),
			primary_action(values) {
				if (to_minutes(values.to_time) <= to_minutes(values.from_time)) {
					return frappe.msgprint(__("The end time must be after the start time."));
				}
				if (values.interview_mode === "Onsite" && !(values.interview_location || "").trim()) {
					return frappe.msgprint(__("Say where the onsite interview takes place."));
				}
				d.get_primary_btn().prop("disabled", true); // one click, one interview
				frappe.call({
					method: "hrms.hr.doctype.job_applicant.job_applicant.schedule_interview",
					args: {
						job_applicant: frm.doc.name,
						interview_type: values.interview_type,
						scheduled_on: values.scheduled_on,
						from_time: values.from_time || null,
						to_time: values.to_time || null,
						interviewers: values.interviewers || [],
						interview_mode: values.interview_mode,
						interview_location:
							values.interview_mode === "Onsite" ? values.interview_location : null,
					},
					callback(r) {
						if (r.message) {
							frappe.show_alert({
								message: __("Interview scheduled successfully"),
								indicator: "green",
							});
							d.hide();
							frm.events.get_interview_for_dashboard(frm);
							frm.events.show_open_interviews(frm);
						} else {
							d.get_primary_btn().prop("disabled", false);
						}
					},
					error() {
						d.get_primary_btn().prop("disabled", false);
					},
				});
			},
		});
		d.show();
		render_availability(d, hint);
	},
});
