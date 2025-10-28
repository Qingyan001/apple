from django.apps import AppConfig

class AuserConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'auser'          # ✅ 保持默认
    verbose_name = '用户管理'