"""Local JWT login, refresh, logout, and current-user endpoints."""

from django.conf import settings
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.cognito import cognito_provider
from apps.accounts.models import User
from apps.accounts.serializers import (
    AuthConfigSerializer,
    DemoUserSerializer,
    EmailTokenObtainPairSerializer,
    LoginInputSerializer,
    LoginResponseSerializer,
    RefreshInputSerializer,
    TokenPairResponseSerializer,
    demo_user_payload,
)
from apps.accounts.throttles import LoginRateThrottle
from apps.campus.models import Zone


class LoginView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    @extend_schema(request=LoginInputSerializer, responses={200: LoginResponseSerializer})
    def post(self, request, *args, **kwargs):
        input_serializer = LoginInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        email = input_serializer.validated_data["email"].strip().lower()
        password = input_serializer.validated_data["password"]
        if settings.AUTH_PROVIDER == "cognito":
            return cognito_provider.login(email=email, password=password)
        if (
            settings.DEMO_MODE
            and password == settings.DEMO_PASSWORD
            and not User.objects.filter(email=email).exists()
        ):
            name = email.split("@", 1)[0].replace(".", " ").replace("_", " ").title()
            user = User.objects.create_user(
                email=email,
                password=password,
                name=name or "Campus Student",
                role=User.Role.STUDENT,
                home_zone=Zone.objects.filter(slug="block-b").first(),
                is_approved=True,
            )
            refresh = RefreshToken.for_user(user)
            return Response(
                {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                    "user": demo_user_payload(user),
                },
                status=status.HTTP_200_OK,
            )
        response = super().post(request, *args, **kwargs)
        return response


@extend_schema(request=RefreshInputSerializer, responses={200: TokenPairResponseSerializer})
@api_view(["POST"])
@permission_classes([AllowAny])
def refresh(request):
    if settings.AUTH_PROVIDER == "cognito":
        return cognito_provider.refresh(request.data.get("refresh", ""))
    serializer = TokenRefreshSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.validated_data)


@extend_schema(
    request=RefreshInputSerializer, responses={204: OpenApiResponse(description="No content")}
)
@api_view(["POST"])
def logout(request):
    if settings.AUTH_PROVIDER == "cognito":
        cognito_provider.logout(request.auth)
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = RefreshInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        RefreshToken(serializer.validated_data["refresh"]).blacklist()
    except TokenError:
        return Response(status=status.HTTP_204_NO_CONTENT)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(responses={200: DemoUserSerializer})
@api_view(["GET"])
def me(request):
    payload = demo_user_payload(request.user)
    return Response(DemoUserSerializer(payload).data)


@extend_schema(responses={200: AuthConfigSerializer})
@api_view(["GET"])
@permission_classes([AllowAny])
def auth_config(request):
    return Response(
        {
            "provider": settings.AUTH_PROVIDER,
            "region": getattr(settings, "COGNITO_REGION", ""),
            "userPoolId": getattr(settings, "COGNITO_USER_POOL_ID", ""),
            "clientId": getattr(settings, "COGNITO_CLIENT_ID", ""),
        }
    )
