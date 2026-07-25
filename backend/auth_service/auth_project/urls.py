# Step 3: Django URL configuration — auth endpoints + admin
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # JWT auth endpoints: /api/auth/jwt/refresh/, etc.
    path('api/auth/', include('djoser.urls')),
    # Custom endpoints: register, profile, and JWT login (must come before djoser.urls.jwt)
    path('api/auth/', include('accounts.urls')),
    # Djoser JWT (jwt/create/ overridden by accounts.urls above)
    path('api/auth/', include('djoser.urls.jwt')),
]
