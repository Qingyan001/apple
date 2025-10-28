# visualization/serializers.py
from rest_framework import serializers

class PlantComparisonSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    capacity_mw = serializers.FloatField()
    panel_count = serializers.IntegerField()
    user_count = serializers.IntegerField()
    status_ok = serializers.IntegerField()
    status_warning = serializers.IntegerField()
    status_error = serializers.IntegerField()
    health_rate = serializers.FloatField()

class UserAnalysisSerializer(serializers.Serializer):
    role = serializers.CharField()
    count = serializers.IntegerField()
    percentage = serializers.FloatField()

class PanelStatusSerializer(serializers.Serializer):
    status = serializers.CharField()
    count = serializers.IntegerField()
    percentage = serializers.FloatField()

class PlantPanelSerializer(serializers.Serializer):
    plant_id = serializers.IntegerField()
    plant__name = serializers.CharField()
    total = serializers.IntegerField()
    ok = serializers.IntegerField()
    warning = serializers.IntegerField()
    error = serializers.IntegerField()