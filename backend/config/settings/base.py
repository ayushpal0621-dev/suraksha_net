"""Shared settings for every deployment environment."""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parents[2]
env = environ.Env(
    DEBUG=(bool, False),
    DEMO_MODE=(bool, False),
    SMS_ENABLED=(bool, False),
    CORS_ALLOWED_ORIGINS=(list, []),
)
environ.Env.read_env(BASE_DIR / ".env", overwrite=False)

SECRET_KEY = env("SECRET_KEY", default="development-only-change-this-key")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.campus",
    "apps.audit",
    "apps.incidents",
    "apps.alerts",
    "apps.notifications",
    "apps.analytics",
]

MIDDLEWARE = [
    "apps.core.middleware.RequestIdMiddleware",
    "apps.core.middleware.RequestSizeLimitMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", default="suraksha_net_dev"),
        "USER": env("DB_USER", default="suraksha_net"),
        "PASSWORD": env("DB_PASSWORD", default="suraksha_net_local_only"),
        "HOST": env("DB_HOST", default="127.0.0.1"),
        "PORT": env("DB_PORT", default="55432"),
        "CONN_MAX_AGE": 60,
        "OPTIONS": {"connect_timeout": 3},
    }
}
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = BASE_DIR / "var" / "evidence"
MEDIA_URL = "/private-media/"

CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:3000", "http://127.0.0.1:3000"],
)
CORS_ALLOW_CREDENTIALS = False
CORS_EXPOSE_HEADERS = ["X-Total-Count", "X-Request-ID", "Idempotent-Replay"]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.accounts.authentication.ProviderJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/minute",
        "user": "120/minute",
        "login": "10/minute",
        "report_create": "6/minute",
        "report_hour": "30/hour",
        "sync": "10/minute",
    },
    "EXCEPTION_HANDLER": "apps.core.errors.exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=10),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "SURAKSHA NET API",
    "DESCRIPTION": (
        "SURAKSHA NET is a prototype that does not replace official emergency services. "
        "All seeded demonstration records are simulated — no real emergency is triggered."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "AlertCategory": "apps.alerts.models.Alert.Category",
        "IncidentCategory": "apps.campus.models.CategoryPolicy.Category",
        "IncidentStatus": "apps.incidents.models.Incident.Status",
        "StatusUpdateStatus": ["in_progress", "resolved"],
    },
}

DEMO_MODE = env.bool("DEMO_MODE", default=False)
DEMO_PASSWORD = env("DEMO_PASSWORD", default="Demo@" + "1234")
AUTH_PROVIDER = env("AUTH_PROVIDER", default="local")
SMS_ENABLED = env.bool("SMS_ENABLED", default=False)
STORAGE_BACKEND = env("STORAGE_BACKEND", default="local")
S3_EVIDENCE_BUCKET = env("S3_EVIDENCE_BUCKET", default="")
S3_EVIDENCE_KMS_KEY_ID = env("S3_EVIDENCE_KMS_KEY_ID", default="")
QUEUE_BACKEND = env("QUEUE_BACKEND", default="db")
SQS_QUEUE_URL = env("SQS_QUEUE_URL", default="")
SQS_VISIBILITY_TIMEOUT = env.int("SQS_VISIBILITY_TIMEOUT", default=60)
SQS_LONG_POLL_SECONDS = env.int("SQS_LONG_POLL_SECONDS", default=20)
SMS_PROVIDER = env("SMS_PROVIDER", default="simulated")
SNS_TOPIC_ARN = env("SNS_TOPIC_ARN", default="")
INTERNAL_HMAC_SECRET = env("INTERNAL_HMAC_SECRET", default="")
EUM_ORIGINATION_IDENTITY = env("EUM_ORIGINATION_IDENTITY", default="")
SMS_SENDER_ID = env("SMS_SENDER_ID", default="SURAKSHA")
SMS_DLT_ENTITY_ID = env("SMS_DLT_ENTITY_ID", default="")
SMS_DLT_TEMPLATE_ID = env("SMS_DLT_TEMPLATE_ID", default="")
SMS_RECEIPT_TIMEOUT_SECONDS = env.int("SMS_RECEIPT_TIMEOUT_SECONDS", default=300)
NOTIFICATION_MAX_ATTEMPTS = env.int("NOTIFICATION_MAX_ATTEMPTS", default=5)
FACULTY_CAN_RESOLVE = env.bool("FACULTY_CAN_RESOLVE", default=True)
NOTIFICATIONS_INLINE = env.bool("NOTIFICATIONS_INLINE", default=DEBUG)
AWS_REGION = env("AWS_REGION", default="ap-south-1")
REDIS_URL = env("REDIS_URL", default="redis://127.0.0.1:56379/0")
METRICS_BACKEND = env("METRICS_BACKEND", default="log")
SECRETS_BACKEND = env("SECRETS_BACKEND", default="env")
SECRET_IDS = env.json("SECRET_IDS", default={})
AWS_ENDPOINT_URL = env("AWS_ENDPOINT_URL", default="")
COGNITO_REGION = env("COGNITO_REGION", default=AWS_REGION)
COGNITO_USER_POOL_ID = env("COGNITO_USER_POOL_ID", default="")
COGNITO_CLIENT_ID = env("COGNITO_CLIENT_ID", default="")
COGNITO_AUTO_PROVISION = env.bool("COGNITO_AUTO_PROVISION", default=False)
