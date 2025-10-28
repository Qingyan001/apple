# 在 auser/management/commands/debug_permissions.py
from django.core.management.base import BaseCommand
from auser.models import User
from auser.permissions import IsPlantOp


class Command(BaseCommand):
    help = '调试用户图片检测权限'

    def handle(self, *args, **options):
        users = User.objects.filter(username__in=['admin', 'plant01', 'op01', 'org01'])

        for user in users:
            self.stdout.write(f"\n=== 用户: {user.username} ===")
            self.stdout.write(f"角色: {user.role}")
            self.stdout.write(f"权限组: {[g.name for g in user.groups.all()]}")
            self.stdout.write(f"is_staff: {user.is_staff}")
            self.stdout.write(f"is_superuser: {user.is_superuser}")

            # 模拟请求检查权限
            class MockRequest:
                def __init__(self, user):
                    self.user = user

            class MockView:
                pass

            request = MockRequest(user)
            view = MockView()

            has_perm = IsPlantOp().has_permission(request, view)
            self.stdout.write(f"图片检测权限: {has_perm}")