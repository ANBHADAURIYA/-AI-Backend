from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from rest_framework import serializers
from .models import QueryHistory


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('username', 'email', 'password')

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Invalid credentials.')
        if not user.is_active:
            raise serializers.ValidationError('Account is disabled.')
        data['user'] = user
        return data


class AskAISerializer(serializers.Serializer):
    prompt = serializers.CharField(allow_blank=False)


class RAGQuerySerializer(serializers.Serializer):
    query = serializers.CharField(allow_blank=False)


class IngestDocSerializer(serializers.Serializer):
    document_id = serializers.CharField(max_length=255)
    content = serializers.CharField(allow_blank=False)


class QueryHistorySerializer(serializers.ModelSerializer):
    username = serializers.SerializerMethodField()

    class Meta:
        model = QueryHistory
        fields = (
            'id', 'username', 'query_text', 'response_text',
            'endpoint_type', 'source_chunks', 'created_at',
        )
        read_only_fields = fields

    def get_username(self, obj):
        return obj.user.username if obj.user else 'anonymous'
