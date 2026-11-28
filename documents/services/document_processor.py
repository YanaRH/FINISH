import logging
from django.db import transaction
from documents.models import Document

logger = logging.getLogger(__name__)


class DocumentProcessorService:
    """
    Сервисный слой для обработки документов.
    Отвечает за извлечение текста и изменение статуса.
    """

    @staticmethod
    def process(document: Document) -> bool:
        """
        Имитация OCR/парсинга документа.
        В реальном проекте здесь был бы вызов Celery и библиотек (pytesseract, PyPDF2).
        """
        try:
            logger.info(f"Начало обработки документа {document.id}")

            with transaction.atomic():
                # 1. Статус "В обработке"
                document.status = Document.Status.PROCESSING
                document.save(update_fields=['status'])

                # 2. Имитация долгой работы (извлечение текста)
                # В реальности: text = extract_text(document.file.path)
                filename = document.file.name.split('/')[-1]
                extracted_text = f"Успешно извлечен текст из файла: {filename}.\nСодержимое: [ДАННЫЕ ИЗВЛЕЧЕНЫ]"

                # 3. Успешное завершение
                document.complete_processing(extracted_text)

            logger.info(f"Документ {document.id} успешно обработан")
            return True

        except Exception as e:
            logger.error(f"Ошибка при обработке документа {document.id}: {str(e)}")
            with transaction.atomic():
                document.status = Document.Status.FAILED
                document.save(update_fields=['status'])
            return False