from django.core.management.base import BaseCommand
from auser.models import User


class Command(BaseCommand):
    help = '同步所有用户的角色基于其权限组'

    def handle(self, *args, **options):
        users = User.objects.all()
        updated_count = 0

        for user in users:
            original_role = user.role
            user._update_role_from_groups()

            if user.role != original_role:
                # 直接保存用户
                user.save()
                updated_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'用户 {user.username} 角色从 {original_role} 更新为 {user.role}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'同步完成！共更新了 {updated_count} 个用户的角色')
        )