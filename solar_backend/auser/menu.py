def get_user_menu(user):
    """根据用户角色返回菜单配置"""

    # 基础菜单结构
    all_menus = {
        'plant_management': {
            'name': '电站管理',
            'icon': 'el-icon-office-building',
            'permissions': ['super', 'plant', 'op'],  # 所有用户都可以查看电站
            'children': [
                {'name': '电站列表', 'path': '/plant/plants'},
                {'name': '光伏板列表', 'path': '/plant/panels'},
            ]
        },
        'panel_management': {
            'name': '光伏板管理',
            'icon': 'el-icon-sunny',
            'permissions': ['super', 'plant'],  # 只有超级管理员和电站管理员可以管理
            'children': [
                {'name': '新增光伏板', 'path': '/plant/panels/create'},
                {'name': '批量导入', 'path': '/plant/panels/import'},
            ]
        },
        'image_detection': {
            'name': '图片检测',
            'icon': 'el-icon-camera',
            'permissions': ['super', 'plant', 'op'],  # 所有用户都可以使用图片检测
            'children': [
                {'name': '单张检测', 'path': '/imageai/single'},
                {'name': '批量检测', 'path': '/imageai/batch'},
                {'name': '检测历史', 'path': '/imageai/history'},
            ]
        },
        'data_visualization': {
            'name': '数据可视化',
            'icon': 'el-icon-data-analysis',
            'permissions': ['super', 'org', 'plant'],  # 公司管理员和电站管理员可以查看
            'children': [
                {'name': '可视化仪表板', 'path': '/admin/visualization/visualization/dashboard/'},
                {'name': '电站数据', 'path': '/visualization/plant'},
            ]
        },
        'data_export': {
            'name': '数据导出',
            'icon': 'el-icon-download',
            'permissions': ['super', 'org'],  # 只有超级管理员和公司管理员可以导出
            'children': [
                {'name': '报表导出', 'path': '/export/reports'},
                {'name': '数据统计', 'path': '/export/statistics'},
            ]
        },
        'user_management': {
            'name': '用户管理',
            'icon': 'el-icon-user',
            'permissions': ['super'],  # 只有超级管理员可以管理用户
            'children': [
                {'name': '用户列表', 'path': '/admin/auser/user/'},
                {'name': '权限管理', 'path': '/admin/auth/group/'},
            ]
        }
    }

    # 过滤用户有权限的菜单
    user_role = user.role
    accessible_menus = {}

    for key, menu in all_menus.items():
        if user_role in menu['permissions']:
            # 还需要过滤子菜单的权限
            filtered_children = []
            if 'children' in menu:
                for child in menu['children']:
                    # 如果有子菜单权限控制，在这里添加
                    filtered_children.append(child)
            menu_copy = menu.copy()
            if filtered_children:
                menu_copy['children'] = filtered_children
            accessible_menus[key] = menu_copy

    return accessible_menus