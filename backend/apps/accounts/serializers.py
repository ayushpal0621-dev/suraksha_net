"""Authentication request and frontend user payload serializers."""

from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import User


def demo_user_payload(user: User) -> dict[str, str]:
    return {
        "id": str(user.pk),
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "roleLabel": user.role_label,
        "zone": user.zone,
        "icon": user.icon,
    }


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = User.USERNAME_FIELD

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password", "")
        user = User.objects.filter(email=email).first()
        now = timezone.now()
        allowed = bool(
            user
            and user.is_active
            and user.is_approved
            and not (user.locked_until and user.locked_until > now)
            and user.check_password(password)
        )
        if not allowed:
            if user and user.is_active and user.is_approved:
                user.failed_login_count += 1
                if user.failed_login_count >= 5:
                    user.locked_until = now + timezone.timedelta(minutes=15)
                    user.failed_login_count = 0
                user.save(update_fields=["failed_login_count", "locked_until"])
            raise AuthenticationFailed(
                "Email or password is incorrect.", code="invalid_credentials"
            )

        user.failed_login_count = 0
        user.locked_until = None
        user.save(update_fields=["failed_login_count", "locked_until"])
        attrs[self.username_field] = user.email
        self.user = user
        tokens = super().validate(attrs)
        tokens["user"] = demo_user_payload(user)
        return tokens


class LoginInputSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class RefreshInputSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class DemoUserSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=User.Role.choices)
    roleLabel = serializers.CharField()
    zone = serializers.CharField()
    icon = serializers.CharField()


class LoginResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = DemoUserSerializer()


class TokenPairResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField(required=False)


class AuthConfigSerializer(serializers.Serializer):
    provider = serializers.CharField()
    region = serializers.CharField(allow_blank=True)
    userPoolId = serializers.CharField(allow_blank=True)
    clientId = serializers.CharField(allow_blank=True)
