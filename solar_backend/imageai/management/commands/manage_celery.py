from django.core.management.base import BaseCommand
from imageai.celery_manager import get_celery_manager


class Command(BaseCommand):
    help = '管理Celery worker服务'

    def add_arguments(self, parser):
        parser.add_argument('action', choices=['start', 'stop', 'status'], help='操作类型')

    def handle(self, *args, **options):
        manager = get_celery_manager()
        action = options['action']

        if action == 'start':
            if manager.start_celery():
                self.stdout.write(self.style.SUCCESS('✅ Celery worker 启动成功'))
            else:
                self.stdout.write(self.style.ERROR('❌ Celery worker 启动失败'))

        elif action == 'stop':
            manager.stop_celery()
            self.stdout.write(self.style.SUCCESS('✅ Celery worker 已停止'))

        elif action == 'status':
            if manager.is_celery_running():
                self.stdout.write(self.style.SUCCESS('✅ Celery worker 正在运行'))
            else:
                self.stdout.write(self.style.WARNING('⚠️ Celery worker 未运行'))

            if manager.has_pending_tasks():
                self.stdout.write('📋 有待处理的批量检测任务')
            else:
                self.stdout.write('💤 没有待处理任务')