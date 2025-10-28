# 在 management/commands/fix_user_cache.py 创建新文件

from django.core.management.base import BaseCommand
from django.core.cache import cache
from imageai.utils import CacheFirstManager
from imageai.models import DetectionRecord
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = '修复特定用户的缓存'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-id',
            type=int,
            required=True,
            help='要修复缓存的用户ID',
        )

    def handle(self, *args, **options):
        user_id = options['user_id']

        self.stdout.write(f'开始修复用户 {user_id} 的缓存...')

        # 检查数据库中的用户记录
        db_records = DetectionRecord.objects.filter(user_id=user_id)
        db_count = db_records.count()
        self.stdout.write(f'数据库中用户 {user_id} 有 {db_count} 条记录')

        # 检查缓存中的用户记录
        cache_key = f"detection_records:user:{user_id}"
        cached_records = cache.get(cache_key) or []
        cached_count = len(cached_records)
        self.stdout.write(f'缓存中用户 {user_id} 有 {cached_count} 条记录')

        if db_count != cached_count:
            self.stdout.write('缓存不一致，正在修复...')

            # 重新加载用户缓存
            user_records = [CacheFirstManager.serialize_record(record) for record in db_records]
            cache.set(cache_key, user_records, 60 * 60 * 24)  # 24小时

            # 验证修复结果
            fixed_records = cache.get(cache_key) or []
            fixed_count = len(fixed_records)

            self.stdout.write(
                self.style.SUCCESS(f'用户缓存已修复: {fixed_count} 条记录')
            )

            if db_count == fixed_count:
                self.stdout.write(
                    self.style.SUCCESS('✅ 用户缓存一致性验证通过')
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'❌ 用户缓存仍然不一致: 数据库 {db_count} vs 缓存 {fixed_count}')
                )
        else:
            self.stdout.write(
                self.style.SUCCESS('✅ 用户缓存一致性验证通过')
            )