import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from documents.models import Document


@pytest.mark.django_db
class TestDocumentAPI:

    def setup_method(self):
        self.client = APIClient()
        self.url = '/api/v1/documents/'

    def test_upload_document_success(self):
        """Тест успешной загрузки и обработки документа"""
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")
        payload = {'title': 'Мой тестовый документ', 'file': file}

        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 201
        assert Document.objects.count() == 1

        doc = Document.objects.first()
        assert doc.status == Document.Status.COMPLETED
        assert "Успешно извлечен текст" in doc.extracted_text
        assert response.data['title'] == 'Мой тестовый документ'

    def test_upload_large_file(self):
        """Тест валидации размера файла (более 10MB)"""
        # Создаем фейковый файл размером 11 MB
        large_file = SimpleUploadedFile("large.txt", b"0" * (11 * 1024 * 1024))
        payload = {'title': 'Большой файл', 'file': large_file}

        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 400
        assert 'file' in response.data
        assert Document.objects.count() == 0

    def test_list_documents(self):
        """Тест получения списка документов"""
        # Создаем реальные файлы в памяти, чтобы API мог прочитать их размер
        file1 = SimpleUploadedFile("test1.txt", b"content1", content_type="text/plain")
        file2 = SimpleUploadedFile("test2.txt", b"content2", content_type="text/plain")

        Document.objects.create(title="Doc 1", file=file1)
        Document.objects.create(title="Doc 2", file=file2)

        response = self.client.get(self.url)

        assert response.status_code == 200
        assert response.data['count'] == 2