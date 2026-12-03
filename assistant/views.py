import json

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from accounts.models import Role
from .services import chat_with_user

def _error(message, status):
    return JsonResponse({"error": message}, status=status)


def _rate_limited(user_id):
    key = f"assistant:chat-rate:{user_id}"
    if cache.add(key, 1, timeout=60):
        return False
    return cache.incr(key) > settings.ASSISTANT_RATE_LIMIT_PER_MINUTE


@require_POST
def chat(request):
    if not request.user.is_authenticated:
        return _error("Please sign in to use the assistant.", 401)
    if not request.user.is_active or request.user.role != Role.CITIZEN:
        return _error("The assistant is available to citizens only.", 403)

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _error("Send a valid JSON message.", 400)
    if not isinstance(payload, dict) or not isinstance(payload.get("message"), str):
        return _error("A message is required.", 400)

    message = payload["message"].strip()
    if not message:
        return _error("A message is required.", 400)
    if len(message) > settings.ASSISTANT_MAX_MESSAGE_LENGTH:
        return _error(
            f"Messages must be {settings.ASSISTANT_MAX_MESSAGE_LENGTH} characters or fewer.",
            400,
        )
    if _rate_limited(request.user.pk):
        return _error("You have sent too many messages. Please wait a minute and try again.", 429)

    result = chat_with_user(request.user, message)
    data = {"reply": result.content}
    if getattr(result, "action", None):
        data["action"] = result.action
    return JsonResponse(data)
