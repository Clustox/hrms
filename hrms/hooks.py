app_name = "hrms"
app_title = "Frappe HR"
app_publisher = "Frappe Technologies Pvt. Ltd."
app_description = "Modern HR and Payroll Software"
app_email = "contact@frappe.io"
app_license = "GNU General Public License (v3)"
required_apps = ["frappe/erpnext"]
source_link = "http://github.com/frappe/hrms"
app_logo_url = "/assets/hrms/images/frappe-hr-logo.svg"
app_home = "/desk/hr-setup"

# Clustox customization: Pakistan-specific Employee fields, shipped as fixtures
# so every deployment (dev/test/prod) has them without running a setup script.
fixtures = [
	{
		"doctype": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"Employee-custom_cnic_no",
					"Employee-custom_cnic_expiry_date",
					"Employee-custom_father_or_husband_name",
					"Employee-custom_religion",
					"Employee-custom_nationality",
					"Employee-custom_onboarding_status",
					"Employee-custom_onboarding_submitted_on",
					"Employee-custom_onboarding_notes",
					"Employee-custom_onboarding_documents",
					"Employee Education-custom_certificate",
					"Employee External Work History-custom_experience_letter",
					"Project-custom_engagement_type",
					"Project-custom_billing_model",
					"Project-custom_sales_order",
					"Project-custom_team",
				],
			]
		],
	},
]

add_to_apps_screen = [
	{
		"name": "hrms",
		"logo": "/assets/hrms/images/frappe-hr-logo.svg",
		"title": "Frappe HR",
		"route": app_home,
		"has_permission": "hrms.hr.utils.check_app_permission",
		"sequence_id": 2,
	}
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/hrms/css/hrms.css"
app_include_js = [
	"hrms.bundle.js",
]
app_include_css = "hrms.bundle.css"

# website

# include js, css files in header of web template
# web_include_css = "/assets/hrms/css/hrms.css"
# web_include_js = "/assets/hrms/js/hrms.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "hrms/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
	"Employee": "public/js/erpnext/employee.js",
	"Company": "public/js/erpnext/company.js",
	"Department": "public/js/erpnext/department.js",
	"Timesheet": "public/js/erpnext/timesheet.js",
	"Payment Entry": "public/js/erpnext/payment_entry.js",
	"Journal Entry": "public/js/erpnext/journal_entry.js",
	"Delivery Trip": "public/js/erpnext/delivery_trip.js",
	"Bank Transaction": "public/js/erpnext/bank_transaction.js",
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Clustox: self-service employees resolve to the /hrms PWA on a bare /login.
# app_home stays "/desk/hr-setup" so the "Frappe HR" app tile opens the HR admin
# desk workspace for staff; employees primarily enter via /hrms/login.
role_home_page = {
	"Employee Self Service": "hrms",
}

calendars = ["Leave Application"]

# Generators
# ----------

# automatically create page for each record of this doctype
website_generators = ["Job Opening"]

website_route_rules = [
	{"from_route": "/hrms/<path:app_path>", "to_route": "hrms"},
	{"from_route": "/hrms_next/<path:app_path>", "to_route": "hrms_next"},
	{"from_route": "/hr/<path:app_path>", "to_route": "roster"},
]
# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": [
		"hrms.utils.get_country",
	],
}

# Installation
# ------------

# before_install = "hrms.install.before_install"
after_install = "hrms.install.after_install"
after_migrate = [
	# ATS: custom fields on Department / Job Opening / Job Applicant (idempotent)
	"hrms.ats.setup.apply_custom_fields",
	"hrms.ats.setup.seed_defaults",
	"hrms.ats.setup.seed_drop_reasons",
	"hrms.ats.setup.enable_change_history",
	"hrms.ats.setup.set_feedback_recommendations",
	"hrms.ats.setup.set_list_columns",
	"hrms.ats.job_list.backfill_salary_display",
	"hrms.ats.job_list.ensure_jobs_board",
	"hrms.ats.setup.set_default_views",
	"hrms.ats.roles.apply_roles_and_permissions",
	"hrms.ats.offer_approval.setup_offer_approval",
	"hrms.ats.internal_mail.restyle_notifications",
	"hrms.ats.mail.seed_email_templates",
	"hrms.ats.offer_response.enable_offer_email",
	"hrms.setup.update_select_perm_after_install",
	"hrms.cx360.setup.place_cx360_workspace",
]

setup_wizard_complete = "hrms.subscription_utils.update_erpnext_access"

# Uninstallation
# ------------

before_uninstall = "hrms.uninstall.before_uninstall"
# after_uninstall = "hrms.uninstall.after_uninstall"

# Disable / Enable
# ----------------

before_disable = "hrms.setup.before_disable"
after_enable = "hrms.setup.after_enable"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "hrms.utils.before_app_install"
after_app_install = "hrms.setup.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

before_app_uninstall = "hrms.setup.before_app_uninstall"
# after_app_uninstall = "hrms.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "hrms.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# Team-lead visibility: employee request doctypes are scoped to the owning
# employee + their direct reports (HR/admin see all). See request_visibility.py.
permission_query_conditions = {
	# ATS: guests only see what is shared with them (hrms/ats/permissions.py)
	"Job Opening": "hrms.ats.permissions.job_opening_query",
	"Job Applicant": "hrms.ats.permissions.job_applicant_query",
	"Candidate": "hrms.ats.permissions.candidate_query",
	"Interview": "hrms.ats.permissions.interview_query",
	"Interview Feedback": "hrms.ats.permissions.interview_feedback_query",
	"Kanban Board": "hrms.ats.permissions.kanban_board_query",
	"Job Requisition": "hrms.ats.permissions.job_requisition_query",
	"Leave Application": "hrms.request_visibility.leave_application_query",
	"Attendance Request": "hrms.request_visibility.attendance_request_query",
	"Shift Request": "hrms.request_visibility.shift_request_query",
	"Expense Claim": "hrms.request_visibility.expense_claim_query",
	"Expense Request": "hrms.request_visibility.expense_request_query",
}

has_permission = {
	"Job Opening": "hrms.ats.permissions.job_opening_has_permission",
	"Job Applicant": "hrms.ats.permissions.job_applicant_has_permission",
	"Candidate": "hrms.ats.permissions.candidate_has_permission",
	"Interview": "hrms.ats.permissions.interview_has_permission",
	"Interview Feedback": "hrms.ats.permissions.interview_feedback_has_permission",
	"Kanban Board": "hrms.ats.permissions.kanban_board_has_permission",
	"Job Requisition": "hrms.ats.permissions.job_requisition_has_permission",
	"Leave Application": "hrms.request_visibility.has_permission",
	"Attendance Request": "hrms.request_visibility.has_permission",
	"Shift Request": "hrms.request_visibility.has_permission",
	"Expense Claim": "hrms.request_visibility.has_permission",
	"Expense Request": "hrms.request_visibility.expense_request_has_permission",
}

has_upload_permission = {"Employee": "erpnext.setup.doctype.employee.employee.has_upload_permission"}

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
	"Employee": "hrms.overrides.employee_master.EmployeeMaster",
	"Timesheet": "hrms.overrides.employee_timesheet.EmployeeTimesheet",
	"Payment Entry": "hrms.overrides.employee_payment_entry.EmployeePaymentEntry",
	"Project": "hrms.overrides.employee_project.EmployeeProject",
	# Clustox: Attendance Request doubles as an employee punch (missed
	# check-in/out) request; approval creates the Employee Checkin.
	"Attendance Request": "hrms.overrides.attendance_request.PunchAttendanceRequest",
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	# Clustox: Leave Policy v1.3 rule enforcement (see hrms/leave_rules.py).
	# NOTE: keep every Leave Application event in THIS single dict -- a second
	# "Leave Application" key anywhere in doc_events silently overrides this one
	# (Python dict literal: last key wins), which previously dropped these
	# validations entirely.
	"Leave Application": {
		"validate": [
			"hrms.leave_rules.validate_leave_application",
			"hrms.leave_rules.validate_backdate_limit",
		],
		"before_submit": "hrms.leave_rules.validate_leave_application_on_submit",
		"on_submit": "hrms.telemetry.on_leave_application_submit",
		# Clustox: let HR delete a cancelled leave (clears its cancelled Attendance links)
		"on_trash": "hrms.leave_rules.delete_cancelled_attendance",
	},
	"Leave Allocation": {
		"validate": "hrms.leave_rules.cap_compensatory_off_expiry",
	},
	"User": {
		"validate": [
			"erpnext.setup.doctype.employee.employee.validate_employee_role",
			"hrms.overrides.employee_master.update_approver_user_roles",
		],
	},
	"Company": {
		"validate": "hrms.overrides.company.validate_default_accounts",
		"on_update": [
			"hrms.overrides.company.make_company_fixtures",
			"hrms.overrides.company.set_default_hr_accounts",
		],
		"on_trash": "hrms.overrides.company.handle_linked_docs",
	},
	# Keeps the department dropdown on the Job Requisition web form current.
	"Department": {
		"on_update": "hrms.hr.doctype.job_requisition.job_requisition.sync_web_form_departments",
		"on_trash": "hrms.hr.doctype.job_requisition.job_requisition.sync_web_form_departments",
	},
	"Holiday List": {
		"on_update": "hrms.utils.holiday_list.invalidate_cache",
		"on_trash": "hrms.utils.holiday_list.invalidate_cache",
	},
	"Timesheet": {
		"validate": [
			"hrms.hr.utils.validate_active_employee",
			"hrms.cx360.timesheet_hooks.check_hours_cap",
		],
	},
	"Payment Entry": {
		"on_submit": "hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
		"on_cancel": "hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
		"on_update_after_submit": "hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
	},
	"Unreconcile Payment": {
		"on_submit": "hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
	},
	"Journal Entry": {
		"validate": "hrms.hr.doctype.expense_claim.expense_claim.validate_expense_claim_in_jv",
		"on_submit": [
			"hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
			"hrms.hr.doctype.full_and_final_statement.full_and_final_statement.update_full_and_final_statement_status",
			"hrms.payroll.doctype.salary_withholding.salary_withholding.update_salary_withholding_payment_status",
		],
		"on_update_after_submit": "hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
		"on_cancel": [
			"hrms.hr.doctype.expense_claim.expense_claim.update_payment_for_expense_claim",
			"hrms.payroll.doctype.salary_slip.salary_slip.unlink_ref_doc_from_salary_slip",
			"hrms.hr.doctype.full_and_final_statement.full_and_final_statement.update_full_and_final_statement_status",
			"hrms.payroll.doctype.salary_withholding.salary_withholding.update_salary_withholding_payment_status",
		],
	},
	"Loan": {"validate": "hrms.hr.utils.validate_loan_repay_from_salary"},
	"Employee": {
		"validate": "hrms.overrides.employee_master.validate_onboarding_process",
		"on_update": [
			"hrms.overrides.employee_master.update_approver_role",
			"hrms.overrides.employee_master.publish_update",
			"hrms.hr.doctype.job_requisition.job_requisition.sync_web_form_departments",
		],
		"after_insert": [
			"hrms.overrides.employee_master.update_job_applicant_and_offer",
			"hrms.telemetry.on_milestone_insert",
		],
		"on_trash": "hrms.overrides.employee_master.update_employee_transfer",
		"after_delete": "hrms.overrides.employee_master.publish_update",
	},
	"Project": {"validate": "hrms.controllers.employee_boarding_controller.update_employee_boarding_status"},
	"Task": {"on_update": "hrms.controllers.employee_boarding_controller.update_task"},
	# ---- Usage telemetry: recurring feature usage (see hrms/telemetry.py) ----
	# NB: Leave Application telemetry (on_submit) is registered in the single
	# "Leave Application" entry above -- do NOT re-add a key for it here.
	"Expense Claim": {"on_submit": "hrms.telemetry.on_expense_claim_submit"},
	# Clustox: stage emails as an Expense Request moves through the approval
	# workflow (manager -> HR inbox -> Accounts inbox -> requester).
	"Expense Request": {"on_update": "hrms.expense_request_notify.notify_on_state_change"},
	# Clustox: cap an incomplete/forgotten-check-out session at 18h (see
	# hrms/attendance_cap.py) -- stops the overnight check-out buffer from
	# producing an implausible 18h+ working day. Keep this the ONLY "Attendance"
	# key in doc_events (dict last-key-wins silently drops earlier duplicates).
	"Attendance": {"validate": "hrms.attendance_cap.cap_long_session"},
	"Attendance Request": {
		# Clustox: notify the employee's manager when a request is raised, and
		# the employee when their manager approves it (see attendance_request_notify).
		"after_insert": "hrms.attendance_request_notify.notify_manager",
		"on_submit": [
			"hrms.telemetry.on_attendance_request_submit",
			"hrms.attendance_request_notify.notify_employee",
		],
	},
	"Shift Request": {"on_submit": "hrms.telemetry.on_shift_request_submit"},
	# before_insert gates self-service portal/PWA punches to approved-WFH days
	# (office attendance comes from the biometric device). Keep this the ONLY
	# "Employee Checkin" key -- dict last-key-wins silently drops duplicates.
	"Employee Checkin": {
		"before_insert": "hrms.portal_checkin_guard.guard_portal_checkin",
		"after_insert": "hrms.telemetry.on_employee_checkin",
	},
	"Payroll Entry": {"on_submit": "hrms.telemetry.on_payroll_entry_submit"},
	"Job Offer": {
		"validate": ["hrms.ats.offer_approval.validate_rejection", "hrms.ats.offer_approval.check_salary"],
		"before_submit": "hrms.ats.offer_approval.require_approval_to_submit",
		"on_submit": "hrms.telemetry.on_job_offer_submit",
	},
	# Clustox: on an on-behalf ticket, point raised_by at the contact's email so
	# the acknowledgement + agent replies reach the employee (see helpdesk_router);
	# and drop bounce / auto-reply / broadcast emails before they become tickets.
	"HD Ticket": {
		"before_validate": "hrms.helpdesk_router.set_requester_from_contact",
		"before_insert": "hrms.helpdesk_router.block_bounce_tickets",
	},
	"Appraisal": {"on_submit": "hrms.telemetry.on_appraisal_submit"},
	# ATS: a reschedule made in Google Calendar moves the interview too
	"Event": {"on_update": "hrms.ats.interview_calendar.follow_event_time"},
	"Interview": {
		"on_submit": "hrms.telemetry.on_interview_submit",
		# ATS: the interview's calendar Event follows it
		"validate": "hrms.ats.interview_calendar.warn_about_conflicts",
		"on_update": ["hrms.ats.interview_calendar.sync_interview_event", "hrms.ats.interviewer_access.sync_interviewer_access"],
		"on_update_after_submit": "hrms.ats.interviewer_access.sync_interviewer_access",
		"on_cancel": ["hrms.ats.interview_calendar.sync_interview_event", "hrms.ats.interviewer_access.sync_interviewer_access"],
		"on_discard": "hrms.ats.interview_calendar.sync_interview_event",
		"on_trash": "hrms.ats.interviewer_access.sync_interviewer_access",
	},
	# ---- Activation telemetry: post-install setup funnel (first-time milestones) ----
	"Shift Type": {"after_insert": "hrms.telemetry.on_milestone_insert"},
	"Leave Type": {"after_insert": "hrms.telemetry.on_milestone_insert"},
	"Salary Structure": {"after_insert": "hrms.telemetry.on_milestone_insert"},
	"Job Opening": {
		"after_insert": "hrms.telemetry.on_milestone_insert",
		# ATS: hiring again for the same title gets a numbered web route instead of an error
		"before_validate": "hrms.ats.job_route.note_typed_route",
		# ATS: give every job its pipeline stages (copied from a template)
		"validate": [
			"hrms.ats.job_route.make_route_unique",
			"hrms.ats.pipeline.setup_job_pipeline",
			"hrms.ats.pipeline.guard_stage_changes",
			"hrms.ats.job_list.set_salary_display",
		],
		"onload": "hrms.ats.activity.log_guest_view",
		"on_update": [
			"hrms.ats.pipeline.apply_stage_renames",
			"hrms.ats.board.sync_job_board_on_save",
			"hrms.ats.counters.refresh_for_job",
		],
	},
	# ATS: what guests write is logged (hrms/ats/activity.py)
	"Comment": {"after_insert": ["hrms.ats.activity.log_guest_note", "hrms.ats.notifications.new_note"]},
	"Interview Feedback": {
		"validate": "hrms.ats.interviewer_access.own_feedback_only",
		"after_insert": "hrms.ats.activity.log_guest_feedback",
	},
	"Candidate": {
		"onload": "hrms.ats.activity.log_guest_view",
		"on_update": [
			"hrms.ats.candidates.sync_applicant_card_fields",
			"hrms.ats.resume.queue_resume_text",
		],
	},
	# ATS: stage history is removed together with its applicant
	"Job Applicant": {
		"onload": "hrms.ats.activity.log_guest_view",
		"before_insert": "hrms.ats.candidates.link_candidate",
		"after_insert": "hrms.ats.notifications.new_candidate",
		"validate": "hrms.ats.pipeline.validate_applicant",
		"on_update": [
			"hrms.ats.pipeline.log_pending_stage_change",
			"hrms.ats.counters.refresh_for_applicant",
			"hrms.ats.resume_profile.push_profile_to_candidate",
		],
		"after_delete": "hrms.ats.counters.refresh_for_applicant",
		"on_trash": [
			"hrms.ats.pipeline.delete_applicant_stage_log",
			"hrms.ats.board.remove_from_board_order",
		],
	},
	"Appraisal Cycle": {"after_insert": "hrms.telemetry.on_milestone_insert"},
	"Employee Onboarding": {"after_insert": "hrms.telemetry.on_milestone_insert"},
	"Salary Slip": {"on_submit": "hrms.telemetry.on_milestone_submit"},
	# Clustox People Hub: force every attached file (policy PDFs, contact photos,
	# culture photos, banner) to be private so none is world-readable by URL.
	"People Hub Policy": {"on_update": "hrms.people_hub.utils.make_attached_files_private"},
	"People Hub Contact": {"on_update": "hrms.people_hub.utils.make_attached_files_private"},
	"People Hub Photo": {"on_update": "hrms.people_hub.utils.make_attached_files_private"},
	"People Hub Settings": {"on_update": "hrms.people_hub.utils.make_attached_files_private"},
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"all": [
		"hrms.hr.doctype.interview.interview.send_interview_reminder",
		"hrms.helpdesk_router.route_tickets",
		# Clustox: finalise any leave left as Approved-but-draft (approval = submit).
		"hrms.leave_rules.submit_approved_drafts",
	],
	"hourly": [
		"hrms.hr.doctype.daily_work_summary_group.daily_work_summary_group.trigger_emails",
		# Clustox: a post-midnight check-out arriving after the day's Attendance was made
		"hrms.overnight_attendance.reconcile_recent",
		# ATS: candidates' answers to interview invitations
		"hrms.ats.interview_calendar.poll_rsvps",
	],
	"hourly_long": [
		"hrms.hr.doctype.shift_type.shift_type.update_last_sync_of_checkin",
		"hrms.hr.doctype.shift_type.shift_type.process_auto_attendance_for_all_shifts",
		"hrms.hr.doctype.shift_schedule_assignment.shift_schedule_assignment.process_auto_shift_creation",
		# Clustox: a recent working day with a genuine check-in must never stay Absent
		# (early/late/unlinked punches that the shift sweep above missed) -> flip to Present.
		"hrms.absent_safety_net.reconcile_absent_with_checkins",
	],
	"daily": [
		# ATS: guests whose access expired lose their guest roles
		"hrms.ats.guest_access.sync_expired_grants",
		"hrms.controllers.employee_reminders.send_birthday_reminders",
		"hrms.controllers.employee_reminders.send_work_anniversary_reminders",
		# Clustox: personal birthday/anniversary greetings + probation reminders
		# (stock whole-company reminders above are disabled in HR Settings).
		"hrms.employee_events.send_birthday_greetings",
		"hrms.employee_events.send_work_anniversary_greetings",
		"hrms.employee_events.send_probation_reminders",
		"hrms.hr.doctype.daily_work_summary_group.daily_work_summary_group.send_summary",
		"hrms.hr.doctype.interview.interview.send_daily_feedback_reminder",
		"hrms.hr.doctype.shift_assignment.shift_assignment.mark_expired_shift_assignments_as_inactive",
		"hrms.hr.doctype.job_opening.job_opening.close_expired_job_openings",
		# Clustox: mark WFH/On Duty attendance for approved requests once the
		# employee has checked in (requests approved before the day mark nothing
		# until a check-in lands).
		"hrms.hr.doctype.attendance_request.attendance_request.reconcile_requested_attendance",
		"hrms.telemetry.capture_daily_attendance_pulse",
	],
	"daily_long": [
		"hrms.hr.doctype.leave_ledger_entry.leave_ledger_entry.process_expired_allocation",
		"hrms.hr.utils.generate_leave_encashment",
		"hrms.hr.utils.allocate_earned_leaves",
	],
	"weekly": ["hrms.controllers.employee_reminders.send_reminders_in_advance_weekly"],
	"monthly": ["hrms.controllers.employee_reminders.send_reminders_in_advance_monthly"],
}

advance_payment_payable_doctypes = ["Leave Encashment", "Gratuity", "Employee Advance"]

invoice_doctypes = ["Expense Claim"]

period_closing_doctypes = ["Payroll Entry"]

accounting_dimension_doctypes = [
	"Expense Claim",
	"Expense Claim Detail",
	"Expense Taxes and Charges",
	"Payroll Entry",
	"Leave Encashment",
]

bank_reconciliation_doctypes = ["Expense Claim"]

# Testing
# -------

before_tests = "hrms.tests.test_utils.before_tests"

# Overriding Methods
# -----------------------------

# get matching queries for Bank Reconciliation
get_matching_queries = "hrms.hr.utils.get_matching_queries"

regional_overrides = {
	"India": {
		"hrms.hr.utils.calculate_annual_eligible_hra_exemption": "hrms.regional.india.utils.calculate_annual_eligible_hra_exemption",
		"hrms.hr.utils.calculate_hra_exemption_for_period": "hrms.regional.india.utils.calculate_hra_exemption_for_period",
		"hrms.hr.utils.calculate_tax_with_marginal_relief": "hrms.regional.india.utils.calculate_tax_with_marginal_relief",
	},
}

# ERPNext doctypes for Global Search
global_search_doctypes = {
	"Default": [
		{"doctype": "Salary Slip", "index": 19},
		{"doctype": "Leave Application", "index": 20},
		{"doctype": "Expense Claim", "index": 21},
		{"doctype": "Employee Grade", "index": 37},
		{"doctype": "Job Opening", "index": 39},
		{"doctype": "Job Applicant", "index": 40},
		{"doctype": "Job Offer", "index": 41},
		{"doctype": "Salary Structure Assignment", "index": 42},
		{"doctype": "Appraisal", "index": 43},
	],
}

# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "hrms.event.get_events"
# }
override_whitelisted_methods = {
	# Clustox: HR can create an employee's login without Create permission on User
	"erpnext.setup.doctype.employee.employee.create_user": "hrms.overrides.employee_user.create_user",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
override_doctype_dashboards = {
	"Employee": "hrms.overrides.dashboard_overrides.get_dashboard_for_employee",
	"Department": "hrms.overrides.dashboard_overrides.get_dashboard_for_department",
	"Job Opening": "hrms.overrides.dashboard_overrides.hide_connections_from_guests",
	"Job Applicant": "hrms.overrides.dashboard_overrides.hide_connections_from_guests",
	"Candidate": "hrms.overrides.dashboard_overrides.hide_connections_from_guests",
	"Holiday List": "hrms.overrides.dashboard_overrides.get_dashboard_for_holiday_list",
	"Task": "hrms.overrides.dashboard_overrides.get_dashboard_for_project",
	"Project": "hrms.overrides.dashboard_overrides.get_dashboard_for_project",
	"Timesheet": "hrms.overrides.dashboard_overrides.get_dashboard_for_timesheet",
	"Bank Account": "hrms.overrides.dashboard_overrides.get_dashboard_for_bank_account",
}

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

ignore_links_on_delete = ["PWA Notification"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"hrms.auth.validate"
# ]

# Translation
# --------------------------------

# Make link fields search translated document names for these DocTypes
# Recommended only for DocTypes which have limited documents with untranslated names
# For example: Role, Gender, etc.
# translated_search_doctypes = []

company_data_to_be_ignored = [
	"Salary Component Account",
	"Salary Structure",
	"Salary Structure Assignment",
	"Payroll Period",
	"Income Tax Slab",
	"Leave Period",
	"Leave Policy Assignment",
	"Employee Onboarding Template",
	"Employee Separation Template",
]

# List of apps whose translatable strings should be excluded from this app's translations.
ignore_translatable_strings_from = ["frappe", "erpnext"]
employee_holiday_list = ["hrms.utils.holiday_list.get_holiday_list_for_employee"]
export_python_type_annotations = True
require_type_annotated_api_methods = True
repost_allowed_doctypes = ["Expense Claim"]
