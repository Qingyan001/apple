
from django.core.management.base import BaseCommand
from imageai.utils import preload_all_records_to_cache, validate_cache_consistency


class Command(BaseCommand):
    help = '刷新检测记录缓存'

    def handle(self, *args, **options):
        self.stdout.write('开始刷新检测记录缓存...')

        if preload_all_records_to_cache():
            self.stdout.write(
                self.style.SUCCESS('成功刷新检测记录缓存')
            )
        else:
            self.stdout.write(
                self.style.ERROR('刷新检测记录缓存失败')
            )

        # 验证一致性
        if validate_cache_consistency():
            self.stdout.write(
                self.style.SUCCESS('缓存一致性验证通过')
            )
        else:
            self.stdout.write(
                self.style.WARNING('缓存不一致，可能需要重新加载')
            )