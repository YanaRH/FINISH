import csv
from django.http import HttpResponse
from django.contrib.auth.models import User
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import action
from rest_framework.generics import CreateAPIView
from drf_spectacular.utils import extend_schema
from django_filters.rest_framework import DjangoFilterBackend

from .models import Document
from .serializers import DocumentSerializer
from .serializers_auth import RegisterSerializer
from .services.document_processor import process_document_task
from .services.notification_service import send_admin_notification_task


# --- Регистрация ---
class RegisterView(CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = RegisterSerializer


# --- Документы ---
@extend_schema(tags=['Documents'])
class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    parser_classes = (MultiPartParser, FormParser)
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'title']

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Document.objects.all().order_by('-created_at')
        return Document.objects.filter(owner=user).order_by('-created_at')

    @extend_schema(
        request={
            'multipart/form-data': {
                'type': 'object',
                'properties': {
                    'title': {'type': 'string', 'description': 'Название документа'},
                    'file': {'type': 'string', 'format': 'binary', 'description': 'Файл'},
                }
            }
        }
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        document = serializer.save(owner=request.user)

        # Отправляем задачу на парсинг
        process_document_task.delay(document.id)
        # Отправляем задачу на уведомление админа (Задача 2 + 5)
        send_admin_notification_task.delay(document.id)

        document.refresh_from_db()
        return Response(self.get_serializer(document).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='export-csv')
    def export_csv(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="documents.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Название', 'Статус', 'Дата', 'Владелец'])

        queryset = self.filter_queryset(self.get_queryset())
        for doc in queryset:
            writer.writerow([doc.id, doc.title, doc.status, doc.created_at, doc.owner.username])
        return response