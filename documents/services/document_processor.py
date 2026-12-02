from celery import shared_task
from django.db import transaction
import pypdf
import docx
import logging

logger = logging.getLogger(__name__)

@shared_task
def process_document_task(document_id):
    # 👇 ВОТ ИСПРАВЛЕННЫЙ ИМПОРТ
    from documents.models import Document

    try:
        document = Document.objects.get(id=document_id)
        document.status = Document.Status.PROCESSING
        document.save(update_fields=['status'])

        text = ""
        file_path = document.file.path

        if file_path.endswith('.pdf'):
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() or ""
        elif file_path.endswith('.docx'):
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                text += para.text + "\n"
        else:
            text = "Формат файла не поддерживается для парсинга, но файл загружен."

        document.complete_processing(text)
        logger.info(f"Документ {document_id} обработан.")
    except Exception as e:
        logger.error(f"Ошибка обработки {document_id}: {e}")
        Document.objects.filter(id=document_id).update(status=Document.Status.FAILED)