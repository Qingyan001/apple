from rest_framework import viewsets, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from auser.permissions import IsPlantManager, IsPlantOp, HasModulePermission
from auser.filters import filter_by_user
from .models import Plant, Panel


class PlantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plant
        fields = ['id', 'name', 'capacity_mw', 'panel_cols', 'panel_rows']


class PlantViewSet(viewsets.ModelViewSet):
    serializer_class = PlantSerializer

    def get_permissions(self):
        """动态权限控制"""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            # 写操作需要电站管理员权限
            permission_classes = [IsAuthenticated, IsPlantManager]
        else:
            # 读操作所有认证用户都可以
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        return filter_by_user(self.request.user, Plant.objects.all())

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated, HasModulePermission('data_export')])
    def export(self, request):
        """数据导出接口 - 需要数据导出权限"""
        # 导出逻辑
        return Response({'message': '导出成功'})


class PanelSerializer(serializers.ModelSerializer):
    plant_name = serializers.CharField(source='plant.name', read_only=True)

    class Meta:
        model = Panel
        fields = ['id', 'plant', 'plant_name', 'area_code', 'panel_code', 'row_idx', 'col_idx', 'status']


class PanelViewSet(viewsets.ModelViewSet):
    serializer_class = PanelSerializer

    def get_permissions(self):
        """动态权限控制"""
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsAuthenticated, IsPlantManager]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        qs = filter_by_user(self.request.user, Panel.objects.all())
        plant = self.request.query_params.get('plant')
        if plant:
            qs = qs.filter(plant_id=plant)
        return qs