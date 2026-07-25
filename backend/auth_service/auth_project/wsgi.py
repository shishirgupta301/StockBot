# Step 2: WSGI entry point for Django
"""WSGI config for auth_project project."""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auth_project.settings')
application = get_wsgi_application()
