
"""
RouteLync — Django settings.

All secrets and environment-specific values come from environment variables
(loaded from a local .env file in development). Nothing sensitive is hard-coded.
"""

import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {
        "1", "true", "yes", "on"
    }


def env_list(name: str, default: str = "") -> list[str]:
    return [
        item.strip()
        for item in os.environ.get(name, default).split(",")
        if item.strip()
    ]


# ---------------------------------------------------------------- SITE URL

SITE_URL = os.environ.get(
    "SITE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

_site_url = urlsplit(SITE_URL)

if _site_url.scheme not in {"http", "https"} or not _site_url.hostname:
    raise ImproperlyConfigured(
        "SITE_URL must be an absolute http:// or https:// URL."
    )

SITE_HOST = _site_url.hostname


# ---------------------------------------------------------------- Core security

DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")

if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "insecure-dev-only-key-do-not-use-in-production"
    else:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be set when DEBUG is False."
        )


ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    "127.0.0.1,localhost"
)

if SITE_HOST not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(SITE_HOST)


# Trust the actual website URL, including HTTPS on Render.
CSRF_TRUSTED_ORIGINS = [SITE_URL]


# ---------------------------------------------------------------- Applications

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "core",
    "accounts",
    "departments",
    "complaints",
    "ml_engine",
    "notifications",
    "audit",
    "adminpanel",
    "assistant",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "core.middleware.SecurityHeadersMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "routelync.urls"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_info",
                "notifications.context_processors.unread_notifications",
            ],
        },
    },
]


WSGI_APPLICATION = "routelync.wsgi.application"
ASGI_APPLICATION = "routelync.asgi.application"


# ---------------------------------------------------------------- Database

DB_ENGINE = os.environ.get("DB_ENGINE", "mysql").lower()

if DB_ENGINE == "sqlite":

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

else:

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ.get("DB_NAME", "routelync_db"),
            "USER": os.environ.get("DB_USER", ""),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "3306"),
            "CONN_MAX_AGE": 60,
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
                "ssl": {
                    "ca": str(BASE_DIR / "isrgrootx1.pem"),
                },
            },
        }
    }


# ---------------------------------------------------------------- Authentication

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend"
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]


LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:dashboard"
LOGOUT_REDIRECT_URL = "core:home"

PASSWORD_RESET_TIMEOUT = 60 * 60

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60


# ---------------------------------------------------------------- OTP settings

OTP_TTL_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 60
OTP_MAX_SENDS_PER_HOUR = 5
OTP_VERIFY_LIMIT_PER_HOUR = 20


# ---------------------------------------------------------------- Rate limits

REGISTER_LIMIT_PER_IP = 10
RESET_LIMIT_PER_IP = 10
RESET_LIMIT_PER_EMAIL = 3


# ---------------------------------------------------------------- Cache

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache"
    }
}


# ---------------------------------------------------------------- Sessions

SESSION_COOKIE_AGE = 60 * 60 * 8
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"


# ---------------------------------------------------------------- Internationalisation

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------- Static & media

STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static"
]

STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_STORAGE = (
    "whitenoise.storage.CompressedManifestStaticFilesStorage"
)

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"


# ---------------------------------------------------------------- Image rules

MAX_IMAGE_SIZE_MB = int(
    os.environ.get("MAX_IMAGE_SIZE_MB", "5")
)

ALLOWED_IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")

MAX_IMAGE_PIXELS_ALLOWED = 25_000_000

COMPLAINT_MIN_WORDS = 5
MAX_ATTEMPTS_PER_DAY = 10
ATTEMPT_RETENTION_DAYS = 14
REOPEN_WINDOW_DAYS = 7

SLA_WARNING_FRACTION = 0.25
ESCALATION_LEVEL2_AFTER_HOURS = 24

DUPLICATE_WINDOW_DAYS = 30
DUPLICATE_THRESHOLD_NEARBY = 0.65
DUPLICATE_THRESHOLD_WARD = 0.80
DUPLICATE_NEARBY_METRES = 150

MAX_COMPLAINTS_PER_DAY = 20

DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024


# ---------------------------------------------------------------- Email

EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend"
)

EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))

EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")

EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)

EMAIL_TIMEOUT = int(
    os.environ.get("EMAIL_TIMEOUT", "10")
)

DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL",
    "RouteLync <no-reply@routelync.local>"
)

DEFAULT_REPLY_TO_EMAIL = os.environ.get(
    "DEFAULT_REPLY_TO_EMAIL",
    "no-reply@routelync.local"
)


# ---------------------------------------------------------------- Citizen assistant

OLLAMA_HOST = os.environ.get(
    "OLLAMA_HOST",
    "http://127.0.0.1:11434"
)

ASSISTANT_MODEL = os.environ.get(
    "ASSISTANT_MODEL",
    "qwen2.5:1.5b"
)

ASSISTANT_API_TIMEOUT_SECONDS = int(
    os.environ.get("ASSISTANT_API_TIMEOUT_SECONDS", "180")
)

ASSISTANT_MAX_TOKENS = int(
    os.environ.get("ASSISTANT_MAX_TOKENS", "1200")
)

ASSISTANT_MAX_MESSAGE_LENGTH = 500
ASSISTANT_RATE_LIMIT_PER_MINUTE = 20


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------- Browser-side hardening

SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

CSRF_FAILURE_VIEW = "core.views.csrf_failure"

SILENCED_SYSTEM_CHECKS = ["security.W021"]


# ---------------------------------------------------------------- Production hardening

if not DEBUG:

    # Render terminates HTTPS at its proxy.
    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https"
    )

    SECURE_SSL_REDIRECT = env_bool(
        "DJANGO_SECURE_SSL_REDIRECT",
        True
    )

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"


# ---------------------------------------------------------------- Staff accounts

STAFF_EMAIL_DOMAIN = os.environ.get(
    "STAFF_EMAIL_DOMAIN",
    "company.com"
)


# ---------------------------------------------------------------- Location search

GEOCODER_PROVIDER = os.environ.get(
    "GEOCODER_PROVIDER",
    "photon"
).lower()

GEOCODER_BASE_URL = os.environ.get(
    "GEOCODER_BASE_URL",
    ""
).rstrip("/")

GEOCODER_API_KEY = os.environ.get(
    "GEOCODER_API_KEY",
    ""
)

GEOCODER_CONTACT_EMAIL = os.environ.get(
    "GEOCODER_CONTACT_EMAIL",
    ""
)

GEOCODER_USER_AGENT = os.environ.get(
    "GEOCODER_USER_AGENT",
    "RouteLync/1.0 (municipal complaint routing)"
)

GEOCODER_TIMEOUT = float(
    os.environ.get("GEOCODER_TIMEOUT", "5")
)

GEOCODER_CACHE_SECONDS = 60 * 60
GEOCODER_RATE_PER_MINUTE = 30

LOCATION_MAP_BOUNDS = os.environ.get(
    "LOCATION_MAP_BOUNDS",
    "12.65,77.18,13.50,77.95"
)

LOCATION_TILE_URL = os.environ.get(
    "LOCATION_TILE_URL",
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "World_Street_Map/MapServer/tile/{z}/{y}/{x}"
)

LOCATION_TILE_ATTRIBUTION = os.environ.get(
    "LOCATION_TILE_ATTRIBUTION",
    "Tiles &copy; Esri — Sources: Esri, HERE, Garmin, "
    "OpenStreetMap contributors, and the GIS User Community"
)

LOCATION_TILE_CSP_SOURCE = os.environ.get(
    "LOCATION_TILE_CSP_SOURCE",
    "https://server.arcgisonline.com"
)


# ---------------------------------------------------------------- Machine learning

ML_MODELS_DIR = BASE_DIR / "ml_models"
DATASETS_DIR = BASE_DIR / "datasets"

ML_RANDOM_STATE = 42
ML_TEST_SIZE = 0.20
ML_MIN_SAMPLES_PER_CLASS = 20

ML_TARGET_PRECISION = 0.95
ML_MIN_THRESHOLD = 0.50


# ---------------------------------------------------------------- Logging

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,

    "formatters": {
        "standard": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },

    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },

        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOG_DIR / "routelync.log",
            "maxBytes": 2 * 1024 * 1024,
            "backupCount": 3,
            "formatter": "standard",
        },
    },

    "loggers": {
        "routelync": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },

        "django.request": {
            "handlers": ["file"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}


# ---------------------------------------------------------------- Notifications

NOTIFY_EMAIL_ENABLED = env_bool(
    "NOTIFY_EMAIL_ENABLED",
    True
)

NOTIFY_WHATSAPP_ENABLED = env_bool(
    "NOTIFY_WHATSAPP_ENABLED",
    False
)

NOTIFY_EXTERNAL_ROLES = env_list(
    "NOTIFY_EXTERNAL_ROLES",
    "CITIZEN,OFFICER,FIELD_WORKER,ADMIN"
)

NOTIFY_ASYNC = env_bool(
    "NOTIFY_ASYNC",
    True
)

WHATSAPP_PROVIDER = os.environ.get(
    "WHATSAPP_PROVIDER",
    "twilio"
).strip().lower()

WHATSAPP_COUNTRY_CODE = os.environ.get(
    "WHATSAPP_COUNTRY_CODE",
    "91"
)

WHATSAPP_TIMEOUT = int(
    os.environ.get("WHATSAPP_TIMEOUT", "8")
)

TWILIO_ACCOUNT_SID = os.environ.get(
    "TWILIO_ACCOUNT_SID",
    ""
)

TWILIO_AUTH_TOKEN = os.environ.get(
    "TWILIO_AUTH_TOKEN",
    ""
)

TWILIO_WHATSAPP_FROM = os.environ.get(
    "TWILIO_WHATSAPP_FROM",
    ""
)

META_WHATSAPP_TOKEN = os.environ.get(
    "META_WHATSAPP_TOKEN",
    ""
)

META_WHATSAPP_PHONE_ID = os.environ.get(
    "META_WHATSAPP_PHONE_ID",
    ""
)

WHATSAPP_TEMPLATE_NAME = os.environ.get(
    "WHATSAPP_TEMPLATE_NAME",
    ""
)

WHATSAPP_TEMPLATE_LANG = os.environ.get(
    "WHATSAPP_TEMPLATE_LANG",
    "en"
)


# ---------------------------------------------------------------- Tests only

if "test" in sys.argv:

    PASSWORD_HASHERS = [
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]

    REGISTER_LIMIT_PER_IP = 10_000
    RESET_LIMIT_PER_IP = 10_000
    RESET_LIMIT_PER_EMAIL = 10_000

    OTP_RESEND_COOLDOWN_SECONDS = 0

    NOTIFY_EMAIL_ENABLED = False
    NOTIFY_WHATSAPP_ENABLED = False
    NOTIFY_ASYNC = False

    GEOCODER_RATE_PER_MINUTE = 10_000
