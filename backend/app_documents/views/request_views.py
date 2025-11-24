from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework.parsers import MultiPartParser, FormParser  

from app_documents.serializers import RequestDetailSerializer, RequestCreateSerializer
from app_documents.models import Request
from app_documents.services.request_service import RequestProcessService

from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
 
class RequestCreateView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Создание запроса на обработку",
        description="Загрузка списка файлов (PDF) для OCR обработки.",
        request={
            'multipart/form-data': {
                'type': 'object',
                'properties': {
                    'files_list': {
                        'type': 'array',           
                        'items': {
                            'type': 'string',
                            'format': 'binary'     
                        }
                    }
                }
            }
        },
        responses={
            202: OpenApiResponse(description="Запрос принят в обработку"),
            400: OpenApiResponse(description="Ошибка валидации или пустой список")
        }
    )
    
    def post(self, request):
        request_service= RequestProcessService() 
        files_list = request.FILES.getlist('files_list')
        
        if not files_list:
            return Response({"error":f"Error: файлы не были добавлены! 'files_list': None"}) 
        data_to_serialize = {
            'files_list': files_list
        }
        serializer = RequestCreateSerializer(data=data_to_serialize)
        if serializer.is_valid():
            
            processing_request = request_service.create_processing_request(files_list=files_list)
            if not processing_request:
                return Response({"request_id":processing_request}, status=status.HTTP_400_BAD_REQUEST)
                
            return Response({"request_id":processing_request}, status=status.HTTP_202_ACCEPTED)
      
        return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

class RequestDetailView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    
    @extend_schema(
        summary="Получение статуса и результатов",
        description="Возвращает детальную информацию по запросу.",
        parameters=[
            OpenApiParameter(
                name='request_id', 
                description='UUID запроса', 
                required=True, 
                location=OpenApiParameter.PATH,
                type=OpenApiTypes.UUID
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=RequestDetailSerializer,
                description="Успешный ответ",
                examples=[
                    OpenApiExample(
                        name="Пример (В обработке)",
                        summary="Статус PENDING",
                        description="Пример ответа, когда OCR еще не завершен.",
                        value={
                            "id": "ceaf3ee3-3bdd-43dc-8c61-d4e14c498bb0",
                            "user": "null",
                            "status": "COMPLETED",
                            "created_at": "2025-11-21T13:18:30.667414Z",
                            "tasks": [
                                {
                                    "id": "aff7fe90-2279-4a86-b5a3-07001b67c7e0",
                                    "document_name": "2.pdf",
                                    "document_type": {
                                        "id": "4a144393-1554-4716-ae47-e045e84dda96",
                                        "name": "Invoice",
                                        "code": "1404"
                                    },
                                    "status": "COMPLETED",
                                    "file_url": "/media/documents/unclassified/10e48dcb-5dbf-414f-83e1-752afd0dee2b_2.pdf",
                                    "ocr_result": {
                                        "raw_text": "This is a test PDF document for Fallback OCR\n\nIf Marker API fails, Tesseract should read this.",
                                        "fields": [
                                            {
                                                "name": "quentity",
                                                "value": "1"
                                            },
                                            {
                                                "name": "name",
                                                "value": "INV-0938th"
                                            }
                                        ]
                                    }
                                },
                            ]
                        }
                    )
                ]
            ),
            404: OpenApiResponse(description="Запрос не найден"),
        }
    )

    
    def get(self, request, request_id, *args, **kwargs):
        try:
            processing_request = Request.objects.prefetch_related(
                'tasks__document',
                'tasks__ocr_result__fields__document_field'
            ).get(
                pk=request_id, 
                
            )
        except Exception as e:
            return Response({"error": "Запрос не найден."}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = RequestDetailSerializer(processing_request, context={'request': request})
        
        return Response(serializer.data)