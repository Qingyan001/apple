# visualization/admin.py
from django.contrib import admin
from django.urls import path
from django.shortcuts import render
from django.db.models import Count, Q
from plant.models import Plant, Panel
from auser.models import User
from auser.permissions import IsOrg

class VisualizationAdmin(admin.ModelAdmin):
    """数据可视化管理界面 - SimpleUI 兼容版本"""

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view),
                 name='visualization_dashboard'),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        # print("✅ dashboard_view 被调用")
        context = self.get_visualization_context(request)
        return render(request, 'admin/visualization/advanced_dashboard.html', context)

    def get_visualization_context(self, request):
        """获取可视化数据上下文"""
        try:
            # 基础统计
            plants = Plant.objects.all()
            panels = Panel.objects.all()
            users = User.objects.all()

            # 电站统计
            plant_stats = []
            for plant in plants:
                plant_panels = panels.filter(plant=plant)
                plant_users = users.filter(plant_id=plant.id)

                # 计算健康率
                ok_panels = plant_panels.filter(status='OK').count()
                health_rate = round((ok_panels / plant_panels.count() * 100), 2) if plant_panels.count() > 0 else 0

                plant_stats.append({
                    'id': plant.id,
                    'name': plant.name,
                    'capacity_mw': float(plant.capacity_mw),
                    'panel_count': plant_panels.count(),
                    'user_count': plant_users.count(),
                    'health_rate': health_rate
                })

            # 用户角色分布
            role_stats = users.values('role').annotate(count=Count('id')).order_by('-count')

            # 光伏板状态分布
            panel_status_stats = panels.values('status').annotate(count=Count('id')).order_by('-count')

            return {
                'title': '数据可视化仪表板',
                'plants': plants,
                'stats': {
                    'total_plants': plants.count(),
                    'total_panels': panels.count(),
                    'total_users': users.count(),
                },
                'plant_stats': plant_stats,
                'role_stats': list(role_stats),
                'panel_status_stats': list(panel_status_stats),
            }
        except Exception as e:
            # 如果数据获取失败，返回空数据
            return {
                'title': '数据可视化仪表板',
                'plants': [],
                'stats': {
                    'total_plants': 0,
                    'total_panels': 0,
                    'total_users': 0,
                },
                'plant_stats': [],
                'role_stats': [],
                'panel_status_stats': [],
                'error': str(e)
            }

    def changelist_view(self, request, extra_context=None):
        """重写列表视图，重定向到仪表板"""
        from django.http import HttpResponseRedirect
        return HttpResponseRedirect('dashboard/')

# 创建一个虚拟模型来注册管理界面
from django.db import models

class Visualization(models.Model):
    """虚拟模型用于注册可视化管理界面"""

    class Meta:
        verbose_name = '数据可视化'
        verbose_name_plural = '数据可视化'
        app_label = 'visualization'

# 注册虚拟模型并使用自定义管理类
admin.site.register(Visualization, VisualizationAdmin)