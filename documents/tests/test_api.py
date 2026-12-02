import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from documents.models import Document

User = get_user_model()


@pytest.mark.django_db
class TestDocumentAPI:
    def setup_method(self):
        self.client = APIClient()
        self.url = '/api/v1/documents/'
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.client.force_authenticate(user=self.user)

    def test_upload_document_success(self):
        file = SimpleUploadedFile("test.txt", b"Hello world", content_type="text/plain")
        payload = {'title': 'Мой тестовый документ', 'file': file}

        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 201
        assert Document.objects.count() == 1
        doc = Document.objects.first()
        assert doc.owner == self.user
        assert doc.status == Document.Status.COMPLETED

    def test_upload_large_file(self):
        large_file = SimpleUploadedFile("large.txt", b"0" * (11 * 1024 * 1024))
        payload = {'title': 'Большой файл', 'file': large_file}
        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 400
        assert 'file' in response.data

    def test_title_regex_validation(self):
        # Тестируем Regex: запрет недопустимых символов
        file = SimpleUploadedFile("test.txt", b"Hello")
        payload = {'title': 'Название с плохими символами !@#$', 'file': file}
        response = self.client.post(self.url, payload, format='multipart')

        assert response.status_code == 400
        assert 'title' in response.data

    def test_filter_by_status(self):
        # Тестируем Filter
        file1 = SimpleUploadedFile("test1.txt", b"Hello")
        Document.objects.create(title="Doc 1", file=file1, owner=self.user, status=Document.Status.COMPLETED)

        response = self.client.get(self.url + '?status=COMPLETED')
        assert response.status_code == 200
        assert response.data['count'] == 1

    def test_list_documents_only_own(self):
        other_user = User.objects.create_user(username='other', password='password')
        file1 = SimpleUploadedFile("mine.txt", b"mine")
        Document.objects.create(title="Мой", file=file1, owner=self.user)
        file2 = SimpleUploadedFile("theirs.txt", b"theirs")
        Document.objects.create(title="Чужой", file=file2, owner=other_user)

        response = self.client.get(self.url)
        assert response.status_code == 200
        assert response.data['count'] == 1
        assert response.data['results'][0]['title'] == 'Мой'