import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kinshasa_transport.settings')

app = Celery('kinshasa_transport')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
