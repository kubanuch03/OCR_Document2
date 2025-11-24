import logging
import os
import requests
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from celery import shared_task, Celery

from ai_service.ocr_service.mock_processor import extract_data_from_pdf_mock
from app_documents.models import (
    OcrResult, OcrResultField, Task, 
    DocumentField, DocumentType, Document,
    Request)


from django.db import transaction

# from core.env_config import (N8N_DOC_TYPE)

logger = logging.getLogger(__name__)



N8N_URL_DOC_TYPE = "http://192.168.10.222:5678/webhook/classify-document"
OCR_URL_DOC = 'http://192.168.158.39:8989/ocr/document/'

DIFY_URL_DOC = 'http://ai.brisklyminds.com/v1'
DIFY_API_KEY = 'app-OKyHOKoDis2iUoZnlxbnymlb'

DOC_TYPE = "Другое"
@shared_task
def hello_world(task_id):
    logger.debug("HELLOOO WORLD")





@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def classify_document_task(self, task_id, filename):
    logger.debug(f"[Классификация] Начало для задачи {task_id}")
    try:
        task = Task.objects.get(id=task_id)
        with task.document.file_path.open('rb') as f:
            files = {'file': (filename, f)}
            response = requests.post(N8N_URL_DOC_TYPE, files=files, timeout=80)
            response.raise_for_status()
            logger.debug(f"DEBUGG: {response.json}")
            return {'source': 'classifier', 'data': response.json()}
    except Exception as exc:
        logger.error(f"[Классификация] Ошибка для задачи {task_id}: {exc}", exc_info=True)
        raise self.retry(exc=exc)
    
    
@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def extract_ocr_data_task(self, task_id, filename):
    logger.debug(f"[OCR] Начало для задачи {task_id}")
    try:
        task = Task.objects.get(id=task_id)
        with task.document.file_path.open('rb') as f:
            files = {'file': (filename, f)}
            response = requests.post(OCR_URL_DOC, files=files, timeout=80)
            response.raise_for_status()
            raw_ocr_data = response.json()
            full_text = raw_ocr_data.get('data', '')
            logger.info("[OCR] Success")
            return {
                'task_id': str(task_id),
                'full_text': str(full_text)
            }
    except Exception as exc:
        logger.error(f"[OCR] Ошибка для задачи {task_id}: {exc}", exc_info=True)
        raise self.retry(exc=exc)

@shared_task
def dify_field_extraction(previous_result):
    if not previous_result:
        logger.error("[Dify] Ошибка: пришли пустые данные от OCR")
        return {'source': 'dify_extractor', 'data': {}, 'raw_text': ''}

    task_id = previous_result.get('task_id')
    ocr_result = previous_result.get('full_text', '') 
    
    logger.debug(f"[Dify] Начало для задачи {task_id}")
    print(f"DIFY STARTED FOR {task_id}")

    if not ocr_result:
        logger.warning(f"[Dify] Текст от OCR для задачи {task_id} пустой. Пропускаем.")
        return {'source': 'dify_extractor', 'data': {}, 'raw_text': ''}
    
    response_data = {
        'quentity': 1,
        'name': 'INV-0938th'
    }
    
    data = {
        'source': 'dify_extractor',
        'data': response_data,
        'raw_text': ocr_result 
    }
    logger.info("[Dify] Success")
    
    return data


@shared_task(bind=True)
def combine_and_save_results_task(self, results, task_id, request_id):
    """ФИНАЛ: Собирает результаты от n8n и Dify, сохраняет все в БД."""
    logger.info(f"[Сохранение] Начало для задачи {task_id}. Получены результаты от веток: {results}")
    
    task = None
    try:
        classification_data = None
        extraction_data = None
        raw_text_to_save = ""
        
        for result in results:  
            if isinstance(result, dict):
                if result.get('source') == 'classifier':
                    classification_data = result['data']
                elif result.get('source') == 'dify_extractor':
                    extraction_data = result['data']
                    raw_text_to_save = result.get('raw_text', '') 
                    

        if not classification_data or extraction_data is None:
            raise ValueError(f"Не все результаты были получены от предыдущих веток. Результаты: {results}")

        task = Task.objects.get(id=task_id)
        task.status = Task.Status.PROCESSING
        task.save()
        
        doc_type_name = classification_data.get('type', DOC_TYPE)
        if doc_type_name == 'Счет':
            doc_type_name = "Invoice"
        document_type = DocumentType.objects.filter(name__iexact=doc_type_name).first() or \
                        DocumentType.objects.get(name__iexact=DOC_TYPE)

        task.document.document_type = document_type
        task.document.save()

        ocr_result, created = OcrResult.objects.get_or_create(task=task)
        ocr_result.raw_text = raw_text_to_save 
        ocr_result.save()
        
        ocr_result, _ = OcrResult.objects.get_or_create(task=task)
        
        for field_name, field_value in extraction_data.items():
            try:
                document_field = DocumentField.objects.get(name__iexact=field_name, document_type=document_type)
                OcrResultField.objects.update_or_create(
                    ocr_result=ocr_result,
                    document_field=document_field,
                    defaults={'value': str(field_value)}
                )
            except DocumentField.DoesNotExist:
                logger.warning(f"[Сохранение] Поле '{field_name}' не найдено.")

        task.status = Task.Status.COMPLETED
        task.save()

        with transaction.atomic():
            request = Request.objects.select_for_update().get(id=request_id)
            if not request.tasks.filter(status__in=[Task.Status.PENDING, Task.Status.PROCESSING]).exists():
                request.status = Request.Status.COMPLETED
                request.save()
                logger.info(f"Все задачи для запроса {request_id} завершены.")
        logger.info("[Сохранение] Success")
        
        return f"Задача {task_id} успешно обработана."

    except Exception as e:
        logger.error(f"Критическая ошибка в 'combine_and_save' для задачи {task_id}: {e}", exc_info=True)
        if task:
            task.status = Task.Status.FAILED
            task.error_message = str(e)
            task.save()
        raise e
