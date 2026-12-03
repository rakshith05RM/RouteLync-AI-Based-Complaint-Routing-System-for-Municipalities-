
"""Shared RouteLync email sender using the Resend API."""

import os
import httpx

from django.conf import settings


def send_routelync_email(subject, body, recipients, *, from_email=None, html_message=None):
    api_key = os.getenv("RESEND_API_KEY")

    if not api_key:
        raise OSError("RESEND_API_KEY is not configured.")

    sender = (
        from_email
        or os.getenv("RESEND_FROM_EMAIL")
        or "onboarding@resend.dev"
    )

    payload = {
        "from": sender,
        "to": recipients,
        "subject": subject,
        "text": body,
    }

    if html_message is not None:
        payload["html"] = html_message

    reply_to = getattr(settings, "DEFAULT_REPLY_TO_EMAIL", None)
    if reply_to:
        payload["reply_to"] = reply_to

    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=20.0,
        )
        response.raise_for_status()

    except httpx.HTTPError as exc:
        error_detail = str(exc)

        if isinstance(exc, httpx.HTTPStatusError):
            error_detail = exc.response.text

        raise OSError(f"Resend email delivery failed: {error_detail}") from exc

    return True
