import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.setup import RECOMMENDATIONS, set_feedback_recommendations


class TestFeedbackRecommendation(IntegrationTestCase):
	def test_feedback_ends_in_a_recommendation(self):
		set_feedback_recommendations(commit=False)
		field = frappe.get_meta("Interview Feedback").get_field("result")
		self.assertEqual([o for o in field.options.split("\n") if o], list(RECOMMENDATIONS))
		self.assertEqual(field.label, "Recommendation")

	def test_feedback_given_before_keeps_its_meaning(self):
		from hrms.ats.setup import OLD_RESULT_TO_RECOMMENDATION

		self.assertEqual(OLD_RESULT_TO_RECOMMENDATION, {"Cleared": "Recommend", "Rejected": "Reject"})
