import frappe
from frappe.tests.utils import FrappeTestCase
from hrms.leave_rules import validate_leave_application


class TestHalfDayRule(FrappeTestCase):
    def setUp(self):
        self.emp = frappe.get_all("Employee", filters={"status": "Active"}, limit=1)[0].name
        # make the applicant == session user so leave_rules._bypass returns False
        # (override roles only bypass when acting on ANOTHER employee's behalf)
        frappe.db.set_value("Employee", self.emp, "user_id", frappe.session.user)

    def _app(self, leave_type):
        return frappe.get_doc({
            "doctype": "Leave Application", "employee": self.emp, "leave_type": leave_type,
            "from_date": "2026-11-10", "to_date": "2026-11-10", "half_day": 1,
            "total_leave_days": 0.5,
        })

    def test_half_day_blocked_for_non_casual(self):
        with self.assertRaises(frappe.ValidationError) as cm:
            validate_leave_application(self._app("Annual Leave"))
        self.assertIn("Half-day", str(cm.exception))

    def test_half_day_allowed_for_casual(self):
        # Casual half-day must not raise the half-day error (other rules may still apply)
        try:
            validate_leave_application(self._app("Casual Leave"))
        except frappe.ValidationError as ex:
            self.assertNotIn("Half-day", str(ex))


POLICY_LEAVE_TYPES = (
    "Annual Leave", "Casual Leave", "Sick Leave", "Marriage Leave", "Hajj Umrah Leave",
    "Maternity Leave", "Paternity Leave", "Compensatory Off", "Bereavement Leave", "Religious Leave",
    "Leave Without Pay",
)


class TestNoAdvanceNotice(FrappeTestCase):
    """No leave type needs advance notice: leave can be applied for any time before its start date, and
    up to 60 days after it. (Marriage Leave used to need 45 days' notice.)"""

    def setUp(self):
        self.emp = frappe.get_all("Employee", filters={"status": "Active"}, limit=1)[0].name
        # the applicant is the session user, so the HR/Admin bypass does not apply
        frappe.db.set_value("Employee", self.emp, "user_id", frappe.session.user)
        # an ordinary employee: HR / Administrator are exempt from the backdate window
        from unittest.mock import patch

        patcher = patch("frappe.get_roles", return_value=["Employee"])
        patcher.start()
        self.addCleanup(patcher.stop)
        # every type in the policy, whether or not this site has them yet (rolled back after the test)
        for name in POLICY_LEAVE_TYPES:
            if not frappe.db.exists("Leave Type", name):
                frappe.get_doc({"doctype": "Leave Type", "leave_type_name": name}).insert(ignore_permissions=True)

    def _app(self, leave_type, starts_in, days=1):
        from frappe.utils import add_days, today

        start = add_days(today(), starts_in)
        return frappe.get_doc({
            "doctype": "Leave Application", "employee": self.emp, "leave_type": leave_type,
            "from_date": start, "to_date": add_days(start, days - 1), "total_leave_days": days,
        })

    def _notice_error(self, leave_type, starts_in):
        """The notice error, if the policy rules raise it (other rules, such as gender or probation, may
        still apply to the type and are not what is tested here)."""
        from hrms.leave_rules import validate_backdate_limit

        doc = self._app(leave_type, starts_in)
        for check in (validate_leave_application, validate_backdate_limit):
            try:
                check(doc)
            except frappe.ValidationError as ex:
                if "notice" in str(ex).lower() and "resignation" not in str(ex).lower():
                    return str(ex)
        return None

    def test_no_leave_type_needs_notice(self):
        types = frappe.get_all("Leave Type", pluck="name")
        self.assertTrue(types)
        for leave_type in types:
            for starts_in in (0, 1, 3, 10, 44, 45, 60):
                self.assertIsNone(self._notice_error(leave_type, starts_in), f"{leave_type} +{starts_in}d")

    def test_marriage_leave_can_start_tomorrow(self):
        validate_leave_application(self._app("Marriage Leave", 1))

    def test_apply_up_to_60_days_after_the_start_date_for_every_type(self):
        from hrms.leave_rules import validate_backdate_limit

        for leave_type in frappe.get_all("Leave Type", pluck="name"):
            validate_backdate_limit(self._app(leave_type, -60))  # 60 days after the start: allowed
            validate_backdate_limit(self._app(leave_type, -30))
            validate_backdate_limit(self._app(leave_type, -1))
            validate_backdate_limit(self._app(leave_type, 5))  # before the start: allowed

    def test_more_than_60_days_after_the_start_date_is_still_blocked(self):
        from hrms.leave_rules import validate_backdate_limit

        for leave_type in frappe.get_all("Leave Type", pluck="name"):
            with self.assertRaises(frappe.ValidationError, msg=leave_type):
                validate_backdate_limit(self._app(leave_type, -61))


class TestBackdateApproverBypass(FrappeTestCase):
    """A manager/approver acting on someone else's request is never blocked by the
    backdate window, so they can approve at any time after the leave was raised."""

    def setUp(self):
        self.emp = frappe.get_all("Employee", filters={"status": "Active"}, limit=1)[0].name
        from unittest.mock import patch

        # a plain (non-override) approver -- an HR role would bypass for other reasons
        patcher = patch("frappe.get_roles", return_value=["Employee"])
        patcher.start()
        self.addCleanup(patcher.stop)

    def _app(self, starts_in):
        from frappe.utils import add_days, today

        start = add_days(today(), starts_in)
        return frappe.get_doc({
            "doctype": "Leave Application", "employee": self.emp, "leave_type": "Casual Leave",
            "from_date": start, "to_date": start, "total_leave_days": 1,
        })

    def test_approver_not_blocked_by_backdate(self):
        from hrms.leave_rules import validate_backdate_limit

        # applicant is someone OTHER than the current (approver) session user
        frappe.db.set_value("Employee", self.emp, "user_id", "not-the-approver@example.com")
        validate_backdate_limit(self._app(-10))  # 10 days back -- must NOT raise for the approver

    def test_applicant_still_blocked_by_backdate(self):
        from hrms.leave_rules import validate_backdate_limit

        frappe.db.set_value("Employee", self.emp, "user_id", frappe.session.user)  # applicant == saver
        with self.assertRaises(frappe.ValidationError):
            validate_backdate_limit(self._app(-10))


class TestSandwichRuleRemoved(FrappeTestCase):
    """The sandwich-leave rule (Casual leave on BOTH sides of a holiday/weekend run)
    has been removed per HR. A Casual leave whose neighbouring days are holidays --
    even with another leave beyond the holiday run -- must no longer be blocked. The
    separate Casual-adjacency rule (§6: cannot abut a NAMED public holiday or a leave
    on the immediately adjacent day) is unchanged, so this scenario has weekends (not
    named public holidays) adjacent and no leave on the immediately adjacent day."""

    def test_casual_bridging_a_weekend_with_leave_beyond_is_allowed(self):
        from unittest.mock import patch
        import hrms.leave_rules as lr

        doc = frappe._dict({
            "doctype": "Leave Application", "name": "new", "employee": "EMP-TEST",
            "leave_type": "Casual Leave", "half_day": 0,
            "from_date": "2026-11-13", "to_date": "2026-11-13", "total_leave_days": 1,
        })
        # a confirmed, non-resigning employee, so only the Casual adjacency/sandwich
        # paths are in play
        emp = frappe._dict({
            "gender": "Male", "date_of_joining": "2020-01-01",
            "final_confirmation_date": "2020-04-01", "relieving_date": None,
        })
        # neighbouring days are ordinary weekends (not named public holidays) and no
        # leave sits on the immediately adjacent day -- so §6 passes; the only thing
        # that used to block this was the (now removed) sandwich rule.
        with patch.object(lr, "_bypass", return_value=False), patch.object(
            lr.frappe, "get_doc", return_value=emp
        ), patch.object(lr, "_holiday_list", return_value="HL"), patch.object(
            lr, "_is_public_holiday", return_value=False
        ), patch.object(lr, "_other_leave_on", return_value=False):
            lr.validate_leave_application(doc)  # must not raise -- sandwich rule is gone

    def test_module_no_longer_defines_the_sandwich_helper(self):
        import hrms.leave_rules as lr

        self.assertFalse(hasattr(lr, "_sandwiched_on"))


class TestStuckLeaveFlagging(FrappeTestCase):
    """A leave left Approved-but-draft that can never submit (e.g. approved beyond
    the employee's balance) must be surfaced ONCE and then stay quiet -- not
    error-logged on every scheduler tick. These guard that throttling."""

    def test_flag_opens_a_todo_and_logs_once_when_not_yet_flagged(self):
        from unittest.mock import patch, MagicMock
        import hrms.leave_rules as lr

        todo = MagicMock()
        with patch.object(lr.frappe.db, "exists", return_value=False) as m_exists, patch.object(
            lr.frappe.db, "get_value", return_value="approver@example.com"
        ), patch.object(lr.frappe, "log_error") as m_log, patch.object(
            lr.frappe, "get_doc", return_value=todo
        ) as m_getdoc, patch.object(lr.frappe.db, "commit"):
            lr.flag_stuck_leave("HR-LAP-TEST-1")

        m_exists.assert_called_once()  # checked for an existing open ToDo first
        m_log.assert_called_once()  # logged exactly once
        todo.insert.assert_called_once()  # opened a ToDo
        created = m_getdoc.call_args.args[0]
        self.assertEqual(created["doctype"], "ToDo")
        self.assertEqual(created["reference_name"], "HR-LAP-TEST-1")
        self.assertEqual(created["allocated_to"], "approver@example.com")

    def test_flag_is_silent_when_a_todo_is_already_open(self):
        from unittest.mock import patch
        import hrms.leave_rules as lr

        with patch.object(lr.frappe.db, "exists", return_value=True), patch.object(
            lr.frappe, "log_error"
        ) as m_log, patch.object(lr.frappe, "get_doc") as m_getdoc:
            lr.flag_stuck_leave("HR-LAP-TEST-1")

        m_log.assert_not_called()  # no repeat log while the ToDo is open
        m_getdoc.assert_not_called()  # no duplicate ToDo

    def test_submit_approved_drafts_flags_instead_of_raising_on_failure(self):
        from unittest.mock import patch
        import hrms.leave_rules as lr

        with patch.object(lr.frappe, "get_all", return_value=["HR-LAP-TEST-1"]), patch.object(
            lr, "submit_approved_leave", side_effect=Exception("Insufficient leave balance")
        ), patch.object(lr.frappe.db, "rollback") as m_rb, patch.object(
            lr, "flag_stuck_leave"
        ) as m_flag:
            lr.submit_approved_drafts()  # must not raise

        m_rb.assert_called_once()  # bad leave rolled back
        m_flag.assert_called_once_with("HR-LAP-TEST-1")  # and flagged, not re-raised
