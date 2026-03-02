import frappe
from frappe.core.doctype.doctype.test_doctype import new_doctype
from frappe.tests import IntegrationTestCase
from frappe.utils.weasyprint import PrintFormatGenerator
from frappe.www.printview import get_html_and_style
from unittest.mock import patch


class PrintViewTest(IntegrationTestCase):
	def test_print_view_without_errors(self):
		user = frappe.get_last_doc("User")

		messages_before = frappe.get_message_log()
		ret = get_html_and_style(doc=user.as_json(), print_format="Standard", no_letterhead=1)
		messages_after = frappe.get_message_log()

		if len(messages_after) > len(messages_before):
			new_messages = messages_after[len(messages_before) :]
			self.fail("Print view showing error/warnings: \n" + "\n".join(str(msg) for msg in new_messages))

		# html should exist
		self.assertTrue(bool(ret["html"]))

	def test_print_error(self):
		"""Print failures shouldn't generate PDF with failure message but instead escalate the error"""
		doctype = new_doctype(is_submittable=1).insert()

		doc = frappe.new_doc(doctype.name)
		doc.insert()
		doc.submit()
		doc.cancel()

		# cancelled doc can't be printed by default
		self.assertRaises(frappe.PermissionError, frappe.attach_print, doc.doctype, doc.name)

	def test_builder_header_footer_render_without_letterhead(self):
		generator = PrintFormatGenerator.__new__(PrintFormatGenerator)
		generator.letterhead = None
		generator.layout = {"header": "<div>Header</div>", "footer": "<div>Footer</div>"}
		generator.context = frappe._dict(
			{
				"layout": frappe._dict(generator.layout),
				"doc": frappe._dict({}),
				"letterhead": None,
			}
		)

		with patch("frappe.utils.weasyprint.frappe.render_template") as render_template:
			render_template.side_effect = ["header-html", "footer-html"]
			header_html, footer_html = generator.get_header_footer_html()

		self.assertEqual(header_html, "header-html")
		self.assertEqual(footer_html, "footer-html")
		render_template.assert_any_call("templates/print_format/print_header.html", generator.context)
		render_template.assert_any_call("templates/print_format/print_footer.html", generator.context)
