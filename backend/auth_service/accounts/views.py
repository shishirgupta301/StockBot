# Step 3: Views — register, get/update profile, custom JWT login
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import UserCreateSerializer, UserSerializer


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """
    POST /api/auth/register/
    Create a new user account. Returns user data on success.
    """
    serializer = UserCreateSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def custom_token_create_view(request):
    """
    POST /api/auth/jwt/create/
    Custom JWT login — accepts 'email' + 'password'.
    Authenticates by email (not username) to match LOGIN_FIELD.
    """
    email = request.data.get('email', '').strip()
    password = request.data.get('password', '')

    if not email or not password:
        return Response(
            {'detail': 'Email and password are required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Find user by email
    try:
        user_obj = User.objects.get(email__iexact=email)
    except User.DoesNotExist:
        return Response(
            {'detail': 'No active account found with the given credentials'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # Authenticate using the username (Django auth backend needs it)
    user = authenticate(username=user_obj.username, password=password)

    if user is None:
        return Response(
            {'detail': 'No active account found with the given credentials'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_active:
        return Response(
            {'detail': 'This account is inactive.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    refresh = RefreshToken.for_user(user)

    return Response({
        'access': str(refresh.access_token),
        'refresh': str(refresh),
    })


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    """
    GET  /api/auth/profile/ — get current user profile
    PUT  /api/auth/profile/ — update profile (first_name, last_name, telegram_chat_id)
    """
    user = request.user

    if request.method == 'GET':
        return Response(UserSerializer(user).data)

    # PUT — update user fields and profile
    data = request.data
    user.first_name = data.get('first_name', user.first_name)
    user.last_name = data.get('last_name', user.last_name)
    user.save()

    # Update profile fields
    profile = user.profile
    profile.telegram_chat_id = data.get('telegram_chat_id', profile.telegram_chat_id)
    profile.phone_number = data.get('phone_number', profile.phone_number)
    profile.save()

    return Response(UserSerializer(user).data)
