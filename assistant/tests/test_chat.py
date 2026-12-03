from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import Role
from accounts.tests.helpers import make_department, make_user
from audit.models import AuditLog
from assistant.models import ChatMessage
from assistant.services import (
    API_ERROR_REPLY,
    FALLBACK_REPLY,
    SYSTEM_PROMPT,
    AgentReply,
    execute_tool,
    recent_history_for,
    run_agent,
    strip_reasoning,
)
from complaints.models import Complaint


class AssistantChatTests(TestCase):
    def setUp(self):
        cache.clear()
        self.citizen = make_user("citizen@example.com", Role.CITIZEN)

    def post_message(self, message):
        return self.client.post(
            reverse("assistant:chat"),
            data={"message": message},
            content_type="application/json",
        )

    def test_anonymous_and_non_citizen_users_are_rejected(self):
        self.assertEqual(self.post_message("Hello").status_code, 401)
        for role in (Role.OFFICER, Role.FIELD_WORKER, Role.ADMIN):
            self.client.force_login(make_user(f"{role}@example.com", role))
            self.assertEqual(self.post_message("Hello").status_code, 403)

    def test_chat_endpoint_requires_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.citizen)

        response = csrf_client.post(
            reverse("assistant:chat"),
            data={"message": "Hello"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_citizen_cannot_read_another_citizens_complaint(self):
        other = make_user("other@example.com", Role.CITIZEN)
        complaint = Complaint.objects.create(
            citizen=other,
            title="Private complaint",
            description="A private complaint description.",
        )

        result = execute_tool(
            "get_complaint_status",
            {"complaint_id": complaint.pk},
            user=self.citizen,
        )

        self.assertEqual(result, {"error": "not found"})
        self.assertEqual(
            execute_tool("get_complaint_status", {"complaint_id": complaint.pk}, user=other)["id"],
            complaint.pk,
        )

    def test_my_complaints_tool_returns_only_the_requested_fields_for_current_user(self):
        department = make_department("WATER_SUPPLY", name="Water Supply")
        own = Complaint.objects.create(
            citizen=self.citizen,
            title="Water leak on my road",
            description="A leak is affecting homes on this road.",
            department=department,
        )
        other = make_user("other@example.com", Role.CITIZEN)
        Complaint.objects.create(citizen=other, title="Private", description="Other citizen report.")

        result = execute_tool("get_my_complaints", {}, user=self.citizen)

        self.assertEqual(result, {"complaints": [{
            "id": own.pk,
            "title": own.title,
            "status": own.citizen_status_label,
            "department": "Water Supply",
        }]})

    def test_unknown_tool_and_invalid_arguments_fail_safely(self):
        self.assertEqual(execute_tool("not_a_tool", {}, user=self.citizen), {"error": "unknown tool"})
        self.assertEqual(execute_tool([], {}, user=self.citizen), {"error": "unknown tool"})
        self.assertEqual(
            execute_tool("get_complaint_status", {"complaint_id": "1"}, user=self.citizen),
            {"error": "invalid arguments"},
        )
        self.assertEqual(
            execute_tool(
                "get_my_complaints",
                {"user_id": self.citizen.pk},
                user=self.citizen,
            ),
            {"error": "invalid arguments"},
        )

    def test_agent_stops_after_five_tool_rounds(self):
        client = MagicMock()
        client.chat.return_value.message = SimpleNamespace(
            content="",
            tool_calls=[
                SimpleNamespace(
                    function=SimpleNamespace(name="get_my_complaints", arguments={})
                )
            ],
        )

        result = run_agent(self.citizen, "List my complaints", [], client=client)

        self.assertEqual(client.chat.call_count, 5)
        self.assertEqual(result.content, FALLBACK_REPLY)
        audit = AuditLog.objects.get(action="ASSISTANT_CHAT", user=self.citizen)
        self.assertEqual(audit.details["tools_used"], ["get_my_complaints"])

    def test_agent_sends_tool_result_back_before_answering(self):
        department = make_department("WATER_SUPPLY", name="Water Supply")
        department.description = "Water service issues and leaks."
        department.save()
        client = MagicMock()
        client.chat.side_effect = [
            SimpleNamespace(
                message=SimpleNamespace(
                    content="",
                    tool_calls=[
                        SimpleNamespace(
                            function=SimpleNamespace(
                                name="get_department_info",
                                arguments={"name": "Water Supply"},
                            )
                        )
                    ],
                )
            ),
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Water Supply handles water service issues and leaks.",
                    tool_calls=[],
                )
            ),
        ]

        result = run_agent(
            self.citizen,
            "What does Water Supply handle?",
            [{"role": "user", "content": "Earlier question"}],
            client=client,
        )

        self.assertEqual(result.content, "Water Supply handles water service issues and leaks.")
        self.assertEqual(result.tools_used, ("get_department_info",))
        self.assertEqual(client.chat.call_count, 2)
        first_call = client.chat.call_args_list[0].kwargs
        self.assertEqual(first_call["options"]["num_predict"], 1200)
        self.assertEqual(first_call["messages"][0]["content"], SYSTEM_PROMPT)
        self.assertEqual(first_call["messages"][1]["content"], "Earlier question")
        second_call = client.chat.call_args_list[1].kwargs
        tool_results = [
            item for item in second_call["messages"]
            if isinstance(item, dict) and item.get("role") == "tool"
        ]
        self.assertEqual(len(tool_results), 1)
        self.assertIn("Water service issues and leaks", tool_results[0]["content"])

    @override_settings(ASSISTANT_MAX_MESSAGE_LENGTH=5, ASSISTANT_RATE_LIMIT_PER_MINUTE=1)
    def test_message_length_and_rate_limits(self):
        self.client.force_login(self.citizen)
        with patch("assistant.views.chat_with_user", return_value=AgentReply("Hello", ())):
            self.assertEqual(self.post_message("too long").status_code, 400)
            self.assertEqual(self.post_message("hello").status_code, 200)
            self.assertEqual(self.post_message("again").status_code, 429)

    def test_history_is_limited_to_ten_messages_and_scoped_to_user(self):
        other = make_user("other@example.com", Role.CITIZEN)
        for index in range(12):
            ChatMessage.objects.create(
                user=self.citizen,
                role=ChatMessage.Role.USER if index % 2 == 0 else ChatMessage.Role.ASSISTANT,
                content=f"mine-{index}",
            )
        ChatMessage.objects.create(
            user=other,
            role=ChatMessage.Role.USER,
            content="not mine",
        )
        captured = {}

        def fake_agent(user, message, history):
            captured.update(user=user, message=message, history=history)
            return AgentReply("A friendly reply", ())

        self.client.force_login(self.citizen)
        with patch("assistant.services.run_agent", side_effect=fake_agent):
            response = self.post_message("latest")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(captured["user"], self.citizen)
        self.assertEqual(captured["message"], "latest")
        self.assertEqual(len(captured["history"]), 10)
        self.assertEqual(captured["history"][0]["content"], "mine-2")
        self.assertEqual(captured["history"][-1]["content"], "mine-11")
        self.assertNotIn("not mine", [item["content"] for item in captured["history"]])
        self.assertEqual(ChatMessage.objects.filter(user=self.citizen).count(), 14)

    def test_suggest_department_reuses_existing_classifier(self):
        department = make_department("WATER_SUPPLY", name="Water Supply")
        prediction = SimpleNamespace(department_code=department.code, confidence=0.83)
        with patch("assistant.services.predict", return_value=prediction) as classifier:
            result = execute_tool(
                "suggest_department",
                {"text": "No water supply near my home"},
                user=self.citizen,
            )

        classifier.assert_called_once_with("No water supply near my home")
        self.assertEqual(result, {"department": "Water Supply", "confidence": 0.83})

    def test_api_failure_returns_friendly_message(self):
        client = MagicMock()
        client.chat.side_effect = httpx.ConnectError("private API detail")

        result = run_agent(self.citizen, "What is my status?", [], client=client)

        self.assertEqual(result.content, API_ERROR_REPLY)
        self.assertNotIn("private API detail", result.content)

    def test_endpoint_returns_json_without_transforming_untrusted_output(self):
        unsafe_reply = '<img src=x onerror="alert(1)">'
        self.client.force_login(self.citizen)
        with patch("assistant.views.chat_with_user", return_value=AgentReply(unsafe_reply, ())):
            response = self.post_message("Tell me about a complaint")

        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"reply": unsafe_reply})

    def test_strip_reasoning_removes_thinking_tags_and_content(self):
        self.assertEqual(strip_reasoning("<think>internal thought</think>Hello!"), "Hello!")
        self.assertEqual(strip_reasoning("internal thought\n</think>\n\nHello there"), "Hello there")
        self.assertEqual(strip_reasoning("<think>cut off mid thought"), "")
        self.assertEqual(strip_reasoning("Clean output"), "Clean output")

    def test_agent_strips_thinking_tags_from_model_output(self):
        client = MagicMock()
        client.chat.return_value = SimpleNamespace(
            message=SimpleNamespace(
                content="<think>User said hi, need to greet</think>Hi! How can I help?",
                tool_calls=[],
            )
        )
        result = run_agent(self.citizen, "hi", [], client=client)
        self.assertEqual(result.content, "Hi! How can I help?")

    def test_recent_history_excludes_api_error_replies(self):
        ChatMessage.objects.create(
            user=self.citizen,
            role=ChatMessage.Role.USER,
            content="hi",
        )
        ChatMessage.objects.create(
            user=self.citizen,
            role=ChatMessage.Role.ASSISTANT,
            content=API_ERROR_REPLY,
        )
        ChatMessage.objects.create(
            user=self.citizen,
            role=ChatMessage.Role.USER,
            content="how are you?",
        )
        ChatMessage.objects.create(
            user=self.citizen,
            role=ChatMessage.Role.ASSISTANT,
            content="<think>thinking</think>I am doing well!",
        )

        history = recent_history_for(self.citizen)
        self.assertEqual(len(history), 3)
        self.assertEqual(history[0]["content"], "hi")
        self.assertEqual(history[1]["content"], "how are you?")
        self.assertEqual(history[2]["content"], "I am doing well!")

    def test_greeting_fast_path_returns_immediate_friendly_response(self):
        result = run_agent(self.citizen, "hi!", [])
        self.assertIn("Hello! I'm RouteLync's assistant", result.content)
        self.assertEqual(result.tools_used, ())
        audit = AuditLog.objects.get(action="ASSISTANT_CHAT", user=self.citizen)
        self.assertEqual(audit.details["tools_used"], [])
