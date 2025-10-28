# visualization/urls.py
from django.urls import path
from . import views

app_name = 'visualization'

urlpatterns = [
    path('dashboard/', views.SmartDashboardView.as_view(), name='dashboard_api'),
    path('chart-data/', views.load_chart_data, name='chart_data_api'),
]