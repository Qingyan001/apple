def filter_by_user(user, queryset):
    """
    根据用户角色返回可见范围
    super -> 全表
    org   -> 本公司
    plant -> 本公司（仅查看，不能导出）
    op    -> 本电站
    """
    model_name = queryset.model._meta.model_name.lower()

    if user.role == 'super':
        return queryset

    if user.role in ('org', 'plant', 'op'):
        if model_name == 'plant':
            return queryset.filter(org__org_id=user.org_id)
        if model_name == 'panel':
            return queryset.filter(plant__org__org_id=user.org_id)
        if model_name == 'detectionrecord':
            return queryset.filter(plant__org__org_id=user.org_id)
        return queryset.filter(org__org_id=user.org_id)

    return queryset.none()