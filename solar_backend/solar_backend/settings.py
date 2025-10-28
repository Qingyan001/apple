"""
Django settings for solar_backend project.
"""
import os
from pathlib import Path
from datetime import timedelta



BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-z*i9q+rpelzejk%e7!51*hc=-s1^06+o*cz(j8=-0u1yn4-b4="
DEBUG = True
ALLOWED_HOSTS = ["*"]

TIME_ZONE = 'Asia/Shanghai'
USE_TZ = True

MODELS_ROOT = BASE_DIR / 'models'

# 具体权重文件
YOLO_WEIGHT_PATH = MODELS_ROOT / 'best1.pt'

# 媒体文件配置
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# 确保有 Session 配置
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_NAME = 'sessionid'


# Application definition
INSTALLED_APPS = [
    'simpleui',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',               # DRF
    'corsheaders',                  # 跨域
    'rest_framework_simplejwt',     # JWT
    'auser',                        # 自定义用户
    'plant',
    'imageai',
    'visualization',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',    # 放最前
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = "solar_backend.urls"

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
                'auser.context_processors.simpleui_brand',
            ],
        },
    },
]

WSGI_APPLICATION = "solar_backend.wsgi.application"

# MySQL 8.4
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'solar_pv',
        'USER': 'root',
        'PASSWORD': 'root',
        'HOST': '127.0.0.1',
        'PORT': '3306',
        'OPTIONS': {'charset': 'utf8mb4'},
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

# 静态文件
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / 'staticfiles'

# SimpleUI 配置
SIMPLEUI_SITE_TITLE = '光伏智能检测平台'        # 浏览器标签标题
SIMPLEUI_SITE_HEADER = '光伏智能检测平台'       # 登录页和导航栏大标题
SIMPLEUI_LOGO = '/static/img/logo.png'         # 导航栏Logo
SIMPLEUI_FAVICON = '/static/img/favicon.ico'   # 浏览器标签图标

# 首页配置
SIMPLEUI_INDEX = '/'  # 首页URL
SIMPLEUI_HOME_INFO = False  # 隐藏首页的服务器信息
SIMPLEUI_HOME_QUICK = False  # 隐藏快速操作
SIMPLEUI_HOME_ACTION = False  # 隐藏最近动作

SIMPLEUI_LOGIN_PARTICLES = False  # 关闭登录页动画


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "auser.User"      # 自定义用户


# Celery 配置
CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/0'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Asia/Shanghai'
CELERY_ENABLE_UTC = False

# Celery 任务配置
CELERY_TASK_ROUTES = {
    'imageai.tasks.process_single_detection': {'queue': 'detection'},
    'imageai.tasks.process_batch_detection': {'queue': 'detection'},
}

# 任务过期时间
CELERY_TASK_RESULT_EXPIRES = 3600  # 1小时

# Worker 配置
CELERY_WORKER_CONCURRENCY = 2  # 根据你的CPU核心数调整
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

# DRF
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',  # 使用Redis数据库1
    }
}

# LOGGING = {
#     'version': 1,
#     'disable_existing_loggers': False,
#     'handlers': {
#         'console': {
#             'class': 'logging.StreamHandler',
#         },
#     },
#     'loggers': {
#         'django.db.backends': {
#             'handlers': ['console'],
#             'level': 'DEBUG',
#         },
#         'django': {
#             'handlers': ['console'],
#             'level': 'INFO',
#         },
#     },
# }

# SimpleJWT
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
}

# SimpleUI 允许超级用户登录后台
SIMPLEUI_CONFIG = {
    # 'system_keep': False,
    'user_perm': True,      # 显示权限按钮
}

# CORS 开发阶段全开
CORS_ALLOW_ALL_ORIGINS = True