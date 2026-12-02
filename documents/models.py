import uuid
from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model

class Document(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'В ожидании'
        PROCESSING = 'PROCESSING', 'В обработке'
        COMPLETED = 'COMPLETED', 'Обработан'
        FAILED = 'FAILED', 'Ошибка'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, verbose_name="Название документа")
    file = models.FileField(upload_to='documents/%Y/%m/%d/', verbose_name="Файл")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Статус"

    )
    owner = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name="Владелец"
    )
    extracted_text = models.TextField(blank=True, null=True, verbose_name="Извлеченный текст")
    error_message = models.TextField(blank=True, null=True, verbose_name="Сообщение об ошибке")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    processed_at = models.DateTimeField(blank=True, null=True, verbose_name="Дата обработки")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Документ"
        verbose_name_plural = "Документы"

    def complete_processing(self, text: str):
        self.extracted_text = text
        self.status = self.Status.COMPLETED
        self.processed_at = timezone.now()
        self.save(update_fields=['extracted_text', 'status', 'processed_at'])

    def __str__(self):
        return f"{self.title} ({self.id})"