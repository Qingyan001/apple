from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='auth-login'),
    path('refresh/', views.refresh_view, name='auth-refresh'),
    path('register/', views.register_view, name='auth-register'),
    path('profile/', views.update_profile, name='auth-profile'),
    path('menu/', views.get_menu, name='auth-menu'),
    path('userinfo/', views.get_user_info, name='auth-userinfo'),
]