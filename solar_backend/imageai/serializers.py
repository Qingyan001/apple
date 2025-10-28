from rest_framework import serializers
from .models import DetectionRecord


class DetectionRecordSerializer(serializers.ModelSerializer):
    original_image_url = serializers.SerializerMethodField()
    result_image_url = serializers.SerializerMethodField()
    defect_type_display = serializers.CharField(source='get_defect_type_display', read_only=True)
    detection_mode_display = serializers.CharField(source='get_detection_mode_display', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    plant_name = serializers.CharField(source='plant.name', read_only=True)

    class Meta:
        model = DetectionRecord
        fields = [
            'id', 'detection_mode', 'detection_mode_display', 'user', 'user_name',
            'plant', 'plant_name', 'area_code', 'panel_code', 'original_image',
            'original_image_url', 'result_image', 'result_image_url', 'defect_type',
            'defect_type_display', 'confidence', 'bbox_coordinates', 'upload_time',
            'detect_time', 'batch_group'
        ]
        read_only_fields = ('user', 'upload_time', 'detect_time', 'defect_type', 'confidence')

    def get_original_image_url(self, obj):
        if obj.original_image:
            return obj.original_image.url
        return None

    def get_result_image_url(self, obj):
        if obj.result_image:
            return obj.result_image.url
        return None


class SingleDetectionRequestSerializer(serializers.Serializer):
    """单图检测请求"""
    plant = serializers.IntegerField(required=True)
    area_code = serializers.CharField(required=True, max_length=20)
    panel_code = serializers.CharField(required=True, max_length=30)
    image = serializers.ImageField(required=True)

class BatchDetectionRequestSerializer(serializers.Serializer):
    """批量检测请求"""
    plant = serializers.IntegerField(required=True)
    area_code = serializers.CharField(required=True, max_length=20)
    panel_code = serializers.CharField(required=True, max_length=30)
    images = serializers.ListField(
        child=serializers.ImageField(),
        required=True
    )