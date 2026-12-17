"""Interviews on the calendar.

Every interview gets one Frappe Event (linked back to it). When the recruiter has connected a Google
Calendar, the Event is synced to it by Frappe's own Google Calendar integration, which adds a Google
Meet link and sends the invitation to the interviewers and the candidate. Without a connected
calendar the Event still shows on the Frappe calendar. Rescheduling the interview moves the Event;
cancelling the interview removes it.
"""

import frappe
from frappe.utils import add_days, get_datetime, now_datetime

ACTIVE_STATUSES = ("Pending", "Under Review")


def get_interview_event(interview: str) -> str | None:
	return frappe.db.get_value("Event", {"reference_doctype": "Interview", "reference_docname": interview})


def google_calendar_for(user: str) -> str | None:
	"""The user's own enabled Google Calendar, if they connected one."""
	return frappe.db.get_value("Google Calendar", {"user": user, "enable": 1}, "name")


def event_times(interview) -> tuple:
	day = str(interview.scheduled_on)
	return get_datetime(f"{day} {interview.from_time}"), get_datetime(f"{day} {interview.to_time}")


def participants(interview) -> list[dict]:
	rows = [
		{"reference_doctype": "User", "reference_docname": d.interviewer, "email": d.interviewer}
		for d in interview.interview_details
		if d.interviewer
	]
	email = frappe.db.get_value("Job Applicant", interview.job_applicant, "email_id")
	if email:
		rows.append({"reference_doctype": "Job Applicant", "reference_docname": interview.job_applicant, "email": email})
	return rows


def google_freebusy(emails: list[str], start, end, user: str | None = None) -> dict:
	"""What Google Calendar says about these people between two moments (site time): {"busy": {email: [(from,
	to), ...]}, "hidden": [emails whose calendar Google would not show us]}. It uses the signed-in
	recruiter's own connected Google Calendar. Nothing is returned (and nothing fails) when they have
	none, or when Google cannot be reached."""
	user = user or frappe.session.user
	calendar = google_calendar_for(user)
	if not calendar or not emails:
		return {"busy": {}, "hidden": []}
	try:
		from datetime import datetime
		from zoneinfo import ZoneInfo

		from frappe.integrations.doctype.google_calendar.google_calendar import get_google_calendar_object
		from frappe.utils import get_system_timezone

		tz = ZoneInfo(get_system_timezone())
		service, _account = get_google_calendar_object(calendar)
		body = {
			"timeMin": start.replace(tzinfo=tz).isoformat(),
			"timeMax": end.replace(tzinfo=tz).isoformat(),
			"timeZone": tz.key,
			"items": [{"id": email} for email in emails],
		}
		result = service.freebusy().query(body=body).execute()

		def local(value: str):
			return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(tz).replace(tzinfo=None)

		busy, hidden = {}, []
		for email, data in (result.get("calendars") or {}).items():
			if data.get("errors"):
				hidden.append(email)
				continue
			busy[email] = [(local(b["start"]), local(b["end"])) for b in data.get("busy", [])]
		return {"busy": busy, "hidden": hidden}
	except Exception:
		frappe.log_error(title="ATS Google free/busy failed")
		return {"busy": {}, "hidden": []}


def busy_slots(interviewers: list[str], starts_on, ends_on, ignore_interview: str | None = None) -> dict:
	"""When these interviewers are busy between two moments: {"slots": [...], "hidden": [...]}. Each slot
	is {who, source, title, from, to}. Frappe's own events cover their other interviews and anything Frappe
	synced from their calendars; Google's free/busy adds what is in their Google Calendar."""
	if not interviewers:
		return {"slots": [], "hidden": []}
	event = frappe.qb.DocType("Event")
	part = frappe.qb.DocType("Event Participants")
	query = (
		frappe.qb.from_(event)
		.join(part)
		.on(part.parent == event.name)
		.select(part.email, event.subject, event.starts_on, event.ends_on)
		.where(part.email.isin(interviewers))
		.where(event.status == "Open")
		.where(event.starts_on < ends_on)
		.where(event.ends_on > starts_on)
	)
	own = None
	if ignore_interview:
		query = query.where(
			(event.reference_doctype.isnull()) | (event.reference_doctype != "Interview") | (event.reference_docname != ignore_interview)
		)
		own_name = get_interview_event(ignore_interview)
		if own_name:
			own = tuple(get_datetime(v) for v in frappe.db.get_value("Event", own_name, ["starts_on", "ends_on"]))

	slots = [
		{"who": r.email, "source": "ATS", "title": r.subject, "from": r.starts_on, "to": r.ends_on}
		for r in query.run(as_dict=True)
	]
	google = google_freebusy(interviewers, starts_on, ends_on)
	for who, blocks in google["busy"].items():
		for block_from, block_to in blocks:
			if own and (block_from, block_to) == own:
				continue  # this interview's own event, as Google has it
			slots.append({"who": who, "source": "Google Calendar", "title": frappe._("Busy"), "from": block_from, "to": block_to})
	slots.sort(key=lambda slot: (slot["who"], slot["from"]))
	return {"slots": slots, "hidden": google["hidden"]}


def find_conflicts(interviewers: list[str], starts_on, ends_on, ignore_interview: str | None = None) -> dict[str, list[str]]:
	"""Which of these interviewers are busy at that time, and with what (their other interviews, what
	Frappe synced from their calendars, and what Google Calendar shows as busy)."""
	busy: dict[str, list[str]] = {}
	for slot in busy_slots(interviewers, starts_on, ends_on, ignore_interview)["slots"]:
		span = f"{slot['from']:%H:%M}-{slot['to']:%H:%M}"
		busy.setdefault(slot["who"], []).append(f"{slot['title']} ({span}, {slot['source']})")
	return busy


@frappe.whitelist()
def get_availability(interviewers: str | list, scheduled_on: str, interview: str | None = None) -> dict:
	"""For the Check Availability button: every busy slot of these interviewers on that day, from Frappe
	and from Google, so the free time between is visible."""
	import json

	frappe.has_permission("Interview", "read", throw=True)
	names = json.loads(interviewers) if isinstance(interviewers, str) else list(interviewers or [])
	day = str(scheduled_on)
	result = busy_slots(names, get_datetime(f"{day} 00:00:00"), get_datetime(f"{day} 23:59:59"), interview)
	return {
		"google_connected": bool(google_calendar_for(frappe.session.user)),
		"hidden": result["hidden"],
		"slots": [
			{"who": s["who"], "source": s["source"], "title": s["title"], "from": f"{s['from']:%H:%M}", "to": f"{s['to']:%H:%M}"}
			for s in result["slots"]
		],
	}


@frappe.whitelist()
def check_slot(interviewers: str | list, scheduled_on: str, from_time: str, to_time: str) -> dict:
	"""For the schedule dialog: who is busy at that time (their other interviews, their Frappe calendar and
	their Google Calendar), and whether Google Calendar is connected at all."""
	frappe.has_permission("Interview", "create", throw=True)
	return {
		"busy": check_interviewers_free(interviewers, scheduled_on, from_time, to_time),
		"google_connected": bool(google_calendar_for(frappe.session.user)),
	}


@frappe.whitelist()
def check_interviewers_free(interviewers: str | list, scheduled_on: str, from_time: str, to_time: str, interview: str | None = None) -> dict:
	"""For the schedule dialog: who is busy at that time."""
	import json

	names = json.loads(interviewers) if isinstance(interviewers, str) else list(interviewers or [])
	day = str(scheduled_on)
	return find_conflicts(names, get_datetime(f"{day} {from_time}"), get_datetime(f"{day} {to_time}"), interview)


def warn_about_conflicts(interview, method=None) -> None:
	"""Interview hook: a warning, not a block, when an interviewer is already busy then."""
	if not (interview.scheduled_on and interview.from_time and interview.to_time):
		return
	starts_on, ends_on = event_times(interview)
	busy = find_conflicts([d.interviewer for d in interview.interview_details if d.interviewer], starts_on, ends_on, interview.name)
	if busy:
		lines = "".join(f"<li>{frappe.utils.escape_html(who)}: {frappe.utils.escape_html(', '.join(what))}</li>" for who, what in busy.items())
		frappe.msgprint(
			frappe._("Already busy at this time:") + f"<ul>{lines}</ul>", title=frappe._("Interviewer not free"), indicator="orange"
		)


def sync_interview_event(interview, method=None) -> None:
	"""Interview hook: create the Event, or move it when the time or the people changed. A cancelled
	or discarded interview loses its Event."""
	if interview.docstatus == 2 or interview.status == "Cancelled":
		if get_interview_event(interview.name):
			from hrms.ats.notifications import interview_changed

			interview_changed(interview, "cancelled")
		delete_interview_event(interview)
		return
	if not (interview.scheduled_on and interview.from_time and interview.to_time):
		return

	applicant_name = frappe.db.get_value("Job Applicant", interview.job_applicant, "applicant_name") or interview.job_applicant
	starts_on, ends_on = event_times(interview)

	name = get_interview_event(interview.name)
	from hrms.ats.notifications import interview_changed

	if name:
		event = frappe.get_doc("Event", name)
		if (get_datetime(event.starts_on), get_datetime(event.ends_on)) != (starts_on, ends_on):
			interview_changed(interview, "rescheduled")
	else:
		interview_changed(interview, "scheduled")
		event = frappe.new_doc("Event")
		event.update({"event_type": "Private", "reference_doctype": "Interview", "reference_docname": interview.name})
		calendar = google_calendar_for(frappe.session.user)
		if calendar:
			event.update(calendar_flags(interview, calendar))

	event.update(
		{
			"subject": f"Interview: {interview.interview_type} - {applicant_name}",
			"starts_on": starts_on,
			"ends_on": ends_on,
			"description": event_description(interview),
		}
	)
	event.set("event_participants", participants(interview))
	event.flags.ignore_permissions = True
	event.flags.ats_from_interview = True  # so follow_event_time does not echo this back
	event.save() if name else event.insert()
	if not name:
		finish_new_interview_event(interview, event.name)


def is_online(interview) -> bool:
	"""Interviews made before the mode existed count as online."""
	return (interview.get("interview_mode") or "Online") == "Online"


def calendar_flags(interview, calendar: str) -> dict:
	"""Book the slot in the recruiter's Google Calendar, and ask for a Meet link only when the interview is online."""
	return {"sync_with_google_calendar": 1, "google_calendar": calendar, "add_video_conferencing": 1 if is_online(interview) else 0}


def event_description(interview) -> str:
	lines = [interview.job_opening or ""]
	if not is_online(interview) and interview.get("interview_location"):
		lines.append(f"Location: {interview.interview_location}")
	return chr(10).join(line for line in lines if line)


def copy_meet_link(interview, event_name: str) -> str:
	"""Keep the Meet link Google made on the interview, so the e-mails and the form show it."""
	if not is_online(interview):
		return ""
	if not interview.get("meeting_link"):
		link = frappe.db.get_value("Event", event_name, "google_meet_link")
		if link:
			interview.db_set("meeting_link", link, update_modified=False)
			interview.meeting_link = link
	return interview.get("meeting_link") or ""


def finish_new_interview_event(interview, event_name: str) -> None:
	"""The calendar slot exists and Google has made the Meet link: now tell the candidate and the
	interviewers, so the messages carry the link."""
	link = copy_meet_link(interview, event_name)
	if is_online(interview) and not link and not (frappe.flags.in_test or frappe.flags.in_import or frappe.flags.in_migrate):
		frappe.msgprint(
			frappe._("No Google Meet link was created, because your Google Calendar is not connected. Paste a link in Meeting Link on the interview."),
			indicator="orange",
			alert=True,
		)
	from hrms.ats.interview_invite import send_invitation

	send_invitation(interview)


def delete_interview_event(interview) -> None:
	name = get_interview_event(interview.name)
	if name:
		frappe.delete_doc("Event", name, ignore_permissions=True)


# ---- changes made in Google Calendar

GOOGLE_RESPONSE = {"accepted": "Yes", "declined": "No", "tentative": "Maybe"}


def follow_event_time(event, method=None) -> None:
	"""Event hook: when the time of an interview's Event changes (Frappe's Google sync pulled a
	reschedule made in Google Calendar), the interview follows it."""
	if event.reference_doctype != "Interview" or event.flags.get("ats_from_interview") or not event.starts_on:
		return
	if not frappe.db.exists("Interview", event.reference_docname):
		return

	interview = frappe.get_doc("Interview", event.reference_docname)
	starts_on = get_datetime(event.starts_on)
	ends_on = get_datetime(event.ends_on) if event.ends_on else starts_on
	if (starts_on, ends_on) == event_times(interview):
		return
	interview.db_set(
		{"scheduled_on": starts_on.date(), "from_time": starts_on.time(), "to_time": ends_on.time()}
	)
	interview.notify_update()

	from hrms.ats.notifications import interview_changed

	interview_changed(interview, "rescheduled")


def apply_google_event(event_name: str, google_event: dict) -> int:
	"""Copy the attendees' answers from a Google Calendar event onto the Frappe Event and show the
	candidate's answer on the interview. Returns how many answers changed."""
	event = frappe.get_doc("Event", event_name)
	answers = {
		(a.get("email") or "").strip().lower(): GOOGLE_RESPONSE.get(a.get("responseStatus"))
		for a in google_event.get("attendees", [])
	}
	changed = 0
	for row in event.event_participants:
		answer = answers.get((row.email or "").strip().lower())
		if answer and row.attending != answer:
			row.attending = answer
			changed += 1

	if changed:
		event.flags.ignore_permissions = True
		event.flags.ats_from_interview = True
		event.save()

	if event.reference_doctype == "Interview":
		candidate = next((r for r in event.event_participants if r.reference_doctype == "Job Applicant"), None)
		if candidate and frappe.db.exists("Interview", event.reference_docname):
			frappe.db.set_value("Interview", event.reference_docname, "candidate_response", candidate.attending or "", update_modified=False)
	return changed


def fetch_google_event(event) -> dict | None:
	"""The event as Google has it (this is the only call out to Google)."""
	from frappe.integrations.doctype.google_calendar.google_calendar import get_google_calendar_object

	service, _account = get_google_calendar_object(event.google_calendar)
	return (
		service.events()
		.get(calendarId=event.google_calendar_id, eventId=event.google_calendar_event_id)
		.execute()
	)


def poll_rsvps() -> None:
	"""Scheduled: read the answers to interview invitations. Only interviews from yesterday on are
	asked about. One failing event does not stop the rest."""
	events = frappe.get_all(
		"Event",
		filters={
			"reference_doctype": "Interview",
			"google_calendar_event_id": ["is", "set"],
			"starts_on": [">=", add_days(now_datetime(), -1)],
		},
		fields=["name", "google_calendar", "google_calendar_id", "google_calendar_event_id"],
	)
	for event in events:
		try:
			google_event = fetch_google_event(frappe._dict(event))
			if google_event:
				apply_google_event(event.name, google_event)
		except Exception:
			frappe.log_error(title=f"ATS RSVP poll failed ({event.name})")
