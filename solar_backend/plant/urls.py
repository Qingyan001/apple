from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PlantViewSet, PanelViewSet

router = DefaultRouter()
router.register(r'plants', PlantViewSet, basename='plant')
router.register(r'panels', PanelViewSet, basename='panel')

urlpatterns = [
    path('', include(router.urls)),
]