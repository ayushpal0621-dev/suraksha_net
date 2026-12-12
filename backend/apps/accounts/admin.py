"""Role-gated account administration registrations."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.accounts.models import ResponderRoster, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = ("email", "name", "role", "home_zone", "is_approved", "is_active")
    list_filter = ("role", "is_approved", "is_active", "is_confidential_authority")
    search_fields = ("email", "name", "institutional_id")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Personal information",
            {"fields": ("name", "institutional_id", "phone_e164", "sms_opt_in")},
        ),
        (
            "Permissions",
            {
                "fields": (
                    "role",
                    "home_zone",
                    "zone_label",
                    "is_active",
                    "is_approved",
                    "is_confidential_authority",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "Authentication",
            {"fields": ("failed_login_count", "locked_until", "cognito_sub", "last_login")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {"classes": ("wide",), "fields": ("email", "name", "role", "password1", "password2")},
        ),
    )
    filter_horizontal = ("groups", "user_permissions")


@admin.register(ResponderRoster)
class ResponderRosterAdmin(admin.ModelAdmin):
    list_display = ("user", "tier", "zone", "is_active")
    list_filter = ("tier", "zone", "is_active")
