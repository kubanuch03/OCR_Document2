from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline, StackedInline

from .models import (
    Document, DocumentField, DocumentType, 
    OcrResult, OcrResultField, Request, Task
)



class DocumentInline(TabularInline):
    model = Document
    
    fields = ('get_document_id_link', 'document_type', 'view_document_link', 'file_path')
    readonly_fields = fields
    extra = 0
    can_delete = False
    verbose_name_plural = 'Документы в этом запросе'

    def has_add_permission(self, request, obj=None):
        return False

    def view_document_link(self, obj):
        if obj.pk:
            url = reverse('admin:app_documents_document_change', args=[obj.pk])
            return format_html('<a href="{}">Просмотреть документ и результаты</a>', url)
        return "N/A"
    view_document_link.short_description = "Ссылка"
    
    @admin.display(description="ID Документа")  
    def get_document_id_link(self, obj):
        """
        Возвращает кликабельную ссылку на страницу этого документа.
        obj - это экземпляр Document.
        """
        if obj.id:
            url = reverse('admin:app_documents_document_change', args=[obj.id])
            return format_html('<a href="{}">{}</a>', url, obj.id)
        return "-"
    get_document_id_link.short_description = "ID типа документа"

class OcrResultInline(StackedInline):
    model = OcrResult
    extra = 0
    can_delete = False
    readonly_fields = ('view_results_link',)
    fields = ('view_results_link',)
    verbose_name_plural = 'Результаты распознавания'

    def has_add_permission(self, request, obj=None):
        return False
    
    def view_results_link(self, obj):
        if obj.pk:
            url = reverse('admin:app_documents_ocrresult_change', args=[obj.pk])
            return format_html('<a href="{}" target="_blank">Посмотреть детальные результаты</a>', url)
        return "Результаты еще не созданы"
    view_results_link.short_description = "Детальные результаты"



class OcrResultFieldInline(TabularInline):
    model = OcrResultField
    fields = ('document_field', 'value')
    readonly_fields = fields
    extra = 0
    can_delete = False
    verbose_name_plural = 'Распознанные поля'

    def has_add_permission(self, request, obj=None):
        return False



class DocumentFieldInline(TabularInline):
    model = DocumentField
    fields = ('name', 'data_type', 'parent',)
    verbose_name = "Поле документа"
    verbose_name_plural = "Поля документа"




@admin.register(Request)
class RequestAdmin(ModelAdmin):
    list_display = ('user', 'status', 'created_at')
    search_fields = ('user__username', )
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
    inlines = [DocumentInline]

@admin.register(Document)
class DocumentAdmin(ModelAdmin):
    list_display = ['document_type', 'request', 'get_task_status']
    readonly_fields = [
        'request',
        'document_type',
        'file_path',
        'get_task_status',
        'get_task_error_message',
    ]
    search_fields = ['document_type__name', 'request__id']
    ordering = ("-request__created_at",)

    @admin.display(description="Статус задачи")
    def get_task_status(self, obj):
        task = obj.tasks.first()
        return task.get_status_display() if task else "Нет задачи"
    
    @admin.display(description="Сообщение об ошибке")
    def get_task_error_message(self, obj):
        task = obj.tasks.first()
        return task.error_message if task and task.error_message else '-'

@admin.register(Task)
class TaskAdmin(ModelAdmin):
    list_display = ('status', 'document_name', 'error_message', 'created_at', 'updated_at')
    search_fields = ('document_name', )
    readonly_fields = ('created_at', 'updated_at', 'document', 'request')
    ordering = ('-created_at',)
    
    inlines = [OcrResultInline]

@admin.register(OcrResult)
class OcrResultAdmin(ModelAdmin):
    list_display =  ['task']
    readonly_fields = ('task', 'raw_text')
    
    inlines = [OcrResultFieldInline]

@admin.register(DocumentType)
class DocumentTypeAdmin(ModelAdmin):
    list_display = ('name', 'code', 'description')
    search_fields = ('name', 'code')
    inlines = [DocumentFieldInline]

@admin.register(DocumentField)
class DocumentFieldAdmin(ModelAdmin):
    list_display = ('name', 'document_type', 'data_type', 'parent')
    list_filter = ('document_type', 'data_type')