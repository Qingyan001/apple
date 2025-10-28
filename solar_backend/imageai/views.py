import uuid
from django.core.paginator import Paginator
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction, models  # 添加 models 导入
from auser.permissions import IsPlant, IsPlantOp
from auser.filters import filter_by_user
from .models import DetectionRecord
from .serializers import (
    DetectionRecordSerializer,
    SingleDetectionRequestSerializer,
    BatchDetectionRequestSerializer
)
from .tasks import process_single_detection, process_batch_images
import logging

logger = logging.getLogger(__name__)


class DetectionRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """检测记录查看"""
    permission_classes = [IsAuthenticated, IsPlantOp]
    serializer_class = DetectionRecordSerializer

    def get_queryset(self):
        qs = filter_by_user(self.request.user, DetectionRecord.objects.select_related('plant', 'user'))

        # 查询过滤
        detection_mode = self.request.query_params.get('detection_mode')
        defect_type = self.request.query_params.get('defect_type')
        date = self.request.query_params.get('date')
        area_code = self.request.query_params.get('area_code')
        panel_code = self.request.query_params.get('panel_code')
        batch_group = self.request.query_params.get('batch_group')

        if detection_mode:
            qs = qs.filter(detection_mode=detection_mode)
        if defect_type:
            qs = qs.filter(defect_type=defect_type)
        if date:
            qs = qs.filter(upload_time__date=date)
        if area_code:
            qs = qs.filter(area_code__icontains=area_code)
        if panel_code:
            qs = qs.filter(panel_code__icontains=panel_code)
        if batch_group:
            qs = qs.filter(batch_group=batch_group)

        # 默认显示今日数据
        if not any([detection_mode, defect_type, date, area_code, panel_code, batch_group]):
            qs = qs.filter(upload_time__date=timezone.now().date())

        return qs.order_by('-upload_time')


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsPlantOp])
def single_detection(request):
    """单图检测接口"""
    serializer = SingleDetectionRequestSerializer(data=request.data)
    if serializer.is_valid():
        try:
            with transaction.atomic():
                # 读取上传的图片数据
                image_file = serializer.validated_data['image']
                image_data = image_file.read()

                # 创建检测记录，直接保存图片数据到数据库
                record = DetectionRecord.objects.create(
                    detection_mode='single',
                    user=request.user,
                    plant_id=serializer.validated_data['plant'],
                    area_code=serializer.validated_data['area_code'],
                    panel_code=serializer.validated_data['panel_code'],
                    original_image_data=image_data,
                    original_image_format='jpg'  # 根据实际格式设置
                )

            # 异步处理检测
            process_single_detection.delay(record.id)

            return Response({
                'success': True,
                'message': '图片已上传，开始检测...',
                'record_id': record.id,
                'detection_mode': 'single'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'success': False,
                'message': f'上传失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return Response({
        'success': False,
        'message': '参数错误',
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsPlantOp])
def batch_detection(request):
    """批量检测接口"""
    serializer = BatchDetectionRequestSerializer(data=request.data)
    if serializer.is_valid():
        images = serializer.validated_data['images']

        if len(images) == 0:
            return Response({
                'success': False,
                'message': '请至少上传一张图片'
            }, status=status.HTTP_400_BAD_REQUEST)

        if len(images) > 100:
            return Response({
                'success': False,
                'message': '单次上传图片数量不能超过100张'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                # 生成批次组ID
                batch_group = f"BATCH_{uuid.uuid4().hex[:8].upper()}"

                # 创建检测记录
                records = []
                for image in images:
                    record = DetectionRecord(
                        detection_mode='batch',
                        user=request.user,
                        plant_id=serializer.validated_data['plant'],
                        area_code=serializer.validated_data['area_code'],
                        panel_code=serializer.validated_data['panel_code'],
                        original_image_data=image.read(),
                        original_image_format='jpg',
                        batch_group=batch_group
                    )
                    records.append(record)

                DetectionRecord.objects.bulk_create(records)

            # 异步处理批量检测
            process_batch_images.delay(batch_group)

            # 确保导入并调用Celery自动启动
            from .celery_manager import auto_start_celery_if_needed
            start_result = auto_start_celery_if_needed()

            print(f"🎯 Celery启动结果: {start_result}")

            return Response({
                'success': True,
                'message': f'批量上传成功，共{len(images)}张图片，开始检测...',
                'batch_group': batch_group,
                'image_count': len(images),
                'detection_mode': 'batch',
                'celery_started': start_result
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"批量检测创建记录失败: {str(e)}")
            return Response({
                'success': False,
                'message': f'批量上传失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return Response({
        'success': False,
        'message': '参数错误',
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsPlantOp])
def detection_stats(request):
    """检测统计"""
    today = timezone.now().date()
    user_records = filter_by_user(request.user, DetectionRecord.objects.filter(upload_time__date=today))

    total = user_records.count()
    single_count = user_records.filter(detection_mode='single').count()
    batch_count = user_records.filter(detection_mode='batch').count()

    # 缺陷统计
    defect_stats = {}
    for defect_type, _ in DetectionRecord.DEFECT_TYPES:
        count = user_records.filter(defect_type=defect_type).count()
        if count > 0:
            defect_stats[defect_type] = count

    # 批次组统计
    batch_groups = user_records.filter(detection_mode='batch').values('batch_group').distinct().count()

    return Response({
        'date': today,
        'total_detections': total,
        'single_detections': single_count,
        'batch_detections': batch_count,
        'batch_groups': batch_groups,
        'defect_stats': defect_stats
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsPlantOp])
def batch_progress(request, batch_group):
    """批量检测进度"""
    records = filter_by_user(request.user, DetectionRecord.objects.filter(batch_group=batch_group))

    total = records.count()
    completed = records.exclude(defect_type__isnull=True).count()
    processing = total - completed

    progress = round(completed / total * 100, 2) if total > 0 else 0

    return Response({
        'batch_group': batch_group,
        'total_images': total,
        'completed_images': completed,
        'processing_images': processing,
        'progress': progress
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsPlantOp])
def cached_detection_list(request):
    """检测记录列表"""
    try:
        from .serializers import DetectionRecordSerializer
        from .models import DetectionRecord
        from auser.filters import filter_by_user

        page_size = int(request.query_params.get('page_size', 20))
        page = int(request.query_params.get('page', 1))

        qs = filter_by_user(request.user, DetectionRecord.objects.all())

        # 应用过滤条件
        detection_mode = request.query_params.get('detection_mode')
        defect_type = request.query_params.get('defect_type')
        plant = request.query_params.get('plant')
        q = request.query_params.get('q')

        if detection_mode:
            qs = qs.filter(detection_mode=detection_mode)
        if defect_type:
            qs = qs.filter(defect_type=defect_type)
        if plant:
            qs = qs.filter(plant_id=plant)
        if q:
            qs = qs.filter(
                models.Q(area_code__icontains=q) |
                models.Q(panel_code__icontains=q) |
                models.Q(batch_group__icontains=q)
            )

        # 正常的数据库分页
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)

        serializer = DetectionRecordSerializer(page_obj, many=True)

        return Response({
            'success': True,
            'data': serializer.data,
            'pagination': {
                'total': paginator.count,
                'page': page,
                'page_size': page_size,
                'total_pages': paginator.num_pages,
                'has_next': page_obj.has_next(),
                'has_prev': page_obj.has_previous(),
            }
        })

    except Exception as e:
        return Response({
            'success': False,
            'message': f'查询失败: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)