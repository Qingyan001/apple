# visualization/apps.py

from django.apps import AppConfig

class VisualizationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'visualization'
    verbose_name = '数据可视化'

    def ready(self):
        # 延迟导入，避免 AppRegistryNotReady
        from django.db.models.signals import post_migrate
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType

        def create_visualization_permissions(sender, **kwargs):
            # 获取或创建 content type
            ct, created = ContentType.objects.get_or_create(
                app_label='visualization',
                model='visualization',
                defaults={'name': '数据可视化'}
            )

            # 创建权限
            permissions = [
                ('view_visualization', 'Can view visualization'),
                ('add_visualization', 'Can add visualization'),
                ('change_visualization', 'Can change visualization'),
                ('delete_visualization', 'Can delete visualization'),
            ]

            for codename, name in permissions:
                Permission.objects.get_or_create(
                    codename=codename,
                    content_type=ct,
                    defaults={'name': name}
                )

        post_migrate.connect(create_visualization_permissions, sender=self)