"""
Django settings for Popykin Architectural Atelier & Art Studio project.
"""

from pathlib import Path
import os
import sys
from django.core.exceptions import ImproperlyConfigured

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent

IS_POSTGRES = bool(os.environ.get('POSTGRES_DB'))
IS_TESTING = 'test' in sys.argv

DEBUG = os.environ.get('DEBUG', 'False' if IS_POSTGRES else 'True').lower() in ('true', '1', 'yes')

SECRET_KEY = os.environ.get('SECRET_KEY', '').strip()
if not SECRET_KEY or SECRET_KEY.startswith('django-insecure-'):
    if IS_POSTGRES or (not DEBUG and not IS_TESTING):
        raise ImproperlyConfigured('A strong non-default SECRET_KEY environment variable is required in production.')
    SECRET_KEY = 'django-dev-local-sqlite-only-ephemeral-key'

allowed_hosts_env = os.environ.get('ALLOWED_HOSTS')
if allowed_hosts_env:
    ALLOWED_HOSTS = [h.strip() for h in allowed_hosts_env.split(',') if h.strip()]
elif IS_POSTGRES or not DEBUG:
    ALLOWED_HOSTS = ['equipage-studio.ru', 'www.equipage-studio.ru', '127.0.0.1', 'localhost']
else:
    ALLOWED_HOSTS = ['127.0.0.1', 'localhost', 'testserver']

csrf_origins_env = os.environ.get('CSRF_TRUSTED_ORIGINS')
if csrf_origins_env:
    CSRF_TRUSTED_ORIGINS = [o.strip() for o in csrf_origins_env.split(',') if o.strip()]

# Reverse proxy SSL header for Nginx
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_SAMESITE = 'Lax'
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    X_FRAME_OPTIONS = 'SAMEORIGIN'
    SECURE_SSL_REDIRECT = False  # Handled at Nginx level to prevent redirect loops

INSTALLED_APPS = [
    'jazzmin',  # Must be before django.contrib.admin
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Custom apps
    'main',
    'leads',
    'projects',
    'gallery',
    'articles',
    'materials',
    'portal',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'main.middleware.AdminLoginRateLimitMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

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
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'main.context_processors.site_settings',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

if os.environ.get('POSTGRES_DB'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('POSTGRES_DB'),
            'USER': os.environ.get('POSTGRES_USER', 'postgres'),
            'PASSWORD': os.environ.get('POSTGRES_PASSWORD', ''),
            'HOST': os.environ.get('POSTGRES_HOST', 'db'),
            'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
]

LANGUAGE_CODE = 'ru-ru'

TIME_ZONE = 'Europe/Moscow'

USE_I18N = True

USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Telegram, MAX & Email Notifications for Natalia & Sasha
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')
TELEGRAM_API_BASE = (os.environ.get('TELEGRAM_API_BASE', 'https://api.telegram.org') or 'https://api.telegram.org').rstrip('/')
TELEGRAM_PROXY_URL = (os.environ.get('TELEGRAM_PROXY_URL', '') or '').strip()
TELEGRAM_PUSH_ENABLED = os.environ.get('TELEGRAM_PUSH_ENABLED', 'false').lower() in ('1', 'true', 'yes', 'on')
MAX_BOT_TOKEN = os.environ.get('MAX_BOT_TOKEN', '')
MAX_CHAT_ID = os.environ.get('MAX_CHAT_ID', '')
MAX_API_BASE = (os.environ.get('MAX_API_BASE', 'https://platform-api2.max.ru') or 'https://platform-api2.max.ru').rstrip('/')

EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '465') or '465')
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', '').lower() == 'true'
EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'true' if EMAIL_PORT == 465 else '').lower() == 'true'
EMAIL_TIMEOUT = 8
DEFAULT_FROM_EMAIL = (os.environ.get('DEFAULT_FROM_EMAIL') or '').strip() or EMAIL_HOST_USER or 'noreply@equipage-studio.ru'
LEAD_NOTIFY_EMAIL = os.environ.get('LEAD_NOTIFY_EMAIL', 'welcome@equipage-studio.ru')
EMAIL_BACKEND = (
    'django.core.mail.backends.smtp.EmailBackend'
    if EMAIL_HOST
    else 'django.core.mail.backends.console.EmailBackend'
)

# Authentication URLs
LOGIN_URL = '/portal/login/?tab=master'
LOGIN_REDIRECT_URL = '/admin/'
LOGOUT_REDIRECT_URL = '/'

# JAZZMIN Settings for Luxury Architectural & Art Atelier
JAZZMIN_SETTINGS = {
    "site_title": "ЭКИПАЖ",
    "site_header": "ЭКИПАЖ",
    "site_brand": "ЭКИПАЖ",
    "site_icon": "images/favicon-32x32.png",
    "site_logo": "images/android-chrome-192x192.png",
    "login_logo": "images/android-chrome-192x192.png",
    "login_logo_dark": "images/android-chrome-192x192.png",
    "site_logo_classes": "brand-image img-circle elevation-3",
    "welcome_sign": "Панель управления сайтом ЭКИПАЖ",
    "copyright": "ЭКИПАЖ © 2026",
    "search_model": ["projects.Project", "materials.DecorativeMaterial", "gallery.Artwork", "leads.Lead"],
    "topmenu_links": [
        {"name": "Перейти на сайт", "url": "/", "new_window": True},
        {"name": "Проекты", "model": "projects.Project"},
        {"name": "Покрытия и роспись", "model": "materials.DecorativeMaterial"},
        {"name": "Галерея", "model": "gallery.Artwork"},
        {"name": "Видео мастерской", "model": "main.WorkshopVideo"},
        {"name": "Заявки", "model": "leads.Lead"},
    ],
    "order_with_respect_to": [
        "projects",
        "projects.Project",
        "projects.ProjectCategory",
        "materials",
        "materials.DecorativeMaterial",
        "materials.MaterialCategory",
        "gallery",
        "gallery.Artwork",
        "gallery.ArtworkCategory",
        "main",
        "main.WorkshopVideo",
        "main.HomePageConfig",
        "main.Partner",
        "leads",
        "articles",
        "portal",
        "auth",
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "leads.Lead": "fas fa-funnel-dollar",
        "projects.Project": "fas fa-building",
        "projects.ProjectCategory": "fas fa-layer-group",
        "gallery.Artwork": "fas fa-palette",
        "gallery.ArtworkCategory": "fas fa-shapes",
        "articles.Article": "fas fa-newspaper",
        "articles.Exhibition": "fas fa-landmark",
        "materials.DecorativeMaterial": "fas fa-paint-roller",
        "materials.MaterialCategory": "fas fa-layer-group",
        "main.WorkshopVideo": "fas fa-video",
        "main.HomePageConfig": "fas fa-sliders-h",
        "main.Partner": "fas fa-handshake",
    },
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "custom_css": "css/admin-dark-v3.css",
    "custom_js": "js/admin-dark-v2.js",
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "navbar-dark",
    "accent": "accent-warning",
    "navbar": "navbar-dark",
    "no_navbar_border": True,
    "navbar_fixed": True,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-dark-warning",
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": True,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "darkly",
    "default_theme_mode": "dark",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success"
    }
}
