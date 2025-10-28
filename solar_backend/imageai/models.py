from django.db import models
from django.conf import settings
import base64


class DetectionRecord(models.Model):
    """检测记录"""
    DETECTION_MODES = [
        ('single', '单图检测'),
        ('batch', '批量检测'),
    ]

    DEFECT_TYPES = [
        ('Bird-drop', '鸟粪'),
        ('Clean', '正常'),
        ('Dusty', '灰尘覆盖'),
        ('Electrical-damage', '电气损坏'),
        ('Physical-Damage', '物理损坏'),
        ('Snow-Covered', '积雪覆盖'),
    ]

    # 检测信息
    detection_mode = models.CharField('检测模式', max_length=10, choices=DETECTION_MODES)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='检测人员')
    plant = models.ForeignKey('plant.Plant', on_delete=models.CASCADE, verbose_name='所属电站')
    area_code = models.CharField('区域编号', max_length=20)
    panel_code = models.CharField('组件编号', max_length=30)

    # 图片信息 - 真正保存到数据库
    original_image_data = models.BinaryField('原始图片数据', null=True, blank=True)
    original_image_format = models.CharField('图片格式', max_length=10, default='jpg')
    result_image_data = models.BinaryField('检测结果图片数据', null=True, blank=True)
    result_image_format = models.CharField('结果图片格式', max_length=10, default='jpg')

    # 检测结果
    defect_type = models.CharField('缺陷类型', max_length=20, choices=DEFECT_TYPES, null=True, blank=True)
    confidence = models.DecimalField('置信度', max_digits=5, decimal_places=4, null=True, blank=True)
    bbox_coordinates = models.JSONField('缺陷位置坐标', null=True, blank=True)

    # 时间信息
    upload_time = models.DateTimeField('上传时间', auto_now_add=True)
    detect_time = models.DateTimeField('检测完成时间', null=True, blank=True)

    # 批量检测相关
    batch_group = models.CharField('批次组', max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'imageai_detection_record'
        verbose_name = '检测记录'
        verbose_name_plural = '检测记录'
        ordering = ['-upload_time']
        indexes = [
            models.Index(fields=['user', 'upload_time']),
            models.Index(fields=['detection_mode']),
            models.Index(fields=['defect_type']),
            models.Index(fields=['plant', 'area_code']),
            models.Index(fields=['batch_group']),
        ]

    def __str__(self):
        return f"{self.area_code}-{self.panel_code}-{self.defect_type or '待检测'}"

    def get_original_image_base64(self):
        """获取原始图片的base64编码，用于前端显示"""
        if self.original_image_data:
            base64_data = base64.b64encode(self.original_image_data).decode('utf-8')
            return f"data:image/{self.original_image_format};base64,{base64_data}"
        return None

    def get_result_image_base64(self):
        """获取结果图片的base64编码，用于前端显示"""
        if self.result_image_data:
            base64_data = base64.b64encode(self.result_image_data).decode('utf-8')
            return f"data:image/{self.result_image_format};base64,{base64_data}"
        return None

    def get_status(self):
        """获取检测状态"""
        if self.defect_type:
            return '已完成'
        elif self.detect_time:
            return '检测中'
        else:
            return '待检测'

    def get_defect_info(self):
        """获取缺陷信息"""
        if self.defect_type and self.defect_type != 'Clean':
            return f"{self.get_defect_type_display()} (置信度: {float(self.confidence) * 100:.1f}%)"
        elif self.defect_type == 'Clean':
            return "正常"
        else:
            return "待检测"