from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from auser.models import User


class Command(BaseCommand):
    help = '初始化三级权限用户和权限组'

    def handle(self, *args, **options):
        # 1. 先创建权限组
        self._create_permission_groups()

        # 2. 删除现有测试用户
        User.objects.filter(username__in=['admin', 'org01', 'plant01', 'op01', 'Qingyan']).delete()

        # 3. 创建超级管理员
        admin = User(username='admin', role='super', is_superuser=True, is_staff=True)
        admin.set_password('123456')
        admin.save()
        self._assign_user_to_group(admin, '超级管理员组')

        # 创建另一个超级管理员
        admin2 = User(username='Qingyan', role='super', is_superuser=True, is_staff=True)
        admin2.set_password('123456')
        admin2.save()
        self._assign_user_to_group(admin2, '超级管理员组')

        # 4. 创建公司管理员
        org = User(username='org01', role='org', is_staff=True, org_id=1)
        org.set_password('123456')
        org.save()
        self._assign_user_to_group(org, '公司管理员组')

        # 5. 创建电站管理员
        plant = User(username='plant01', role='plant', is_staff=True, org_id=1, plant_id=1)
        plant.set_password('123456')
        plant.save()
        self._assign_user_to_group(plant, '电站管理员组')

        # 6. 创建电站操作员
        op = User(username='op01', role='op', is_staff=True, org_id=1, plant_id=1)
        op.set_password('123456')
        op.save()
        self._assign_user_to_group(op, '电站操作员组')

        self.stdout.write(self.style.SUCCESS('三级权限用户和权限组已创建'))

    def _create_permission_groups(self):
        """创建权限组并分配权限"""

        # 定义组和权限映射（使用更精确的权限定义）
        group_permissions = {
            '超级管理员组': [
                # 用户管理权限 - auser | user
                ('auser', 'user', 'add_user'),
                ('auser', 'user', 'change_user'),
                ('auser', 'user', 'delete_user'),
                ('auser', 'user', 'view_user'),

                # 电站管理权限 - plant | plant
                ('plant', 'plant', 'add_plant'),
                ('plant', 'plant', 'change_plant'),
                ('plant', 'plant', 'delete_plant'),
                ('plant', 'plant', 'view_plant'),

                # 光伏板管理权限 - plant | panel
                ('plant', 'panel', 'add_panel'),
                ('plant', 'panel', 'change_panel'),
                ('plant', 'panel', 'delete_panel'),
                ('plant', 'panel', 'view_panel'),

                # 认证和授权权限 - auth | group, auth | permission
                ('auth', 'group', 'add_group'),
                ('auth', 'group', 'change_group'),
                ('auth', 'group', 'delete_group'),
                ('auth', 'group', 'view_group'),
                ('auth', 'permission', 'add_permission'),
                ('auth', 'permission', 'change_permission'),
                ('auth', 'permission', 'delete_permission'),
                ('auth', 'permission', 'view_permission'),
            ],
            '公司管理员组': [
                # 数据查看权限
                ('plant', 'plant', 'view_plant'),
                ('plant', 'panel', 'view_panel'),
            ],
            '电站管理员组': [
                # 电站管理
                ('plant', 'plant', 'add_plant'),
                ('plant', 'plant', 'change_plant'),
                ('plant', 'plant', 'view_plant'),
                # 光伏板管理
                ('plant', 'panel', 'add_panel'),
                ('plant', 'panel', 'change_panel'),
                ('plant', 'panel', 'delete_panel'),
                ('plant', 'panel', 'view_panel'),
            ],
            '电站操作员组': [
                # 只读权限
                ('plant', 'plant', 'view_plant'),
                ('plant', 'panel', 'view_panel'),
            ]
        }

        for group_name, permission_tuples in group_permissions.items():
            group, created = Group.objects.get_or_create(name=group_name)

            # 清空现有权限
            group.permissions.clear()

            # 添加新权限
            added_permissions = 0
            for app_label, model, codename in permission_tuples:
                try:
                    # 使用更精确的查询，指定app_label和model
                    content_type = ContentType.objects.get(app_label=app_label, model=model)
                    permission = Permission.objects.get(
                        content_type=content_type,
                        codename=codename
                    )
                    group.permissions.add(permission)
                    added_permissions += 1
                except (ContentType.DoesNotExist, Permission.DoesNotExist):
                    self.stdout.write(
                        self.style.WARNING(f'权限 {app_label}.{model}.{codename} 不存在，跳过')
                    )

            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'创建组: {group_name}，添加了 {added_permissions} 个权限')
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS(f'更新组: {group_name}，添加了 {added_permissions} 个权限')
                )

    def _assign_user_to_group(self, user, group_name):
        """将用户分配到指定组"""
        try:
            group = Group.objects.get(name=group_name)
            user.groups.add(group)
            self.stdout.write(
                self.style.SUCCESS(f'用户 {user.username} 已分配到 {group_name}')
            )
        except Group.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'组 {group_name} 不存在，无法分配用户 {user.username}')
            )