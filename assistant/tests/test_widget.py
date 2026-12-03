from pathlib import Path

from django.test import TestCase
from django.urls import reverse

from accounts.models import Role
from accounts.tests.helpers import make_user

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class AssistantWidgetTests(TestCase):
    def test_widget_is_rendered_for_citizens_but_not_staff(self):
        citizen = make_user("citizen@example.com", Role.CITIZEN)
        self.client.force_login(citizen)
        citizen_page = self.client.get(reverse("complaints:my_complaints"))
        self.assertContains(citizen_page, 'id="assistantLauncher"')
        self.assertContains(citizen_page, "js/assistant.js")

        officer = make_user("officer@example.com", Role.OFFICER)
        self.client.force_login(officer)
        staff_page = self.client.get(reverse("officer:dashboard"))
        self.assertEqual(staff_page.status_code, 200)
        self.assertNotContains(staff_page, 'id="assistantLauncher"')

    def test_model_output_is_inserted_as_text_not_html(self):
        script = (PROJECT_ROOT / "static" / "js" / "assistant.js").read_text(encoding="utf-8")

        self.assertIn("content.textContent = text", script)
        self.assertNotIn(".innerHTML", script)
