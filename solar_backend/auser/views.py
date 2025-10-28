from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.views import TokenRefreshView
from .permissions import IsSuper  # 导入权限类
from .menu import get_user_menu

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = User.objects.filter(username=username).first()
    if user and user.check_password(password):
        refresh = RefreshToken.for_user(user)
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'role': user.role,
            'user_id': user.id,
            'username': user.username,
        })
    return Response({'detail': '用户名或密码错误'}, status=400)


@api_view(['POST'])
@permission_classes([IsSuper])  # 只有超级管理员可以创建用户
def register_view(request):
    """
    只有超级管理员可以创建用户
    """
    role = request.data.get('role')
    if role not in ('super', 'org', 'plant', 'op'):
        return Response({'detail': '角色只能是 super/org/plant/op'}, status=400)

    # 检查用户名是否已存在
    if User.objects.filter(username=request.data['username']).exists():
        return Response({'detail': '用户名已存在'}, status=400)

    user = User.objects.create_user(
        username=request.data['username'],
        password=request.data['password'],
        phone=request.data.get('phone', ''),
        role=role,
        org_id=request.data.get('org_id'),
        plant_id=request.data.get('plant_id'),
    )
    refresh = RefreshToken.for_user(user)
    return Response({
        'refresh': str(refresh),
        'access': str(refresh.access_token),
        'role': user.role,
        'user_id': user.id,
        'username': user.username,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_view(request):
    """手动包装刷新接口，保持 URL 一致"""
    return TokenRefreshView.as_view()(request)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    """
    用户更新自己的基本信息（不能修改角色）
    """
    user = request.user
    data = request.data.copy()

    # 移除角色字段，防止普通用户修改角色
    if 'role' in data and user.role != 'super':
        data.pop('role')

    # 移除组织ID和电站ID，防止越权修改
    if 'org_id' in data and user.role != 'super':
        data.pop('org_id')
    if 'plant_id' in data and user.role != 'super':
        data.pop('plant_id')

    for attr, value in data.items():
        if hasattr(user, attr) and attr not in ['id', 'password']:
            setattr(user, attr, value)

    user.save()
    return Response({
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'phone': user.phone,
        'message': '个人信息更新成功'
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_menu(request):
    """获取用户菜单"""
    menu = get_user_menu(request.user)

    # 调试信息（生产环境可以移除）
    print(f"用户角色: {request.user.role}")
    print(f"用户权限组: {[g.name for g in request.user.groups.all()]}")
    print(f"返回的菜单键: {list(menu.keys())}")

    return Response(menu)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_info(request):
    """获取用户信息"""
    user = request.user
    return Response({
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'role_display': user.get_role_display(),
        'phone': user.phone,
    })