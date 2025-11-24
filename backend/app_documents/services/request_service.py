import logging
import os
from app_documents.models import Request, Task, DocumentType, Document
from app_documents.tasks.task import (
    classify_document_task,
    extract_ocr_data_task,
    dify_field_extraction,
    combine_and_save_results_task
)

from django.db import transaction

from celery import group, chain, chord

logger = logging.getLogger(__name__)

class RequestProcessService:
    @transaction.atomic
    def create_processing_request(self, files_list):
        logger.debug("create_processing_request")
        if not files_list:
            return None

        try:
            request_obj = Request.objects.create()
            logger.debug(f"Request: {request_obj.id}")

            for pdf_file in files_list:
                doc = Document.objects.create(request=request_obj, file_path=pdf_file)
                task = Task.objects.create(
                    request=request_obj,
                    document=doc,
                    document_name=pdf_file.name
                )
                logger.debug(f"TASK: {task.id} для файла {pdf_file.name}")
                filename = os.path.basename(doc.file_path.name)

                classification_branch = classify_document_task.s(task_id=task.id, filename=filename)
                
                extraction_branch = chain(
                    extract_ocr_data_task.s(task_id=task.id, filename=filename),
                    dify_field_extraction.s() 
                )
                header_group = group(classification_branch, extraction_branch)
                logger.debug(f"Закончили Классификацию и OCR: {header_group}")
                
                callback_task = combine_and_save_results_task.s(task_id=task.id, request_id=request_obj.id)
                workflow_for_one_document = chord(header_group, callback_task)
                logger.debug(f"Закончили Сохранение: {workflow_for_one_document}")
                
                transaction.on_commit(lambda wf=workflow_for_one_document: wf.apply_async())

            logger.info(f"Запланирован запуск {len(files_list)} линейных воркфлоу для запроса {request_obj.id}")
            
            return request_obj.id
            
        except Exception as e:
            logger.error(f"Критическая ошибка при создании запроса: {e}", exc_info=True)
            return None