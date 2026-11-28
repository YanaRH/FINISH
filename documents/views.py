from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema
from .models import Document
from .serializers import DocumentSerializer
from .services.document_processor import DocumentProcessorService

@extend_schema(tags=['Documents'])
class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    parser_classes = (MultiPartParser, FormParser)

    # 👇 ВОТ ЭТА ЧАСТЬ ЗАСТАВИТ SWAGGER ПОКАЗАТЬ КНОПКУ ВЫБОРА ФАЙЛА 👇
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
        document = serializer.save()
        DocumentProcessorService.process(document)
        document.refresh_from_db()
        return Response(self.get_serializer(document).data, status=status.HTTP_201_CREATED)