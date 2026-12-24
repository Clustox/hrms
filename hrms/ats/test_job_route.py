# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.test_pipeline import make_job


def same_title_job(title: str, **kwargs):
	"""make_job adds a random word to the title; these tests want the same title on purpose."""
	job = make_job(title, **kwargs)
	job.job_title = title
	return job


class TestJobRoute(IntegrationTestCase):
	def setUp(self):
		self.title = f"_Test Route Role {frappe.generate_hash(length=6)}"

	def test_a_repeat_title_gets_a_numbered_route(self):
		first = same_title_job(self.title).insert()
		second = same_title_job(self.title).insert()
		third = same_title_job(self.title).insert()
		self.assertEqual(second.route, f"{first.route}-2")
		self.assertEqual(third.route, f"{first.route}-3")

	def test_the_first_job_keeps_the_plain_route(self):
		first = same_title_job(self.title).insert()
		self.assertFalse(first.route.endswith("-2"))

	def test_saving_again_does_not_change_the_route(self):
		first = same_title_job(self.title).insert()
		second = same_title_job(self.title).insert()
		route = second.route
		second.reload()
		second.description = "changed"
		second.save()
		self.assertEqual(second.route, route)
		first.reload()
		first.save()
		self.assertFalse(first.route.endswith("-2"))

	def test_a_route_typed_by_a_person_is_not_changed(self):
		first = same_title_job(self.title).insert()
		clash = same_title_job(self.title, route=first.route)
		self.assertRaises(frappe.ValidationError, clash.insert)

	def test_a_typed_free_route_is_kept(self):
		route = f"jobs/custom/{frappe.generate_hash(length=8)}"
		job = same_title_job(self.title, route=route).insert()
		self.assertEqual(job.route, route)
