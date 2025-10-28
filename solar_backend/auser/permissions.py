from rest_framework.permissions import BasePermission


class IsSuper(BasePermission):
    """超级管理员"""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        # 检查角色或组权限
        return request.user.role == 'super' or request.user.groups.filter(name='超级管理员组').exists()


class IsOrg(BasePermission):
    """公司管理员"""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        # 检查角色或组权限
        return (request.user.role in ('super', 'org') or
                request.user.groups.filter(name__in=['超级管理员组', '公司管理员组']).exists())


class IsPlantManager(BasePermission):
    """电站管理员"""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        # 检查角色或组权限
        return (request.user.role in ('super', 'plant') or
                request.user.groups.filter(name__in=['超级管理员组', '电站管理员组']).exists())


class IsPlantOp(BasePermission):
    """电站操作员"""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        # 检查角色或组权限
        return (request.user.role in ('super', 'plant', 'op') or
                request.user.groups.filter(name__in=['超级管理员组', '电站管理员组', '电站操作员组']).exists())


class HasModulePermission(BasePermission):
    """模块权限控制"""

    # 修改：添加一个可选的模块名参数，但主要通过在视图中传递
    def __init__(self, module_name=None):
        self.module_name = module_name

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        user_role = request.user.role

        # 模块权限映射
        module_permissions = {
            'plant_management': ['super', 'plant'],  # 电站管理
            'panel_management': ['super', 'plant'],  # 光伏板管理
            'image_detection': ['super', 'plant', 'op'],  # 图片检测
            'data_visualization': ['super', 'org', 'plant'],  # 数据可视化 - 修复：添加 'op'
            'data_export': ['super', 'org'],  # 数据导出
        }

        # 超级管理员拥有所有权限
        if user_role == 'super':
            return True

        # 从视图获取模块名，如果没有则使用初始化参数
        module_name = getattr(view, 'required_module', None) or self.module_name

        if not module_name:
            # 如果没有指定模块名，默认允许访问
            return True

        # 检查模块权限
        allowed_roles = module_permissions.get(module_name, [])
        return user_role in allowed_roles


# 向后兼容的别名
IsPlant = IsPlantManager
IsOp = IsPlantOp