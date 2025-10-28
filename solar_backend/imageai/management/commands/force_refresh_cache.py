# 在 management/commands/force_refresh_cache.py 创建新文件

from django.core.management.base import BaseCommand
from django.core.cache import cache
from imageai.utils import CacheFirstManager
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = '强制刷新检测记录缓存'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear-first',
            action='store_true',
            help='先清除所有缓存再重新加载',
        )

    def handle(self, *args, **options):
        self.stdout.write('开始强制刷新检测记录缓存...')

        # 先清除缓存（如果指定）
        if options['clear_first']:
            self.stdout.write('清除现有缓存...')
            cache.clear()
            self.stdout.write('缓存已清除')

        # 强制重新加载
        success = CacheFirstManager.preload_all_records()

        if success:
            # 验证加载结果
            from imageai.models import DetectionRecord
            db_count = DetectionRecord.objects.count()
            cached_count = len(CacheFirstManager.get_all_cached_records() or [])

            self.stdout.write(
                self.style.SUCCESS(f'成功刷新检测记录缓存: 数据库 {db_count} 条, 缓存 {cached_count} 条')
            )

            if db_count == cached_count:
                self.stdout.write(
                    self.style.SUCCESS('✅ 缓存一致性验证通过')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'❌ 缓存不一致: 数据库 {db_count} 条 vs 缓存 {cached_count} 条')
                )
        else:
            self.stdout.write(
                self.style.ERROR('刷新检测记录缓存失败')
            )