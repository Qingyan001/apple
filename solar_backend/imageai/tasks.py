import os
import tempfile
import cv2
import numpy as np
from celery import shared_task
from django.utils import timezone
from .models import DetectionRecord
from .utils import DetectionResultParser
import logging

logger = logging.getLogger(__name__)


@shared_task
def run_yolo_detection(image_path):
    """运行YOLO检测任务"""
    try:
        from ultralytics import YOLO
        from django.conf import settings

        # 加载模型
        model = YOLO(settings.YOLO_WEIGHT_PATH)

        # 执行检测
        results = model(image_path)

        # 解析结果
        return DetectionResultParser.parse_yolo_results(results[0])

    except Exception as e:
        logger.error(f"YOLO检测失败: {e}")
        return {
            'detections': [],
            'result_image': None,
            'image_size': {}
        }


@shared_task
def process_single_detection(record_id):
    """处理单张图片检测"""
    try:
        record = DetectionRecord.objects.get(id=record_id)

        # 创建临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
            tmp.write(record.original_image_data)
            tmp_path = tmp.name

        try:
            # 执行检测
            res = run_yolo_detection(tmp_path)

            # 更新检测结果
            if res['detections']:
                main_detection = DetectionResultParser.get_main_defect(res['detections'])
                record.defect_type = main_detection['class']
                record.confidence = main_detection['confidence']
            else:
                record.defect_type = 'Clean'
                record.confidence = 1.0

            record.bbox_coordinates = {
                'detections': res['detections'],
                'image_size': res['image_size']
            }
            record.detect_time = timezone.now()

            # 保存结果图片
            if res['result_image'] is not None:
                success, enc = cv2.imencode('.jpg', res['result_image'])
                if success:
                    record.result_image_data = enc.tobytes()
                    record.result_image_format = 'jpg'

            record.save()
            logger.info(f"单图检测完成: {record_id}")

        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except Exception as e:
        logger.error(f"单图检测处理失败 {record_id}: {e}")


@shared_task
def process_batch_images(batch_group):
    """处理批量图片检测"""
    try:
        records = DetectionRecord.objects.filter(
            batch_group=batch_group,
            defect_type__isnull=True
        )

        total = records.count()
        logger.info(f"开始批量检测批次 {batch_group}, 共 {total} 张图片")

        for i, record in enumerate(records):
            try:
                # 创建临时文件
                with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
                    tmp.write(record.original_image_data)
                    tmp_path = tmp.name

                try:
                    # 执行检测
                    res = run_yolo_detection(tmp_path)

                    # 更新检测结果
                    if res['detections']:
                        main_detection = DetectionResultParser.get_main_defect(res['detections'])
                        record.defect_type = main_detection['class']
                        record.confidence = main_detection['confidence']
                    else:
                        record.defect_type = 'Clean'
                        record.confidence = 1.0

                    record.bbox_coordinates = {
                        'detections': res['detections'],
                        'image_size': res['image_size']
                    }
                    record.detect_time = timezone.now()

                    # 保存结果图片
                    if res['result_image'] is not None:
                        success, enc = cv2.imencode('.jpg', res['result_image'])
                        if success:
                            record.result_image_data = enc.tobytes()
                            record.result_image_format = 'jpg'

                    record.save()

                    # 记录进度
                    if (i + 1) % 10 == 0 or (i + 1) == total:
                        logger.info(f"批量检测进度 {batch_group}: {i + 1}/{total}")

                finally:
                    # 清理临时文件
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)

            except Exception as e:
                logger.error(f"批量检测处理失败 {record.id}: {e}")
                continue

        logger.info(f"批量检测完成: {batch_group}")

    except Exception as e:
        logger.error(f"批量检测任务失败 {batch_group}: {e}")