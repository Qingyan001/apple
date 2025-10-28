import os
import uuid
import cv2
import numpy as np
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """图片处理工具类"""

    @staticmethod
    def validate_image_format(image_file):
        """验证图片格式"""
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
        ext = os.path.splitext(image_file.name)[1].lower()
        return ext in allowed_extensions

    @staticmethod
    def validate_image_size(image_file, max_size_mb=10):
        """验证图片大小"""
        return image_file.size <= max_size_mb * 1024 * 1024

    @staticmethod
    def resize_image(image_path, max_width=1920, max_height=1080):
        """调整图片尺寸"""
        img = cv2.imread(image_path)
        if img is None:
            return None

        height, width = img.shape[:2]

        if width <= max_width and height <= max_height:
            return img

        scale = min(max_width / width, max_height / height)
        new_width = int(width * scale)
        new_height = int(height * scale)

        resized_img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
        return resized_img

    @staticmethod
    def generate_unique_filename(original_filename):
        """生成唯一文件名"""
        ext = os.path.splitext(original_filename)[1].lower()
        unique_id = uuid.uuid4().hex[:8]
        return f"{unique_id}{ext}"


class DetectionResultParser:
    """检测结果解析工具类"""

    @staticmethod
    def parse_yolo_results(results):
        """解析YOLO检测结果（适配 Ultralytics >= 8.3）"""
        if not results or len(results) == 0:
            return {
                'detections': [],
                'result_image': None,
                'image_size': {}
            }

        result = results[0]  # 取第一张图
        detections = []

        # 遍历每个框
        if result.boxes is not None:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = box.conf[0].item()
                cls = int(box.cls[0].item())
                name = result.names[cls]

                detections.append({
                    'class': name,
                    'confidence': conf,
                    'bbox': {
                        'x1': int(x1),
                        'y1': int(y1),
                        'x2': int(x2),
                        'y2': int(y2)
                    }
                })

        # 获取带标注的结果图片（RGB）
        result_image = result.plot()

        return {
            'detections': detections,
            'result_image': result_image,
            'image_size': {
                'width': result.orig_shape[1],
                'height': result.orig_shape[0]
            }
        }

    @staticmethod
    def get_main_defect(detections):
        """获取主要缺陷（置信度最高的）"""
        if not detections:
            return None
        return max(detections, key=lambda x: x['confidence'])

    @staticmethod
    def format_confidence(confidence):
        """格式化置信度显示"""
        return f"{confidence * 100:.2f}%" if confidence else "0%"


class BatchProcessor:
    """批量处理工具类"""

    @staticmethod
    def create_task_id(task_type='single'):
        """生成任务ID"""
        prefix = 'SINGLE' if task_type == 'single' else 'BATCH'
        return f"{prefix}_{uuid.uuid4().hex[:8].upper()}"

    @staticmethod
    def calculate_progress(processed, total):
        """计算进度"""
        if total == 0:
            return 0
        return round(processed / total * 100, 1)


class ReportGenerator:
    """报告生成工具类"""

    @staticmethod
    def generate_detection_summary(detections):
        """生成检测摘要报告"""
        total = len(detections)
        defect_stats = {}
        status_stats = {}

        for detection in detections:
            # 缺陷类型统计
            defect_type = detection.defect_type or 'unknown'
            defect_stats[defect_type] = defect_stats.get(defect_type, 0) + 1

            # 状态统计
            status_stats[detection.status] = status_stats.get(detection.status, 0) + 1

        return {
            'total_count': total,
            'defect_stats': defect_stats,
            'status_stats': status_stats,
            'defect_rate': (total - defect_stats.get('Clean', 0)) / total * 100 if total > 0 else 0
        }


class ModelManager:
    """模型管理工具类"""

    @staticmethod
    def check_model_exists():
        """检查模型文件是否存在"""
        model_path = settings.YOLO_WEIGHT_PATH
        return os.path.exists(model_path)

    @staticmethod
    def get_model_info():
        """获取模型信息"""
        model_path = settings.YOLO_WEIGHT_PATH
        if not os.path.exists(model_path):
            return {
                'exists': False,
                'path': str(model_path),
                'size': 0,
                'modified_time': None
            }

        stat = os.stat(model_path)
        return {
            'exists': True,
            'path': str(model_path),
            'size': stat.st_size,
            'modified_time': timezone.datetime.fromtimestamp(stat.st_mtime),
            'size_mb': round(stat.st_size / (1024 * 1024), 2)
        }