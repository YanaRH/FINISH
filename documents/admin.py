from django.contrib import admin
from .models import Document
from .services.notification_service import send_user_status_task


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('title', 'owner__username')

    # Задача 3: Быстрые действия (Actions)
    actions = ['approve_documents', 'reject_documents']

    @admin.action(description='Подтвердить выбранные документы')
    def approve_documents(self, request, queryset):
        updated = queryset.update(status=Document.Status.APPROVED)
        for doc in queryset:
            # Задача 4 + 5: Уведомление юзера в фоне (Celery)
            send_user_status_task.delay(doc.id, Document.Status.APPROVED)
        self.message_user(request, f"Успешно подтверждено документов: {updated}")

    @admin.action(description='Отклонить выбранные документы')
    def reject_documents(self, request, queryset):
        updated = queryset.update(status=Document.Status.REJECTED)
        for doc in queryset:
            send_user_status_task.delay(doc.id, Document.Status.REJECTED)
        self.message_user(request, f"Успешно отклонено документов: {updated}")