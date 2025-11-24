from django.db import models
from app_users.models import User
import uuid
import os


 


class DocumentType(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, verbose_name="Название")
    description = models.TextField()
    code = models.CharField(max_length=50,default=1, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создание")
    def __str__(self):
        return f"{self.name}"
    
    class Meta:
        verbose_name = 'Тип Документа'
        verbose_name_plural = 'Типы Документов'
        

class DocumentField(models.Model):
    """
    Определение полей для каждого типа документа
    """
    name = models.CharField(max_length=255, verbose_name="Название")
    data_type = models.CharField(max_length=50, verbose_name="Тип Данных")
    document_type = models.ForeignKey(
        DocumentType, 
        on_delete=models.CASCADE, 
        related_name='fields'
    )
    parent = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='children'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создание")
    def __str__(self):
        return f"{self.document_type.name} -> {self.name}"
    
    class Meta:
        verbose_name = 'Поля Документа'
        verbose_name_plural = 'Поля Документа'


def get_document_upload_path(instance, filename):
    """
    Функция для динамического формирования пути сохранения файла.
    Результат: 'documents/unclassified/uuid_name_pdf.pdf' -> если тип неизвестен
               'documents/invoice/uuid_name_pdf.pdf'    -> если тип известен
    """
    if instance.document_type and instance.document_type.code:
        document_type_slug = instance.document_type.code.lower()
    else:
        document_type_slug = 'unclassified'
    
    _, file_extension = os.path.splitext(filename)
    base_filename = os.path.basename(filename)
    unique_filename = f"{uuid.uuid4()}_{base_filename}"
    
    return os.path.join(
        'documents', 
        document_type_slug, 
        unique_filename
    )
    

class Request(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'В обработке'
        COMPLETED = 'COMPLETED', 'Завершено'
        PARTIAL_FAILURE = 'PARTIAL_FAILURE', 'Частичная ошибка' 
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False) 
    user = models.ForeignKey(User, blank=True, null=True,on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
        

    
    def __str__(self):
        return f"{self.id}"

    class Meta:
        verbose_name = 'Запросы'
        verbose_name_plural = 'Запросы'
    
class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False) 
    
    document_type = models.ForeignKey(
        DocumentType,
        blank=True, null=True,
        on_delete=models.PROTECT
    )
    file_path = models.FileField(upload_to=get_document_upload_path)
    document_info = models.TextField(blank=True)
    request = models.ForeignKey(
        Request,
        blank=True, null=True,
        on_delete=models.CASCADE,
        related_name='documents' )
    uploaded_at = models.DateTimeField(auto_now=True)
    
    
    # def __str__(self):
    #     return f"{self.document_type.name}" if self.document_type.name else "-"

    class Meta:
        verbose_name = 'Документы'
        verbose_name_plural = 'Документы'
        
class Task(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'В очереди'
        PROCESSING = 'PROCESSING', 'В обработке'
        COMPLETED = 'COMPLETED', 'Завершено'
        FAILED = 'FAILED', 'Ошибка'
        
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    document_name = models.CharField(max_length=255, blank=True)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    request = models.ForeignKey(
        Request,
        on_delete=models.CASCADE,
        related_name='tasks'
    )
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='tasks'
    )
    
    def __str__(self):
        return f"OCR Result for Task {self.document_name}"
    
    class Meta:
        verbose_name = 'Задачи'
        verbose_name_plural = 'Задачи'

class OcrResult(models.Model):
    """
    Хранит общий результат OCR для одной задачи.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    raw_text = models.TextField(blank=True)  
    task = models.OneToOneField(
        Task, blank=True, null=True,
        on_delete=models.CASCADE,
        related_name='ocr_result'
    )
    def __str__(self):
        return f"OCR Result for Task {self.id}"
    
    class Meta:
        verbose_name = 'Результаты OCR'
        verbose_name_plural = 'Результаты OCR'
        
class OcrResultField(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    value = models.TextField()  
    ocr_result = models.ForeignKey(OcrResult, on_delete=models.CASCADE, related_name='fields')
    document_field = models.ForeignKey(DocumentField, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создание")
    class Meta:
        unique_together = ('ocr_result', 'document_field')
        verbose_name = 'Поля результатов OCR'
        verbose_name_plural = 'Поля результатов OCR'
        
    def __str__(self):
        return f"{self.document_field.name}: {self.value[:50]}"