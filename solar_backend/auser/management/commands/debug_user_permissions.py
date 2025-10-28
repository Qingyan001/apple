# 在 auser/management/commands/debug_user_permissions.py
from django.core.management.base import BaseCommand
from auser.models import User
from auser.menu import get_user_menu


class Command(BaseCommand):
    help = '调试用户菜单权限'

    def handle(self, *args, **options):
        users = User.objects.filter(username__in=['op01', 'plant01'])

        for user in users:
            self.stdout.write(f"\n=== 用户: {user.username} ===")
            self.stdout.write(f"角色: {user.role}")
            self.stdout.write(f"权限组: {[g.name for g in user.groups.all()]}")

            menu = get_user_menu(user)
            self.stdout.write(f"菜单数量: {len(menu)}")
            for key, item in menu.items():
                self.stdout.write(f"  - {item['name']} (key: {key})")