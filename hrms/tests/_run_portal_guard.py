import unittest


def run():
	from hrms.tests.test_portal_checkin_guard import TestPortalCheckinGuard

	res = unittest.TextTestRunner(verbosity=1).run(
		unittest.TestLoader().loadTestsFromTestCase(TestPortalCheckinGuard)
	)
	out = [f"RESULT failures={len(res.failures)} errors={len(res.errors)} ran={res.testsRun}"]
	for t, e in list(res.errors) + list(res.failures):
		out.append(f"--- {t._testMethodName}\n{e[-800:]}")
	return "\n".join(out)
