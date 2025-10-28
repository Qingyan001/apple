# visualization/views.py
from datetime import datetime, timedelta
from django.db.models import Count, Q, Avg, Max
from django.db.models.functions import TruncDate, TruncMonth, TruncWeek, TruncHour
from django.core.cache import cache
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.authentication import SessionAuthentication
from auser.permissions import HasModulePermission
from auser.filters import filter_by_user
from plant.models import Plant, Panel
from imageai.models import DetectionRecord
from auser.models import User
import time
from django.core.cache import cache
import hashlib
from django.utils import timezone
import pytz

from solar_backend import settings


class SmartDashboardView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, HasModulePermission]
    required_module = 'data_visualization'

    def get(self, request):
        try:
            start_time = time.time()
            user = request.user

            # 详细调试信息
            print("=" * 50)
            print("🔍 DEBUG: SmartDashboardView 被调用")
            print(f"🔍 用户: {user.username} (ID: {user.id}, 角色: {user.role})")
            print(f"🔍 请求参数: {dict(request.GET)}")
            print(f"🔍 认证状态: {request.user.is_authenticated}")

            # 获取日期范围
            start_date, end_date = self.get_date_range(request)
            print(f"🔍 日期范围: {start_date} 到 {end_date}")

            # 基础数据查询
            print("🔍 开始查询数据...")

            # 1. 电站数据
            plants_query = Plant.objects.all()
            plants = filter_by_user(user, plants_query)
            print(f"🔍 电站查询: 总数={plants_query.count()}, 过滤后={plants.count()}")

            # 2. 光伏板数据
            panels_query = Panel.objects.all()
            panels = filter_by_user(user, panels_query)
            print(f"🔍 光伏板查询: 总数={panels_query.count()}, 过滤后={panels.count()}")

            # 3. 用户数据
            if user.role == 'super':
                users = User.objects.all()
            elif user.role == 'org':
                users = User.objects.filter(org_id=user.org_id)
            elif user.role in ('plant', 'op'):
                users = User.objects.filter(plant_id=user.plant_id)
            else:
                users = User.objects.none()
            print(f"🔍 用户查询: 总数={User.objects.count()}, 过滤后={users.count()}")

            # 4. 检测记录数据
            detections_query = DetectionRecord.objects.filter(
                upload_time__range=[start_date, end_date]
            ).select_related('plant')
            detections = filter_by_user(user, detections_query)
            print(f"🔍 检测记录查询: 总数={detections_query.count()}, 过滤后={detections.count()}")

            # 获取统计信息
            summary = self.get_summary_stats(plants, panels, detections, users)
            print(f"🔍 统计汇总: {summary}")

            result_data = {
                'date_range': {
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d'),
                    'days': (end_date - start_date).days,
                    'is_today': (datetime.now().date() == start_date.date())
                },
                'summary': summary,
                'load_time': round(time.time() - start_time, 3),
                'cached': False,
                'total_records': detections.count()
            }

            print("🔍 返回数据准备完成")
            print("=" * 50)

            return Response(result_data)

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"❌ SmartDashboardView 错误: {str(e)}")
            print(f"🔍 详细错误: {error_details}")

            return Response({
                'error': '数据获取失败',
                'detail': str(e),
                'debug_info': {
                    'user': request.user.username if request.user.is_authenticated else '未认证',
                    'role': request.user.role if request.user.is_authenticated else '无',
                    'authenticated': request.user.is_authenticated
                }
            }, status=500)

    def get_date_range(self, request):
        """日期范围处理"""
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        time_range = request.GET.get('time_range', 'today')

        end_date = datetime.now().replace(hour=23, minute=59, second=59)

        if start_date_str and end_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').replace(hour=0, minute=0, second=0)
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
                return start_date, end_date
            except ValueError:
                pass

        # 预设时间范围
        ranges = {
            'today': 0,
            '7': 7,
            '30': 30,
            '90': 90
        }
        days = ranges.get(time_range, 0)
        start_date = end_date - timedelta(days=days)
        start_date = start_date.replace(hour=0, minute=0, second=0)

        return start_date, end_date

    def get_summary_stats(self, plants, panels, detections, users):
        """基础统计信息"""
        # 检测统计
        detection_stats = detections.aggregate(
            total=Count('id'),
            defects=Count('id', filter=~Q(defect_type__in=['Clean', None])),
            avg_confidence=Avg('confidence', filter=Q(confidence__isnull=False))
        )

        total_detections = detection_stats['total'] or 0
        total_defects = detection_stats['defects'] or 0
        defect_rate = (total_defects / total_detections * 100) if total_detections > 0 else 0

        # 用户统计
        user_stats = users.aggregate(
            total=Count('id'),
            super=Count('id', filter=Q(role='super')),
            org=Count('id', filter=Q(role='org')),
            plant=Count('id', filter=Q(role='plant')),
            op=Count('id', filter=Q(role='op'))
        )

        # 光伏板状态统计
        panel_stats = panels.aggregate(
            total=Count('id'),
            ok=Count('id', filter=Q(status='OK')),
            warning=Count('id', filter=Q(status='WARNING')),
            error=Count('id', filter=Q(status='ERROR'))
        )

        return {
            # 基础统计
            'total_plants': plants.count(),
            'total_panels': panels.count(),
            'total_users': user_stats['total'],
            'total_detections': total_detections,
            'total_defects': total_defects,
            'defect_rate': round(defect_rate, 2),
            'avg_confidence': round((detection_stats['avg_confidence'] or 0) * 100, 2),

            # 光伏板状态
            'panel_status': {
                'OK': panel_stats['ok'] or 0,
                'WARNING': panel_stats['warning'] or 0,
                'ERROR': panel_stats['error'] or 0
            },

            # 用户角色统计
            'user_roles': {
                'super': user_stats['super'],
                'org': user_stats['org'],
                'plant': user_stats['plant'],
                'op': user_stats['op']
            }
        }


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated, HasModulePermission])
def load_chart_data(request):
    """按需加载图表数据"""
    try:
        chart_type = request.GET.get('chart_type')
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        time_range = request.GET.get('time_range', 'today')

        print(f"📊 图表数据请求 - 类型: {chart_type}")

        # 获取日期范围
        start_date, end_date = get_chart_date_range(start_date_str, end_date_str, time_range)

        user = request.user
        plants = filter_by_user(user, Plant.objects.all())
        panels = filter_by_user(user, Panel.objects.all())

        # 用户数据
        if user.role == 'super':
            users = User.objects.all()
        elif user.role == 'org':
            users = User.objects.filter(org_id=user.org_id)
        elif user.role in ('plant', 'op'):
            users = User.objects.filter(plant_id=user.plant_id)
        else:
            users = User.objects.none()

        detections = filter_by_user(user, DetectionRecord.objects.filter(
            upload_time__range=[start_date, end_date]
        ))

        # 扩展图表类型支持
        if chart_type == 'detection_trend':
            data = get_detection_trend_data(detections, start_date, end_date)
        elif chart_type == 'defect_distribution':
            data = get_defect_distribution_data(detections)
        elif chart_type == 'plant_comparison':
            data = get_plant_comparison_data(plants, detections, panels)
        elif chart_type == 'user_analysis':
            data = get_user_analysis_data(users)
        elif chart_type == 'panel_status':
            data = get_panel_status_data(panels)
        elif chart_type == 'detection_mode':
            data = get_detection_mode_data(detections)
        elif chart_type == 'confidence_distribution':
            data = get_confidence_distribution_data(detections)
        elif chart_type == 'plant_capacity_analysis':
            data = get_plant_capacity_analysis(plants, panels)
        elif chart_type == 'detection_quality_analysis':
            data = get_detection_quality_analysis(detections)
        elif chart_type == 'user_activity_analysis':
            data = get_user_activity_analysis(users, detections)
        elif chart_type == 'panel_grid_analysis':
            data = get_panel_grid_analysis(panels)
        elif chart_type == 'time_period_analysis':
            data = get_time_period_analysis(detections, start_date, end_date)
        else:
            return Response({'error': '未知的图表类型'}, status=400)

        print(f"📊 返回图表数据: {chart_type}")
        return Response(data)

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"❌ load_chart_data 错误: {str(e)}")

        return Response({
            'error': '图表数据获取失败',
            'detail': str(e)
        }, status=500)


def get_chart_date_range(start_date_str, end_date_str, time_range):
    """获取图表日期范围"""
    if start_date_str and end_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').replace(hour=0, minute=0, second=0)
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
            return start_date, end_date
        except ValueError:
            pass

    end_date = datetime.now().replace(hour=23, minute=59, second=59)

    ranges = {
        'today': 0,
        '7': 7,
        '30': 30,
        '90': 90
    }
    days = ranges.get(time_range, 0)
    start_date = end_date - timedelta(days=days)
    start_date = start_date.replace(hour=0, minute=0, second=0)

    return start_date, end_date


def get_detection_trend_data(detections, start_date, end_date):
    """检测趋势：纯 Python 按天聚合，避开 TruncDate"""
    days_diff = (end_date - start_date).days

    # 按天聚合
    daily_dict = {}
    for rec in detections:
        day = rec.upload_time.date()
        daily_dict.setdefault(day, {'total': 0, 'defects': 0, 'normal': 0})
        daily_dict[day]['total'] += 1
        if rec.defect_type in ['Clean', None]:
            daily_dict[day]['normal'] += 1
        else:
            daily_dict[day]['defects'] += 1

    # 填充缺失日期
    date_list = []
    current = start_date.date()
    while current <= end_date.date():
        date_list.append(current)
        current += timedelta(days=1)

    filled = []
    for d in date_list:
        date_str = d.strftime('%m-%d')
        record = daily_dict.get(d, {'total': 0, 'defects': 0, 'normal': 0})
        filled.append({
            'date': date_str,
            'total': record['total'],
            'defects': record['defects'],
            'normal': record['normal']
        })

    return {
        'type': 'detection_trend',
        'data': filled,
        'granularity': 'daily'
    }


def get_defect_distribution_data(detections):
    """缺陷分布数据"""
    defect_data = list(detections.exclude(
        defect_type__in=[None, 'Clean']
    ).values('defect_type').annotate(
        count=Count('id')
    ).order_by('-count'))

    total_defects = sum(item['count'] for item in defect_data)

    result = []
    for item in defect_data:
        result.append({
            'name': item['defect_type'],
            'value': item['count'],
            'percentage': round((item['count'] / total_defects * 100), 2) if total_defects > 0 else 0
        })

    # 添加正常数据
    clean_count = detections.filter(defect_type='Clean').count()
    if clean_count > 0:
        result.append({
            'name': 'Clean',
            'value': clean_count,
            'percentage': round((clean_count / detections.count() * 100), 2) if detections.count() > 0 else 0
        })

    return {
        'type': 'defect_distribution',
        'data': result
    }


def get_plant_comparison_data(plants, detections, panels):
    """电站对比数据"""
    plant_stats = []

    for plant in plants:
        plant_detections = detections.filter(plant=plant)
        plant_panels = panels.filter(plant=plant)

        # 获取该电站的用户数量
        plant_users_count = User.objects.filter(plant_id=plant.id).count()

        stats = plant_detections.aggregate(
            total=Count('id'),
            defects=Count('id', filter=~Q(defect_type__in=['Clean', None])),
            avg_confidence=Avg('confidence')
        )

        total_detections = stats['total'] or 0
        defect_count = stats['defects'] or 0
        defect_rate = (defect_count / total_detections * 100) if total_detections > 0 else 0

        # 计算健康率
        ok_panels = plant_panels.filter(status='OK').count()
        total_plant_panels = plant_panels.count()
        health_rate = round((ok_panels / total_plant_panels * 100), 2) if total_plant_panels > 0 else 0

        plant_stats.append({
            'id': plant.id,
            'name': plant.name,
            'capacity_mw': float(plant.capacity_mw),
            'panel_count': total_plant_panels,
            'user_count': plant_users_count,
            'detection_count': total_detections,
            'defect_count': defect_count,
            'defect_rate': round(defect_rate, 2),
            'health_rate': health_rate,
            'avg_confidence': round((stats['avg_confidence'] or 0) * 100, 2)
        })

    return {
        'type': 'plant_comparison',
        'data': sorted(plant_stats, key=lambda x: x['panel_count'], reverse=True)
    }


def get_user_analysis_data(users):
    """用户分析数据 - 修复plant关联问题"""
    role_stats = users.values('role').annotate(
        count=Count('id')
    ).order_by('-count')

    # 修复：使用正确的字段名查询电站用户分布
    plant_users = users.exclude(plant_id__isnull=True).values(
        'plant_id'
    ).annotate(
        user_count=Count('id')
    ).order_by('-user_count')[:10]

    # 获取电站名称
    plant_user_data = []
    for item in plant_users:
        plant_name = f"电站{item['plant_id']}"
        if item['plant_id']:
            try:
                from plant.models import Plant
                plant = Plant.objects.filter(id=item['plant_id']).first()
                plant_name = plant.name if plant else plant_name
            except:
                pass

        plant_user_data.append({
            'plant_id': item['plant_id'],
            'plant_name': plant_name,
            'user_count': item['user_count']
        })

    total_users = users.count()

    role_data = []
    for item in role_stats:
        role_display = {
            'super': '超级管理员',
            'org': '公司管理员',
            'plant': '电站管理员',
            'op': '电站操作员'
        }.get(item['role'], item['role'])

        role_data.append({
            'role': role_display,
            'count': item['count'],
            'percentage': round((item['count'] / total_users * 100), 2) if total_users > 0 else 0
        })

    return {
        'type': 'user_analysis',
        'role_distribution': role_data,
        'plant_users': plant_user_data
    }


def get_panel_status_data(panels):
    """光伏板状态数据"""
    status_data = panels.values('status').annotate(
        count=Count('id')
    ).order_by('-count')

    # 按电站统计光伏板分布
    plant_panels = panels.values('plant_id', 'plant__name').annotate(
        total=Count('id'),
        ok=Count('id', filter=Q(status='OK')),
        warning=Count('id', filter=Q(status='WARNING')),
        error=Count('id', filter=Q(status='ERROR'))
    ).order_by('-total')[:10]

    total_panels = panels.count()

    status_distribution = []
    for item in status_data:
        status_distribution.append({
            'status': item['status'],
            'count': item['count'],
            'percentage': round((item['count'] / total_panels * 100), 2) if total_panels > 0 else 0
        })

    return {
        'type': 'panel_status',
        'status_distribution': status_distribution,
        'plant_distribution': list(plant_panels)
    }


def get_detection_mode_data(detections):
    """检测模式数据"""
    mode_data = detections.values('detection_mode').annotate(
        count=Count('id')
    ).order_by('-count')

    total = detections.count()

    result = []
    for item in mode_data:
        result.append({
            'mode': item['detection_mode'],
            'count': item['count'],
            'percentage': round((item['count'] / total * 100), 2) if total > 0 else 0
        })

    return {
        'type': 'detection_mode',
        'data': result
    }


def get_confidence_distribution_data(detections):
    """置信度分布数据"""
    distribution = []
    ranges = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0)]

    for min_val, max_val in ranges:
        count = detections.filter(
            confidence__gte=min_val,
            confidence__lt=max_val
        ).count()

        distribution.append({
            'range': f"{int(min_val * 100)}%-{int(max_val * 100)}%",
            'count': count
        })

    return {
        'type': 'confidence_distribution',
        'data': distribution
    }


def get_plant_capacity_analysis(plants, panels):
    """电站容量分析"""
    capacity_data = []

    for plant in plants:
        plant_panels = panels.filter(plant=plant)

        # 计算实际使用的组件数量与容量的关系
        panel_count = plant_panels.count()
        capacity = float(plant.capacity_mw)

        # 计算单位容量组件数（组件数/MW）
        panels_per_mw = round(panel_count / capacity, 2) if capacity > 0 else 0

        capacity_data.append({
            'plant_name': plant.name,
            'capacity_mw': capacity,
            'panel_count': panel_count,
            'panels_per_mw': panels_per_mw,
            'efficiency': round((panel_count / (capacity * 100)) * 100, 2) if capacity > 0 else 0
        })

    return {
        'type': 'plant_capacity_analysis',
        'data': sorted(capacity_data, key=lambda x: x['capacity_mw'], reverse=True)
    }


def get_detection_quality_analysis(detections):
    """检测质量分析"""
    # 按缺陷类型分析平均置信度
    defect_confidence = detections.exclude(
        defect_type__in=[None, 'Clean']
    ).values('defect_type').annotate(
        count=Count('id'),
        avg_confidence=Avg('confidence')
    ).order_by('-avg_confidence')

    quality_data = []
    for item in defect_confidence:
        quality_data.append({
            'defect_type': item['defect_type'],
            'count': item['count'],
            'avg_confidence': round((item['avg_confidence'] or 0) * 100, 2),
            'quality_level': '高' if (item['avg_confidence'] or 0) > 0.8 else '中' if (item[
                                                                                           'avg_confidence'] or 0) > 0.5 else '低'
        })

    # 总体质量统计
    total_detections = detections.count()
    high_confidence = detections.filter(confidence__gte=0.8).count()
    medium_confidence = detections.filter(confidence__gte=0.5, confidence__lt=0.8).count()
    low_confidence = detections.filter(confidence__lt=0.5).count()

    return {
        'type': 'detection_quality_analysis',
        'defect_quality': quality_data,
        'overall_quality': {
            'total_detections': total_detections,
            'high_confidence': high_confidence,
            'medium_confidence': medium_confidence,
            'low_confidence': low_confidence,
            'high_percentage': round((high_confidence / total_detections * 100), 2) if total_detections > 0 else 0
        }
    }


def get_user_activity_analysis(users, detections):
    """用户活动分析 - 修复plant关联问题"""
    user_activity = []

    for user in users:
        user_detections = detections.filter(user=user)
        detection_count = user_detections.count()

        if detection_count > 0:
            # 计算用户最近活动时间
            last_activity = user_detections.aggregate(
                last_detection=Max('upload_time')
            )['last_detection']

            # 计算用户活跃度
            days_since_last = (datetime.now().replace(
                tzinfo=last_activity.tzinfo) - last_activity).days if last_activity else 999

            activity_level = '高' if days_since_last <= 1 else '中' if days_since_last <= 7 else '低'

            # 修复：使用select_related获取plant信息，或者直接使用plant_id
            plant_name = "未分配电站"
            if user.plant_id:
                try:
                    from plant.models import Plant
                    plant = Plant.objects.filter(id=user.plant_id).first()
                    plant_name = plant.name if plant else f"电站{user.plant_id}"
                except:
                    plant_name = f"电站{user.plant_id}"

            user_activity.append({
                'username': user.username,
                'role': user.role,
                'detection_count': detection_count,
                'last_activity': last_activity.strftime('%Y-%m-%d %H:%M') if last_activity else '无',
                'activity_level': activity_level,
                'plant_name': plant_name
            })

    return {
        'type': 'user_activity_analysis',
        'data': sorted(user_activity, key=lambda x: x['detection_count'], reverse=True)[:15]  # 限制显示数量
    }


def get_panel_grid_analysis(panels):
    """光伏板网格分析"""
    # 分析每个电站的网格分布
    plant_grids = panels.values('plant_id', 'plant__name').annotate(
        total_panels=Count('id'),
        max_col=Max('col_idx'),
        max_row=Max('row_idx'),
        ok_count=Count('id', filter=Q(status='OK')),
        warning_count=Count('id', filter=Q(status='WARNING')),
        error_count=Count('id', filter=Q(status='ERROR'))
    ).order_by('-total_panels')

    grid_data = []
    for item in plant_grids:
        grid_data.append({
            'plant_name': item['plant__name'],
            'total_panels': item['total_panels'],
            'grid_size': f"{item['max_col'] + 1} × {item['max_row'] + 1}",
            'ok_count': item['ok_count'],
            'warning_count': item['warning_count'],
            'error_count': item['error_count'],
            'coverage_rate': round((item['total_panels'] / ((item['max_col'] + 1) * (item['max_row'] + 1)) * 100),
                                   2) if (item['max_col'] + 1) * (item['max_row'] + 1) > 0 else 0
        })

    return {
        'type': 'panel_grid_analysis',
        'data': grid_data
    }


def get_time_period_analysis(detections, start_date, end_date):
    """
    时间段分析：先转本地时区再提取小时/星期
    """
    tz = pytz.timezone(settings.TIME_ZONE)          # Asia/Shanghai
    hourly_dict = {}
    weekday_dict = {}

    for rec in detections:
        # 1. 转成 aware 本地时间
        local_time = timezone.localtime(rec.upload_time, tz)
        hour = local_time.hour
        weekday = local_time.weekday()      # 0=周一

        hourly_dict[hour] = hourly_dict.get(hour, 0) + 1
        weekday_dict[weekday] = weekday_dict.get(weekday, 0) + 1

    # 补齐 24 小时
    hourly_filled = [
        {'hour': f"{h:02d}:00", 'count': hourly_dict.get(h, 0), 'defect_rate': 0}
        for h in range(24)
    ]

    # 补齐星期
    weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    weekday_filled = [
        {'day': day_name, 'count': weekday_dict.get(i, 0), 'defect_rate': 0}
        for i, day_name in enumerate(weekdays)
    ]

    return {
        'type': 'time_period_analysis',
        'hourly': hourly_filled,
        'weekday': weekday_filled
    }