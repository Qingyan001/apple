from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DetectionRecordViewSet, single_detection, batch_detection, detection_stats, batch_progress, \
    cached_detection_list

router = DefaultRouter()
router.register(r'records', DetectionRecordViewSet, basename='record')

urlpatterns = [
    path('', include(router.urls)),

    # 直接检测接口
    path('single-detection/', single_detection, name='single-detection'),
    path('batch-detection/', batch_detection, name='batch-detection'),

    # 统计和进度
    path('stats/', detection_stats, name='detection-stats'),
    path('batch-progress/<str:batch_group>/', batch_progress, name='batch-progress'),
    path('cached-list/', cached_detection_list, name='cached-detection-list'),
]