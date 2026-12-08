import os
from pathlib import Path
from dotenv import load_dotenv
from . import constantes_iso as ISO

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# --- A.8.9 Fail-Fast: variables críticas obligatorias ---
def requerida(nombre):
    valor = os.environ.get(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {nombre}")
    return valor


SECRET_KEY = requerida("DJANGO_SECRET_KEY")                        # A.8.24
DEBUG = os.environ.get("DJANGO_DEBUG", "False") == "True"          # A.8.12
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "cuentas",
    "carnets",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",                   # A.8.28
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug",
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

WSGI_APPLICATION = "config.wsgi.application"

# --- Base de datos: MariaDB / TiDB Cloud (A.8.9: credenciales solo por entorno, con timeout) ---
_DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
_DB_OPTIONS = {
    "charset": "utf8mb4",
    "connect_timeout": ISO.TIMEOUT_CONEXION_SEGUNDOS,      # A.8.9
    "init_command": "SET time_zone = '+00:00'",
}
if _DB_HOST not in ("127.0.0.1", "localhost"):
    _DB_OPTIONS["ssl"] = {"ca": None}

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": requerida("DB_NAME"),
        "USER": requerida("DB_USER"),
        "PASSWORD": requerida("DB_PASSWORD"),
        "HOST": _DB_HOST,
        "PORT": os.environ.get("DB_PORT", "3306"),
        "CONN_MAX_AGE": 60,
        "OPTIONS": _DB_OPTIONS,
    }
}

# --- A.8.24 Hashers robustos y A.8.24 longitud mínima ---
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": ISO.MIN_LONGITUD_PASSWORD}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
]

# --- A.8.5 Sesión con expiración por inactividad ---
SESSION_COOKIE_AGE = ISO.LIMITE_INACTIVIDAD_SESION_SEGUNDOS
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# --- Límite de subida (A.8.28): foto máx. 2 MB ---
DATA_UPLOAD_MAX_MEMORY_SIZE = ISO.MAX_TAMANO_FOTO_MB * 1024 * 1024

# --- Correo (A.8.9 Fail-Fast: SMTP obligatorio salvo modo consola explícito) ---
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "False") == "True"  # True con puerto 465
EMAIL_USE_TLS = not EMAIL_USE_SSL                                     # False con puerto 465
EMAIL_TIMEOUT = ISO.TIMEOUT_CONEXION_SEGUNDOS

if os.environ.get("DJANGO_EMAIL_CONSOLA", "False") == "True":
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = ""
else:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST_USER = requerida("EMAIL_HOST_USER")
    EMAIL_HOST_PASSWORD = requerida("EMAIL_HOST_PASSWORD")

DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "istrebitelxz@gmail.com")

# --- Autenticación ---
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "carnets:lista"
LOGOUT_REDIRECT_URL = "login"

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- A.8.15: la carpeta de logs debe existir antes de configurar el handler ---
(BASE_DIR / "logs").mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "estandar": {"format": "%(asctime)s %(levelname)s %(message)s"},
    },
    "handlers": {
        "archivo_seguridad": {
            "class": "logging.FileHandler",
            "filename": BASE_DIR / "logs" / "seguridad.log",
            "formatter": "estandar",
            "encoding": "utf-8",
        },
    },
    "loggers": {
        "seguridad": {"handlers": ["archivo_seguridad"], "level": "INFO", "propagate": False},
    },
}

# --- A.8.9 / A.8.12 Cabeceras y cookies seguras ---
FORZAR_HTTPS = os.environ.get("DJANGO_FORZAR_HTTPS", "False") == "True"

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

SECURE_SSL_REDIRECT = FORZAR_HTTPS
SESSION_COOKIE_SECURE = FORZAR_HTTPS
CSRF_COOKIE_SECURE = FORZAR_HTTPS
SECURE_HSTS_SECONDS = 31536000 if FORZAR_HTTPS else 0

# Fail-Fast: con DEBUG apagado no se aceptan hosts comodín ni lista vacía
if not DEBUG and (not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS):
    raise RuntimeError("ALLOWED_HOSTS inseguro con DEBUG=False")