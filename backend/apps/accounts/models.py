"""Local user accounts and responder roster assignments."""

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.contrib.postgres.fields import ArrayField
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from apps.accounts.managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        FACULTY = "faculty", "Faculty"
        RESPONDER = "responder", "Responder"
        ADMIN = "admin", "Admin"

    email = models.EmailField(unique=True, max_length=254)
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.STUDENT)
    institutional_id = models.CharField(max_length=80, unique=True, null=True, blank=True)
    phone_e164 = models.CharField(
        max_length=16,
        null=True,
        blank=True,
        validators=[RegexValidator(r"^\+[1-9]\d{7,14}$", "Enter a valid E.164 phone number.")],
    )
    sms_opt_in = models.BooleanField(default=False)
    home_zone = models.ForeignKey(
        "campus.Zone", on_delete=models.SET_NULL, null=True, blank=True, related_name="users"
    )
    zone_label = models.CharField(max_length=80, blank=True)
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False)
    is_confidential_authority = models.BooleanField(default=False)
    cognito_sub = models.CharField(max_length=128, unique=True, null=True, blank=True)
    failed_login_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        app_label = "accounts"
        ordering = ["email"]

    @property
    def is_staff(self) -> bool:
        return self.role == self.Role.ADMIN

    @property
    def role_label(self) -> str:
        return self.get_role_display()

    @property
    def icon(self) -> str:
        return {
            self.Role.STUDENT: "school",
            self.Role.FACULTY: "supervisor_account",
            self.Role.RESPONDER: "local_police",
            self.Role.ADMIN: "admin_panel_settings",
        }[self.role]

    @property
    def zone(self) -> str:
        if self.zone_label:
            return self.zone_label
        return self.home_zone.short_name if self.home_zone_id else ""

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.email


class ResponderRoster(models.Model):
    class Tier(models.TextChoices):
        PRIMARY = "primary", "Primary"
        BACKUP = "backup", "Backup"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="roster_assignments")
    tier = models.CharField(max_length=8, choices=Tier.choices)
    zone = models.ForeignKey(
        "campus.Zone",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roster_members",
    )
    categories = ArrayField(models.CharField(max_length=20), default=list)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "accounts"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "tier", "zone"], name="accounts_roster_user_tier_zone_uniq"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.email} · {self.tier} · {self.zone or 'all zones'}"
