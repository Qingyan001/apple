from django.apps import AppConfig


class ImageaiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'imageai'
    verbose_name = '图像缺陷检测'

    def ready(self):
        """应用启动时执行"""
        try:
            import django
            if not django.setup:
                # 模型检查
                from .utils import ModelManager
                model_info = ModelManager.get_model_info()
                if not model_info['exists']:
                    print(f"警告: YOLO模型文件不存在: {model_info['path']}")
                else:
                    print(f"YOLO模型加载成功: {model_info['path']} ({model_info['size_mb']} MB)")

        except Exception as e:
            print(f"启动初始化失败: {e}")