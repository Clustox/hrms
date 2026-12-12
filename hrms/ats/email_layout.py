# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""One look for every e-mail the ATS sends: a coloured header with the company name, the message,
and a quiet footer. Built from tables with inline styles, which is what mail programs render reliably.

`layout()` is used by the standard e-mail templates (the company is a template variable) and by the
messages the code writes itself (the company is plain text).
"""

FONT = "Arial, Helvetica, sans-serif"
TEXT = "#1f2933"
MUTED = "#5d6a70"
BRAND = "#0d6b73"
LINE = "#e3e8ea"
PAGE = "#f4f6f7"


def layout(body: str, company: str = "{{ company }}", footer: str | None = None) -> str:
	footer = footer or f"This message was sent by {company}. If you were not expecting it, you can ignore it."
	return (
		f'<div style="background: {PAGE}; padding: 24px 12px; font-family: {FONT};">'
		'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
		f'style="max-width: 600px; margin: 0 auto; background: #ffffff; border: 1px solid {LINE}; border-radius: 6px;">'
		f'<tr><td style="background: {BRAND}; padding: 16px 28px; color: #ffffff; font-size: 17px; font-weight: bold; '
		f'border-radius: 6px 6px 0 0;">{company}</td></tr>'
		f'<tr><td style="padding: 28px; font-size: 15px; line-height: 1.6; color: {TEXT};">{body}</td></tr>'
		f'<tr><td style="padding: 16px 28px; border-top: 1px solid {LINE}; font-size: 12px; line-height: 1.5; color: {MUTED};">{footer}</td></tr>'
		"</table></div>"
	)


def paragraph(text: str, last: bool = False) -> str:
	return f'<p style="margin: 0 0 {0 if last else 16}px;">{text}</p>'


def _row(label: str, value: str) -> str:
	return (
		f'<tr><td style="padding: 4px 16px 4px 0; color: {MUTED}; white-space: nowrap; vertical-align: top;">{label}</td>'
		f'<td style="padding: 4px 0; font-weight: bold;">{value}</td></tr>'
	)


def details(rows: list[tuple], each: tuple | None = None) -> str:
	"""A small panel of label and value pairs. A row may carry a third item, a template condition that
	decides whether the row is shown. `each` is (list name, label, value): one more row for every item of
	that list in the template context, with the item available as `item`."""
	cells = ""
	for label, value, *condition in rows:
		row = _row(label, value)
		cells += "{% if " + condition[0] + " %}" + row + "{% endif %}" if condition else row
	if each:
		items, label, value = each
		cells += "{% for item in " + items + " %}" + _row(label, value) + "{% endfor %}"
	return (
		f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin: 0 0 20px; padding: 12px 16px; '
		f'background: {PAGE}; border-radius: 4px; width: 100%;">{cells}</table>'
	)


def button(label: str, url: str, primary: bool = True) -> str:
	"""A button. The class `btn` keeps the e-mail wrapper from restyling it like an ordinary link."""
	if primary:
		style = "background: #1e7a46; color: #ffffff; padding: 12px 24px; font-weight: bold;"
	else:
		style = f"border: 1px solid #8a949b; color: {TEXT}; padding: 11px 23px;"
	return f'<a class="btn" href="{url}" style="display: inline-block; {style} text-decoration: none; border-radius: 4px;">{label}</a>'


def buttons(*items: str) -> str:
	cells = "".join(f'<td style="padding-right: 12px;">{item}</td>' for item in items)
	return f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin: 0 0 20px;"><tr>{cells}</tr></table>'


def small(text: str) -> str:
	return f'<p style="margin: 0 0 16px; font-size: 13px; color: {MUTED};">{text}</p>'
