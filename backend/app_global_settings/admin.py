from django.contrib import admin

from app_global_settings.models import GlobalSettings
from unfold.admin import ModelAdmin

@admin.register(GlobalSettings)
class GlobalSettingsAdmin(ModelAdmin):
    
    list_display = ('classify_document', )
    search_fields = ('classify_document', )