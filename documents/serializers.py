import re
from rest_framework import serializers
from .models import Document

class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = [
            'id', 'title', 'file', 'status', 'extracted_text',
            'error_message', 'created_at', 'processed_at', 'owner'
        ]
        read_only_fields = [
            'id', 'status', 'extracted_text',
            'error_message', 'created_at', 'processed_at', 'owner'
        ]

    def validate_file(self, value):
        # Валидация размера (максимум 10 MB)
        limit = 10 * 1024 * 1024
        if value.size > limit:
            raise serializers.ValidationError("Размер файла не должен превышать 10 MB.")
        return value

    def validate_title(self, value):
        # Критерий Regex: проверяем, что в названии только буквы, цифры, пробелы и дефисы
        if not re.match(r'^[a-zA-Zа-яА-Я0-9\s\-_]+$', value):
            raise serializers.ValidationError("Название содержит недопустимые символы (разрешены только буквы, цифры, пробел, дефис и подчеркивание).")
        return value