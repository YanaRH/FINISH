from rest_framework import serializers
from .models import Document

class DocumentSerializer(serializers.ModelSerializer):
    file_size = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            'id', 'title', 'file', 'file_size',
            'status', 'extracted_text', 'error_message',
            'created_at', 'processed_at'
        ]
        read_only_fields = [
            'id', 'status', 'extracted_text',
            'error_message', 'created_at', 'processed_at'
        ]

    def get_file_size(self, obj) -> str:
        """Возвращает размер файла в КБ для удобства клиента"""
        try:
            if obj.file and obj.file.size:
                return f"{obj.file.size / 1024:.2f} KB"
        except FileNotFoundError:
            # Если файл физически удален с диска, не падаем с ошибкой 500
            return "0 KB (файл отсутствует)"
        return "0 KB"

    def validate_file(self, value):
        """Валидация размера файла (максимум 10MB)"""
        limit = 10 * 1024 * 1024
        if value.size > limit:
            raise serializers.ValidationError("Размер файла не должен превышать 10 MB.")
        return value