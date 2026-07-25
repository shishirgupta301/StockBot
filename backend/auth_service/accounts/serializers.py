# Step 3: Serializers — user registration, profile, JWT response
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Registration serializer — creates new user with email as login.
    Returns user data after successful registration.
    """
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'password', 'first_name', 'last_name')

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Nested profile serializer for read operations."""
    class Meta:
        model = UserProfile
        fields = ('telegram_chat_id', 'phone_number')


class UserSerializer(serializers.ModelSerializer):
    """
    User profile serializer — includes nested UserProfile data.
    Used for GET /api/auth/users/me/ and PUT updates.
    """
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name', 'profile')
        read_only_fields = ('id', 'email', 'username')
