from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group
from django import forms
from .models import User
admin.site.site_header = '光伏智能检测平台'
admin.site.site_title = '光伏智能检测平台'


class UserCreationForm(forms.ModelForm):
    """自定义用户创建表单"""
    password1 = forms.CharField(label='密码', widget=forms.PasswordInput)
    password2 = forms.CharField(label='确认密码', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('username', 'email', 'phone', 'org_id', 'plant_id', 'groups')

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("两次输入的密码不匹配")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
            # 保存多对多关系（groups）
            self.save_m2m()
        return user


@admin.register(User)
class MyUserAdmin(UserAdmin):
    # 添加表单
    add_form = UserCreationForm

    # 添加时的字段
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'phone', 'org_id', 'plant_id', 'groups', 'password1', 'password2'),
        }),
    )

    # 编辑时的字段
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('个人信息', {'fields': ('first_name', 'last_name', 'email', 'phone')}),
        ('组织信息', {'fields': ('org_id', 'plant_id')}),
        ('权限', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        # 移除了重要日期和角色字段，角色通过组自动设置
    )

    list_display = ('username', 'email', 'get_role_display', 'phone', 'org_id', 'plant_id', 'is_staff', 'get_groups')
    list_filter = ('role', 'is_staff', 'is_active', 'groups')
    search_fields = ('username', 'phone', 'email')
    filter_horizontal = ('groups', 'user_permissions')
    readonly_fields = ('get_role_display',)

    def get_role_display(self, obj):
        """在列表和详情中显示所有角色名称"""
        # 组名到角色显示的映射
        group_role_display_mapping = {
            '超级管理员组': '超级管理员',
            '公司管理员组': '公司管理员',
            '电站管理员组': '电站管理员',
            '电站操作员组': '电站操作员'
        }

        # 获取用户的所有组对应的角色
        user_roles = []
        for group in obj.groups.all():
            role_display = group_role_display_mapping.get(group.name)
            if role_display and role_display not in user_roles:
                user_roles.append(role_display)

        if user_roles:
            return " + ".join(user_roles)  # 显示所有角色，用"+"连接
        else:
            return obj.get_role_display()  # 回退到主要角色显示

    get_role_display.short_description = '角色'

    def get_readonly_fields(self, request, obj=None):
        """
        根据用户角色设置只读字段
        """
        readonly_fields = list(super().get_readonly_fields(request, obj))

        # 添加角色显示字段
        readonly_fields.append('get_role_display')

        # 如果不是超级管理员，则组织信息字段为只读
        if not request.user.is_superuser or (request.user.role != 'super' and request.user.is_staff):
            readonly_fields.extend(['org_id', 'plant_id'])

        return readonly_fields

    def get_groups(self, obj):
        """在列表显示中展示用户所属的组"""
        group_names = [group.name for group in obj.groups.all()]
        if group_names:
            return " | ".join(group_names)  # 用"|"分隔显示所有组
        return "未分配组"

    get_groups.short_description = '所属权限组'

    def save_model(self, request, obj, form, change):
        """
        仅处理新用户密码 + 角色同步
        绝不触碰 is_staff / is_superuser
        """
        # import logging
        # logger = logging.getLogger(__name__)
        # logger.warning("=== save_model called ===")
        # logger.warning("POST keys: %s", list(request.POST.keys()))
        # logger.warning("is_staff in POST: %s", 'is_staff' in request.POST)
        # logger.warning("is_superuser in POST: %s", 'is_superuser' in request.POST)
        # logger.warning("cleaned_data is_staff: %s", form.cleaned_data.get('is_staff'))
        # logger.warning("cleaned_data is_superuser: %s", form.cleaned_data.get('is_superuser'))

        super().save_model(request, obj, form, change)

        # logger.warning("After save: is_staff=%s, is_superuser=%s", obj.is_staff, obj.is_superuser)

        # ✅ 立刻重新查库
        from django.db import transaction
        with transaction.atomic():
            fresh = User.objects.get(pk=obj.pk)
            # logger.warning("数据库里真实值: is_staff=%s, is_superuser=%s", fresh.is_staff, fresh.is_superuser)
        # # 1. 新用户：设置密码
        # if not change and 'password1' in form.cleaned_data:
        #     obj.set_password(form.cleaned_data['password1'])

        # 2. 让父类把用户正常写库（含 is_staff / is_superuser）
        super().save_model(request, obj, form, change)

        # # 3. 同步组 -> role（仅更新 role 字段）
        # if obj.groups.exists():
        #     obj._update_role_from_groups()
        #     obj.save(update_fields=['role'])

    def save_related(self, request, form, formsets, change):
        """
        保存多对多后，再同步一次角色
        """
        super().save_related(request, form, formsets, change)

        obj = form.instance
        if obj.groups.exists():
            obj._update_role_from_groups()
            obj.save(update_fields=['role'])

    def get_queryset(self, request):
        """控制数据可见范围"""
        qs = super().get_queryset(request)

        # 超级管理员看到所有用户
        if request.user.is_superuser and request.user.role == 'super':
            return qs

        # 其他用户只能看到自己
        return qs.filter(id=request.user.id)

    def get_form(self, request, obj=None, **kwargs):
        """自定义表单，在编辑界面隐藏角色字段"""
        form = super().get_form(request, obj, **kwargs)
        # 在编辑界面，我们不显示角色字段，因为它通过组自动设置
        if 'role' in form.base_fields:
            form.base_fields['role'].widget = forms.HiddenInput()
        return form


# 为Group admin添加自定义显示
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_role_display', 'get_permissions_count', 'get_users_count')
    filter_horizontal = ('permissions',)

    def get_role_display(self, obj):
        """显示组对应的角色"""
        group_role_mapping = {
            '超级管理员组': '超级管理员',
            '公司管理员组': '公司管理员',
            '电站管理员组': '电站管理员',
            '电站操作员组': '电站操作员'
        }
        return group_role_mapping.get(obj.name, '未知角色')

    get_role_display.short_description = '对应角色'

    def get_permissions_count(self, obj):
        return obj.permissions.count()

    get_permissions_count.short_description = '权限数量'

    def get_users_count(self, obj):
        return obj.user_set.count()

    get_users_count.short_description = '用户数量'


# 重新注册Group使用自定义Admin
try:
    admin.site.unregister(Group)
except admin.sites.NotRegistered:
    pass
admin.site.register(Group, GroupAdmin)