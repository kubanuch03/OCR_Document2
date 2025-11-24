from rest_framework import serializers

from app_documents.models import (
    OcrResultField, OcrResult, Task, 
    Request, Document, DocumentType
    )



class RequestCreateSerializer(serializers.Serializer):
    files_list = serializers.ListField(
        child=serializers.FileField(),
        write_only=True
    )
     
        
        
class OcrResultFieldSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='document_field.name', read_only=True)

    class Meta:
        model = OcrResultField
        fields = ['name', 'value']
        
class OcrResultSerializer(serializers.ModelSerializer):
    fields = OcrResultFieldSerializer(many=True, read_only=True)
    
    class Meta:
        model = OcrResult
        fields = ['raw_text', 'fields']


class DocumentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentType
        fields = ['id', 'name', 'code']
        
class TaskSerializer(serializers.ModelSerializer):
    ocr_result = OcrResultSerializer(read_only=True)
    document_type = DocumentTypeSerializer(source='document.document_type', read_only=True)
    file_url = serializers.URLField(source='document.file_path.url', read_only=True)
    
    class Meta:
        model = Task
        fields = [
            'id', 
            'document_name', 
            'document_type',
            'status', 
            'file_url',  
            'ocr_result'  
        ]
        

class RequestDetailSerializer(serializers.ModelSerializer):
    tasks = TaskSerializer(many=True, read_only=True)
    
    class Meta:
        model = Request
        fields = ['id', 'user', 'status', 'created_at', 'tasks']
        