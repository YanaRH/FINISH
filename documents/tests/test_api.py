import pytest
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from documents.models import Document

User = get_user_model()


@pytest.mark.django_db
class TestDocumentAPI:
    def setup_method(self):
        """Настройка перед каждым тестом: создаем клиента и авторизуем пользователя."""
        self.client = APIClient()
        self.url = '/api/v1/documents/'
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.client.force_authenticate(user=self.user)

    def test_register_user(self):
        """Тест регистрации нового пользователя."""
        client = APIClient()
        payload = {
            'username': 'newuser',
            'password': 'newpassword123',
            'email': 'test@test.com'
        }
        response = client.post('/api/v1/register/', payload)

        assert response.status_code == 201
        assert User.objects.filter(username='newuser').exists()

    # Мокаем Celery, чтобы тест не пытался подключиться к Redis
    @patch('documents.views.send_admin_notification_task.delay')
    @patch('documents.views.process_document_task.delay')
    def test_upload_document_success(self, mock_process, mock_email):
        """Тест успешной загрузки документа."""
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")
        payload = {'title': 'Мой тестовый документ', 'file': file}

        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 201
        assert Document.objects.count() == 1

        doc = Document.objects.first()
        assert doc.owner == self.user
        # Так как мы замокали Celery, статус останется PENDING (задача не выполнилась)
        assert doc.status == Document.Status.PENDING

        # Проверяем, что задачи в Celery были вызваны
        mock_process.assert_called_once_with(doc.id)
        mock_email.assert_called_once_with(doc.id)

    def test_upload_large_file(self):
        """Тест валидации размера файла (более 10MB)."""
        large_file = SimpleUploadedFile("large.txt", b"0" * (11 * 1024 * 1024))
        payload = {'title': 'Большой файл', 'file': large_file}

        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 400
        assert 'file' in response.data

    def test_title_regex_validation(self):
        """Тест валидации названия с помощью регулярных выражений."""
        file = SimpleUploadedFile("test.txt", b"Hello")
        payload = {'title': 'Название с плохими символами !@#$', 'file': file}

        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 400
        assert 'title' in response.data

    def test_filter_by_status(self):
        """Тест фильтрации документов по статусу."""
        file1 = SimpleUploadedFile("test1.txt", b"Hello")
        Document.objects.create(
            title="Doc 1",
            file=file1,
            owner=self.user,
            status=Document.Status.COMPLETED
        )

        response = self.client.get(self.url + '?status=COMPLETED')

        assert response.status_code == 200
        assert response.data['count'] == 1