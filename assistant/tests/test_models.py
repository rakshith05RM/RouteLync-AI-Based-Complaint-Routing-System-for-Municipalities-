from django.test import TestCase

from accounts.models import Role
from accounts.tests.helpers import make_user
from assistant.models import ChatMessage


class ChatMessageTests(TestCase):
    def test_messages_are_attached_to_their_user(self):
        citizen = make_user("citizen@example.com", Role.CITIZEN)
        other = make_user("other@example.com", Role.CITIZEN)
        message = ChatMessage.objects.create(
            user=citizen,
            role=ChatMessage.Role.USER,
            content="Where is my complaint?",
        )

        self.assertEqual(list(citizen.assistant_messages.all()), [message])
        self.assertFalse(other.assistant_messages.exists())
