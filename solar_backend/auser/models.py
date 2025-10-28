from django.contrib.auth.models import AbstractUser, Group
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('super', '超级管理员'),
        ('org', '公司管理员'),
        ('plant', '电站管理员'),
        ('op', '电站操作员'),
    ]
    role = models.CharField('角色', max_length=10, choices=ROLE_CHOICES, default='op')
    phone = models.CharField('手机号', max_length=20, blank=True)
    org_id = models.BigIntegerField('公司ID', null=True, blank=True)
    plant_id = models.BigIntegerField('电站ID', null=True, blank=True)
    wx_openid = models.CharField('微信openid', max_length=50, blank=True)

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        """用户保存时的逻辑"""
        # 如果是新用户，先保存以获取ID
        is_new = self.pk is None
        if is_new:
            super().save(*args, **kwargs)

        # 如果用户有组，根据组更新角色
        if self.groups.exists():
            self._update_role_from_groups()
            # ❌ 不要在这里强制 update_fields
            # kwargs['update_fields'] = ['role']

        # 如果不是新用户，正常保存
        if not is_new:
            super().save(*args, **kwargs)

    def _update_role_from_groups(self):
        """从用户所属的组中推断角色"""
        # 组名到角色的映射
        group_role_mapping = {
            '超级管理员组': 'super',
            '公司管理员组': 'org',
            '电站管理员组': 'plant',
            '电站操作员组': 'op'
        }

        # 获取用户的所有组
        user_groups = self.groups.all()

        # 按优先级选择角色（超级管理员 > 公司管理员 > 电站管理员 > 电站操作员）
        priority_order = ['super', 'org', 'plant', 'op']

        assigned_roles = []
        for group in user_groups:
            role = group_role_mapping.get(group.name)
            if role and role not in assigned_roles:
                assigned_roles.append(role)

        # 如果有分配的角色，选择优先级最高的作为主要角色
        if assigned_roles:
            for role in priority_order:
                if role in assigned_roles:
                    self.role = role  # 设置优先级最高的角色为主要角色
                    break
        else:
            # 如果没有分配任何组，设置为默认角色
            self.role = 'op'

        # 返回所有分配的角色（用于显示）
        return assigned_roles

    class Meta:
        db_table = 'auser_user'
        verbose_name = '用户'
        verbose_name_plural = '用户'