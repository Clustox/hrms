import frappe
import unittest

from hrms.ats.job_list import NEGOTIABLE, is_negotiable, salary_text


class TestJobList(unittest.TestCase):
	def test_no_salary_is_negotiable(self):
		self.assertEqual(salary_text(0, 0), NEGOTIABLE)
		self.assertEqual(salary_text(None, None, "PKR"), NEGOTIABLE)

	def test_flag_wins_over_salary(self):
		self.assertEqual(salary_text(100, 200, None, True), NEGOTIABLE)

	def test_range_shown(self):
		self.assertEqual(salary_text(120000, 180000), "120,000 - 180,000")
		self.assertEqual(salary_text(120000, 0), "From 120,000")
		self.assertEqual(salary_text(0, 180000), "Up to 180,000")

	def test_is_negotiable(self):
		self.assertTrue(is_negotiable(frappe._dict(lower_range=0, upper_range=0)))
		self.assertFalse(is_negotiable(frappe._dict(lower_range=1, upper_range=0)))
