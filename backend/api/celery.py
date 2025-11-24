from __future__ import absolute_import, unicode_literals
import os
from celery import Celery
from celery import shared_task
from django.core.cache import cache
from datetime import timedelta
from celery.schedules import crontab

from pathlib import Path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'api.settings')

app = Celery('config')

app.config_from_object('django.conf:settings', namespace='CELERY')
 
app.autodiscover_tasks()



@app.task(bind=True)
def debug_task(self):
    print(f'Request: ,{self.request!r}')
