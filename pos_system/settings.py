"""
Django settings for pos_system project.
Multi-tenant POS, Inventory, and Accounting Platform.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
import sentry_sdk

# Load environment variables
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-dev-key-change-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

# Sentry Error Tracking
sentry_dsn = os.getenv('SENTRY_DSN')
if sentry_dsn:
    from django.core.exceptions import DisallowedHost
    sentry_environment = os.getenv('SENTRY_ENVIRONMENT', 'development' if DEBUG else 'production')
    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=sentry_environment,
        traces_sample_rate=0.1 if DEBUG else 1.0,
        profiles_sample_rate=0.1 if DEBUG else 1.0,
        ignore_errors=[DisallowedHost]
    )


# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sites',
    'django.contrib.sitemaps',
    
    # Local apps
    'apps.core',
    'apps.inventory',
    'apps.sales',
    'apps.transfers',
    'apps.customers',
    'apps.accounting',
    'apps.notifications',
    'apps.reports',
    'apps.audit',
    'apps.payments',
    'apps.subscriptions',
    'apps.sync',
    
    # Third party
    'rest_framework',
    'pwa',
    'corsheaders',
    
    # Backup
    'dbbackup',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Serve static files efficiently
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware', # CORS before CommonMiddleware
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'apps.core.middleware.TenantSetupMiddleware',
    'apps.audit.middleware.ActivityLoggingMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'pos_system.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.core.context_processors.tenant_context',
                'apps.core.context_processors.platform_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'pos_system.wsgi.application'


# Database
# SQLite for development, PostgreSQL for production
if os.getenv('DATABASE_URL'):
    # Production: PostgreSQL
    import dj_database_url
    DATABASES = {
        'default': dj_database_url.config(default=os.getenv('DATABASE_URL'))
    }
else:
    # Development: SQLite — one database per git branch
    import subprocess as _sp
    try:
        _branch = _sp.check_output(
            ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
            cwd=BASE_DIR,
            stderr=_sp.DEVNULL,
            text=True
        ).strip() or 'main'
    except Exception:
        _branch = 'main'

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / f'db_{_branch}.sqlite3',
            # Always use an in-memory database for the test suite so the
            # runner never contends with the live dev server on the same file.
            'TEST': {
                'NAME': ':memory:',
            },
        }
    }


# Custom User Model
AUTH_USER_MODEL = 'core.User'


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Sites framework (required for sitemaps)
SITE_ID = 1


# Login URLs
LOGIN_URL = 'core:login'
LOGIN_REDIRECT_URL = 'core:dashboard'
LOGOUT_REDIRECT_URL = 'core:login'


# Session settings
SESSION_COOKIE_AGE = 86400 * 7  # 7 days
SESSION_SAVE_EVERY_REQUEST = True


# Cache Configuration
if os.getenv('REDIS_URL'):
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': os.getenv('REDIS_URL'),
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'pos-cache',
        }
    }


# Logging Configuration
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'django.log',
            'maxBytes': 1024 * 1024 * 5,  # 5 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console', 'file'] if not DEBUG else ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'level': 'INFO',
            'propagate': True,
        },
        'django.db.backends': {
            'level': 'WARNING',
        },
    },
}


# Security Settings (Production)
if not DEBUG:
    # HTTPS/SSL settings
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    
    # HSTS settings
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    
    # Other security headers
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'


# CSRF Trusted Origins (required for cross-origin requests)
CSRF_TRUSTED_ORIGINS = os.getenv(
    'CSRF_TRUSTED_ORIGINS', 
    'http://localhost:8000,http://127.0.0.1:8000'
).split(',')


# WhiteNoise Static Files (Production)
if not DEBUG:
    STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'


# Email Backend Configuration
if DEBUG:
    # Development: Print emails to console
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    # Production: Use SMTP
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
    EMAIL_PORT = int(os.getenv('EMAIL_PORT', 587))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')

DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@hendaxis.com')
SUPPORT_EMAIL = os.getenv('SUPPORT_EMAIL', 'support@hendaxis.com')


# Telegram Notifications Configuration
# Free instant notifications via Telegram Bot
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')

# WhatsApp Contact Number (for Contact Us button)
# Format: country code + number without + or spaces (e.g., 233XXXXXXXXX)
WHATSAPP_NUMBER = os.getenv('WHATSAPP_NUMBER', '')

# mNotify SMS Configuration
# Used for subscription notifications when email is not configured
MNOTIFY_API_KEY = os.getenv('MNOTIFY_API_KEY', '')
MNOTIFY_SENDER_ID = os.getenv('MNOTIFY_SENDER_ID', 'POSSystem')

# Subscription Notification Settings
# Set EMAIL_NOTIFICATIONS_ENABLED=True when email is properly configured
EMAIL_NOTIFICATIONS_ENABLED = os.getenv('EMAIL_NOTIFICATIONS_ENABLED', 'False').lower() == 'true'
SMS_NOTIFICATIONS_ENABLED = os.getenv('SMS_NOTIFICATIONS_ENABLED', 'True').lower() == 'true'

# Default subscription pricing (in GHS)
DEFAULT_ONBOARDING_FEE = float(os.getenv('DEFAULT_ONBOARDING_FEE', '4500.00'))
DEFAULT_STARTER_PRICE = float(os.getenv('DEFAULT_STARTER_PRICE', '250.00'))
DEFAULT_STANDARD_PRICE = float(os.getenv('DEFAULT_STANDARD_PRICE', '350.00'))
DEFAULT_ADDITIONAL_SHOP_PRICE = float(os.getenv('DEFAULT_ADDITIONAL_SHOP_PRICE', '100.00'))

# Platform Branding
PLATFORM_COMPANY_NAME = os.getenv('PLATFORM_COMPANY_NAME', 'HendAxis PoS')
PLATFORM_EMAIL = os.getenv('PLATFORM_EMAIL', 'sales@hendaxis.com')
PLATFORM_PHONE = os.getenv('PLATFORM_PHONE', '+233538127939')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'https://pos.hendaxis.com')
GOOGLE_SITE_VERIFICATION = os.getenv('GOOGLE_SITE_VERIFICATION', '')

# Third-party Services
TINYMCE_API_KEY = os.getenv('TINYMCE_API_KEY', 'no-api-key')

# CORS Settings
CORS_ALLOW_ALL_ORIGINS = DEBUG  # Allow all in dev/electron
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:8000').split(',')

# PWA Settings
PWA_APP_NAME = 'Hendaxis POS'
PWA_APP_DESCRIPTION = 'Offline-First Point of Sale System'
PWA_THEME_COLOR = '#4f46e5'
PWA_BACKGROUND_COLOR = '#1e1e2e'
PWA_DISPLAY = 'standalone'
PWA_SCOPE = '/'
PWA_START_URL = '/sales/pos/'
PWA_ICONS = [
    {
        'src': '/static/images/icons/icon-192x192.png',
        'sizes': '192x192',
        'type': 'image/png',
        'purpose': 'any maskable'
    },
    {
        'src': '/static/images/icons/icon-512x512.png',
        'sizes': '512x512',
        'type': 'image/png',
        'purpose': 'any maskable'
    }
]
PWA_SERVICE_WORKER_PATH = BASE_DIR / 'static/js/serviceworker.js'

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}



# Database Backup Configuration
# Using S3-compatible storage (Backblaze B2 Object Storage)
DBBACKUP_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
DBBACKUP_STORAGE_OPTIONS = {
    'access_key': os.getenv('BACKUP_S3_ACCESS_KEY'),
    'secret_key': os.getenv('BACKUP_S3_SECRET_KEY'),
    'bucket_name': os.getenv('BACKUP_S3_BUCKET_NAME'),
    'endpoint_url': os.getenv('BACKUP_S3_ENDPOINT_URL'),  # e.g., https://s3.us-west-004.backblazeb2.com
    'region_name': os.getenv('BACKUP_S3_REGION', 'us-west-004'), # Backblaze region
}

# Optional: Cleanup old backups (keep last 30 days)
# Note: It's better to use S3 Lifecycle Policies, but we can also do it via command
DBBACKUP_CLEANUP_KEEP = 30
DBBACKUP_FILENAME_TEMPLATE = '{datetime}-pos-db-backup.{extension}'
DBBACKUP_MEDIA_FILENAME_TEMPLATE = '{datetime}-pos-media-backup.{extension}'

# File and form upload size limits (25MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 26214400  # 25 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 26214400  # 25 MB

