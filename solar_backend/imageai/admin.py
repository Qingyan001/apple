# admin.py - 移除缓存版本
import os
import tempfile
from django.contrib import admin
from django.utils.html import format_html
from django.http import HttpResponseRedirect
from django.urls import path
from django.shortcuts import render
from django.contrib import messages
from .models import DetectionRecord
from .tasks import run_yolo_detection
import uuid
import cv2
import numpy as np
from django.core.files.base import ContentFile
from django.utils import timezone
import base64
from auser.permissions import IsPlantOp
import logging

logger = logging.getLogger(__name__)


class DetectionRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'detection_mode', 'user', 'plant', 'area_code', 'panel_code',
                    'defect_type', 'confidence_display', 'upload_time', 'batch_group', 'status_display')
    list_filter = ('detection_mode', 'defect_type', 'upload_time', 'plant')
    search_fields = ('area_code', 'panel_code', 'user__username', 'batch_group')
    readonly_fields = ('upload_time', 'detect_time', 'original_image_preview', 'result_image_preview',
                       'defect_info_display', 'bbox_info_display')

    # 设置每页显示数量
    list_per_page = 20

    # 定义字段显示顺序
    fieldsets = (
        ('基本信息', {
            'fields': ('detection_mode', 'user', 'plant', 'area_code', 'panel_code', 'batch_group')
        }),
        ('时间信息', {
            'fields': ('upload_time', 'detect_time')
        }),
        ('检测结果', {
            'fields': ('defect_type', 'confidence', 'defect_info_display', 'bbox_info_display')
        }),
        ('图片信息', {
            'fields': ('original_image_preview', 'result_image_preview')
        }),
    )

    change_list_template = 'admin/imageai/detectionrecord/change_list.html'

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('single-detection/', self.admin_site.admin_view(self.single_detection_view),
                 name='imageai_single_detection'),
            path('batch-detection/', self.admin_site.admin_view(self.batch_detection_view),
                 name='imageai_batch_detection'),
        ]
        return custom + urls

    def changelist_view(self, request, extra_context=None):
        """使用数据库查询的changelist_view"""
        extra_context = extra_context or {}
        has_detection_permission = IsPlantOp().has_permission(request, self)

        # 处理分页大小
        page_size = request.GET.get('page_size')
        if page_size and page_size.isdigit():
            page_size = int(page_size)
            if page_size > 200:
                page_size = 200
            self.list_per_page = page_size
            current_page_size = page_size
        else:
            current_page_size = self.list_per_page

        # 直接从数据库计算统计信息
        stats = self._calculate_stats_from_db(request)

        extra_context.update({
            'stats': stats,
            'page_size': current_page_size,
            'has_detection_permission': has_detection_permission,
        })

        return super().changelist_view(request, extra_context)

    def _calculate_stats_from_db(self, request):
        """从数据库计算统计信息"""
        qs = self.get_queryset(request)
        return {
            'result_count': qs.count(),
            'single_count': qs.filter(detection_mode='single').count(),
            'batch_count': qs.filter(detection_mode='batch').count(),
            'pending_count': qs.filter(defect_type__isnull=True).count(),
            'completed_count': qs.filter(defect_type__isnull=False).count(),
        }

    def get_queryset(self, request):
        from auser.filters import filter_by_user
        qs = super().get_queryset(request)
        qs = filter_by_user(request.user, qs)
        return qs.select_related('plant', 'user').defer(
            'original_image_data', 'result_image_data'
        )


    def single_detection_view(self, request):
        if not IsPlantOp().has_permission(request, self):
            messages.error(request, '您没有权限访问图片检测功能')
            return HttpResponseRedirect('../')
        if request.method == 'POST':
            try:
                plant_id = request.POST.get('plant')
                area = request.POST.get('area_code')
                panel = request.POST.get('panel_code')
                image = request.FILES.get('image')
                if not all([plant_id, area, panel, image]):
                    messages.error(request, '请填写所有必填字段')
                    return self.render_detection_form(request, 'single')
                image_data = image.read()
                record = DetectionRecord.objects.create(
                    detection_mode='single', user=request.user, plant_id=plant_id,
                    area_code=area, panel_code=panel,
                    original_image_data=image_data, original_image_format='jpg')
                # 同步检测
                with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
                    tmp.write(image_data)
                    tmp_path = tmp.name
                try:
                    res = run_yolo_detection(tmp_path)
                    if res['detections']:
                        main = max(res['detections'], key=lambda x: x['confidence'])
                        record.defect_type = main['class']
                        record.confidence = main['confidence']
                        record.bbox_coordinates = {'detections': res['detections'], 'image_size': res['image_size']}
                        info = f"{main['class']} (置信度: {main['confidence'] * 100:.1f}%)"
                    else:
                        record.defect_type = 'Clean'
                        record.confidence = 1.0
                        record.bbox_coordinates = {'detections': [], 'image_size': res['image_size']}
                        info = "正常"
                    record.detect_time = timezone.now()
                    if res['result_image'] is not None:
                        success, enc = cv2.imencode('.jpg', res['result_image'])
                        if success:
                            record.result_image_data = enc.tobytes()
                            record.result_image_format = 'jpg'
                    record.save()
                    messages.success(request,
                                     f'🎉 单图检测完成！\n📍 区域: {area} - 组件: {panel}\n🔍 检测结果: {info}\n⏰ 检测时间: {record.detect_time.strftime("%Y-%m-%d %H:%M:%S")}')
                    return HttpResponseRedirect(f'../{record.id}/change/')
                finally:
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)
            except Exception as e:
                messages.error(request, f'检测失败: {e}')
        return self.render_detection_form(request, 'single')

    def batch_detection_view(self, request):
        if not IsPlantOp().has_permission(request, self):
            messages.error(request, '您没有权限访问图片检测功能')
            return HttpResponseRedirect('../')
        if request.method == 'POST':
            try:
                plant_id = request.POST.get('plant')
                area = request.POST.get('area_code')
                panel = request.POST.get('panel_code')
                images = request.FILES.getlist('images')
                if not all([plant_id, area, panel]) or not images:
                    messages.error(request, '请填写所有必填字段并上传图片')
                    return self.render_detection_form(request, 'batch')
                if len(images) > 100:
                    messages.error(request, '单次上传不能超过100张图片')
                    return self.render_detection_form(request, 'batch')
                batch = f"BATCH_{uuid.uuid4().hex[:8].upper()}"
                objs = []
                for img in images:
                    data = img.read()
                    objs.append(DetectionRecord(
                        detection_mode='batch', user=request.user, plant_id=plant_id,
                        area_code=area, panel_code=panel,
                        original_image_data=data, original_image_format='jpg', batch_group=batch))
                DetectionRecord.objects.bulk_create(objs)

                from .tasks import process_batch_images
                process_batch_images.delay(batch)

                # 添加Celery自动启动
                from .celery_manager import auto_start_celery_if_needed
                start_result = auto_start_celery_if_needed()

                if start_result:
                    messages.success(request,
                                     f'📦 批量检测已提交！\n🏷️ 批次号: {batch}\n📷 图片数量: {len(images)}张\n⏳ 状态: 后台处理中...\n🚀 Celery已自动启动')
                else:
                    messages.success(request,
                                     f'📦 批量检测已提交！\n🏷️ 批次号: {batch}\n📷 图片数量: {len(images)}张\n⏳ 状态: 后台处理中...\n⚠️ Celery启动失败，请手动启动')

                return HttpResponseRedirect('../')
            except Exception as e:
                messages.error(request, f'批量检测提交失败: {e}')
        return self.render_detection_form(request, 'batch')

    def render_detection_form(self, request, mode):
        from plant.models import Plant
        return render(request, 'admin/imageai/detection_form.html', {
            'title': '单图检测' if mode == 'single' else '批量检测',
            'detection_mode': mode,
            'plants': Plant.objects.all(),
            'opts': self.model._meta,
            'has_detection_permission': IsPlantOp().has_permission(request, self),
        })

    def confidence_display(self, obj):
        if obj.confidence:
            return f"{float(obj.confidence) * 100:.1f}%"
        return "-"

    confidence_display.short_description = '置信度'

    def status_display(self, obj):
        if obj.defect_type:
            if obj.defect_type == 'Clean':
                return format_html('<span style="color: green; font-weight: bold;">✅ 正常</span>')
            else:
                return format_html('<span style="color: orange; font-weight: bold;">⚠️ {}</span>',
                                   obj.get_defect_type_display())
        elif obj.detect_time:
            return format_html('<span style="color: blue;">🔄 检测中</span>')
        else:
            return format_html('<span style="color: gray;">⏳ 待检测</span>')

    status_display.short_description = '状态'

    def original_image_preview(self, obj):
        """原始图片预览 - 从数据库BinaryField读取"""
        try:
            if obj.original_image_data:
                base64_data = base64.b64encode(obj.original_image_data).decode('utf-8')
                image_src = f"data:image/{obj.original_image_format};base64,{base64_data}"
                return format_html(
                    '<div style="margin-bottom: 20px;">'
                    '<h4>📷 原始图片</h4>'
                    '<img src="{}" style="max-width: 500px; max-height: 400px; border: 2px solid #ddd; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />'
                    '<p style="margin-top: 5px; color: #666;">图片格式: {}</p>'
                    '</div>',
                    image_src,
                    obj.original_image_format.upper()
                )
        except Exception as e:
            logger.error(f"原始图片预览错误: {e}")

        return format_html('<div style="color: #999;">暂无原始图片数据</div>')

    original_image_preview.short_description = '原始图片预览'

    def result_image_preview(self, obj):
        """结果图片预览 - 从数据库BinaryField读取"""
        try:
            if obj.result_image_data:
                base64_data = base64.b64encode(obj.result_image_data).decode('utf-8')
                image_src = f"data:image/{obj.result_image_format};base64,{base64_data}"
                return format_html(
                    '<div style="margin-bottom: 20px;">'
                    '<h4>🔍 检测结果图片</h4>'
                    '<img src="{}" style="max-width: 500px; max-height: 400px; border: 2px solid #4CAF50; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />'
                    '<p style="margin-top: 5px; color: #666;">检测结果可视化</p>'
                    '</div>',
                    image_src
                )
        except Exception as e:
            logger.error(f"结果图片预览错误: {e}")

        if obj.defect_type:
            return format_html('<div style="color: #999;">暂无结果图片数据（检测完成但未生成可视化结果）</div>')
        else:
            return format_html('<div style="color: #999;">待检测或检测中...</div>')

    result_image_preview.short_description = '结果图片预览'

    def defect_info_display(self, obj):
        """缺陷信息显示"""
        if obj.defect_type:
            if obj.defect_type == 'Clean':
                return format_html(
                    '<div style="background: #e8f5e8; padding: 15px; border-radius: 5px; border-left: 4px solid #4CAF50;">'
                    '<h4 style="margin: 0 0 10px 0; color: #2e7d32;">✅ 检测结果: 正常</h4>'
                    '<p style="margin: 0; color: #666;">置信度: <strong>{:.1f}%</strong></p>'
                    '</div>',
                    float(obj.confidence) * 100
                )
            else:
                return format_html(
                    '<div style="background: #fff3e0; padding: 15px; border-radius: 5px; border-left: 4px solid #ff9800;">'
                    '<h4 style="margin: 0 0 10px 0; color: #e65100;">⚠️ 检测结果: {}</h4>'
                    '<p style="margin: 0 0 5px 0; color: #666;">置信度: <strong>{:.1f}%</strong></p>'
                    '<p style="margin: 0; color: #666;">缺陷数量: <strong>{}</strong></p>'
                    '</div>',
                    obj.get_defect_type_display(),
                    float(obj.confidence) * 100,
                    len(obj.bbox_coordinates.get('detections', [])) if obj.bbox_coordinates else 0
                )
        else:
            return format_html(
                '<div style="background: #f5f5f5; padding: 15px; border-radius: 5px; border-left: 4px solid #9e9e9e;">'
                '<p style="margin: 0; color: #666;">⏳ 待检测或检测中...</p>'
                '</div>'
            )

    defect_info_display.short_description = '检测结果'

    def bbox_info_display(self, obj):
        """检测框信息显示"""
        if obj.bbox_coordinates and 'detections' in obj.bbox_coordinates:
            detections = obj.bbox_coordinates['detections']
            if detections:
                html = '<div style="max-height: 300px; overflow-y: auto;">'
                html += '<h4>📋 检测详情</h4>'
                for i, detection in enumerate(detections):
                    html += format_html(
                        '<div style="background: #f8f9fa; padding: 10px; margin-bottom: 8px; border-radius: 4px; border-left: 3px solid #2196F3;">'
                        '<strong>缺陷 #{}</strong><br>'
                        '类型: {}<br>'
                        '置信度: {:.1f}%<br>'
                        '位置: ({}, {}) - ({}, {})'
                        '</div>',
                        i + 1,
                        detection.get('class', '未知'),
                        detection.get('confidence', 0) * 100,
                        detection.get('bbox', {}).get('x1', 0),
                        detection.get('bbox', {}).get('y1', 0),
                        detection.get('bbox', {}).get('x2', 0),
                        detection.get('bbox', {}).get('y2', 0)
                    )
                html += '</div>'
                return format_html(html)

        return format_html(
            '<div style="color: #999; padding: 10px; background: #f5f5f5; border-radius: 4px;">'
            '无检测框信息'
            '</div>'
        )

    bbox_info_display.short_description = '缺陷位置详情'


admin.site.register(DetectionRecord, DetectionRecordAdmin)