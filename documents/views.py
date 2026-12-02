import csv
from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from drf_spectacular.utils import extend_schema
from django_filters.rest_framework import DjangoFilterBackend

from .models import Document
from .serializers import DocumentSerializer
from .services.document_processor import process_document_task


@extend_schema(tags=['Documents'])
class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    parser_classes = (MultiPartParser, FormParser)
    permission_classes = [IsAuthenticated]

    # Критерий Filter: Включаем фильтрацию по статусу и названию
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'title']

    def get_queryset(self):
        user = self.request.user
        # Критерий Permissions: Админ видит всё, юзер - только свои
        if user.is_staff:
            return Document.objects.all().order_by('-created_at')
        return Document.objects.filter(owner=user).order_by('-created_at')

    @extend_schema(
        request={
            'multipart/form-data': {
                'type': 'object',
                'properties': {
                    'title': {'type': 'string', 'description': 'Название документа'},
                    'file': {'type': 'string', 'format': 'binary', 'description': 'Файл для загрузки'},
                }
            }
        }
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        document = serializer.save(owner=request.user)
        process_document_task.delay(document.id)

        document.refresh_from_db()
        return Response(self.get_serializer(document).data, status=status.HTTP_201_CREATED)

    # Критерий CSV: Экспорт документов в файл
    @action(detail=False, methods=['get'], url_path='export-csv')
    def export_csv(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="documents.csv"'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Название', 'Статус', 'Дата создания', 'Владелец'])

        queryset = self.filter_queryset(self.get_queryset())
        for doc in queryset:
            writer.writerow([doc.id, doc.title, doc.status, doc.created_at, doc.owner.username])

        return response