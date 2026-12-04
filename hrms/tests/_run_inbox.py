import unittest


def run():
	from hrms.tests.test_approvals_inbox import TestApprovalsInbox

	res = unittest.TextTestRunner(verbosity=1).run(
		unittest.TestLoader().loadTestsFromTestCase(TestApprovalsInbox)
	)
	out = [f"RESULT failures={len(res.failures)} errors={len(res.errors)} ran={res.testsRun}"]
	for t, e in list(res.errors) + list(res.failures):
		out.append(f"--- {t._testMethodName}\n{e[-500:]}")
	return "\n".join(out)
