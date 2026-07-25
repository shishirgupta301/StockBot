# Step 3: Account URLs — register, profile, and custom JWT login
from django.urls import path, re_path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    re_path(r'^jwt/create/?$', views.custom_token_create_view, name='jwt-create'),
]
