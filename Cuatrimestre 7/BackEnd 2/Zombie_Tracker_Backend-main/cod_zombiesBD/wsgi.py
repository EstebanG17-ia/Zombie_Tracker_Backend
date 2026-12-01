import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cod_zombiesBD.settings')

application = get_wsgi_application()
