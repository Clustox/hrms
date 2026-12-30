# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""A job opening's web route comes from its company and title, so hiring again for the same role
would clash with the earlier opening ("Route must be unique"). A route made by the system gets a
number added instead (-2, -3, ...). A route someone typed in is left alone, so a clash on it still
shows as an error."""

import frappe


def note_typed_route(doc, method=None) -> None:
	"""Before validate: the route is empty here unless a person filled it in (or it was saved earlier)."""
	doc.flags.route_was_given = bool(doc.route)


def make_route_unique(doc, method=None) -> None:
	"""Validate: the standard validate has already built the route from company and title."""
	if doc.flags.get("route_was_given") or not doc.route:
		return
	base = doc.route
	route, number = base, 2
	while frappe.db.exists("Job Opening", {"route": route, "name": ("!=", doc.name)}):
		route = f"{base}-{number}"
		number += 1
	doc.route = route
