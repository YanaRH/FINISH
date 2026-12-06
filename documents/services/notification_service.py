from celery import shared_task
from django.core.mail import send_mail
from django.contrib.auth import get_user_model
from documents.models import Document

User = get_user_model()


@shared_task
def send_admin_notification_task(document_id):
    """Задача 2: Уведомление админа о новом документе (через Celery)"""
    try:
        doc = Document.objects.get(id=document_id)
        admins = User.objects.filter(is_staff=True)
        admin_emails = [admin.email for admin in admins if admin.email]

        if admin_emails:
            subject = f"Новый документ на проверку: {doc.title}"
            message = f"Пользователь {doc.owner.username} загрузил новый документ '{doc.title}'.\nПерейдите в админку для проверки."
            send_mail(subject, message, 'noreply@document-service.com', admin_emails)
    except Exception as e:
        print(f"Ошибка отправки email админу: {e}")


@shared_task
def send_user_status_task(document_id, new_status):
    """Задача 4: Уведомление пользователя о смене статуса документа (через Celery)"""
    try:
        doc = Document.objects.get(id=document_id)
        if not doc.owner.email:
            return

        status_text = "ПОДТВЕРЖДЕН" if new_status == 'APPROVED' else "ОТКЛОНЕН"
        subject = f"Статус документа изменен: {doc.title}"
        message = f"Ваш документ '{doc.title}' был {status_text} администратором."

        send_mail(subject, message, 'noreply@document-service.com', [doc.owner.email])
    except Exception as e:
        print(f"Ошибка отправки email юзеру: {e}")