from django.contrib import admin

from apps.notifications.models import NotificationAttempt, NotificationJob, NotificationSetting


@admin.register(NotificationJob)
class NotificationJobAdmin(admin.ModelAdmin):
    list_display = ("id", "channel", "provider", "state", "attempt_count", "queued_at")
    list_filter = ("state", "channel", "provider", "is_simulated")
    search_fields = ("id", "dedupe_key", "incident__ref")
    readonly_fields = tuple(field.name for field in NotificationJob._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(NotificationAttempt)
class NotificationAttemptAdmin(admin.ModelAdmin):
    list_display = ("job", "attempt_number", "provider", "outcome", "started_at")
    list_filter = ("provider", "outcome")
    readonly_fields = tuple(field.name for field in NotificationAttempt._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(NotificationSetting)
class NotificationSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "updated_at")
    readonly_fields = ("updated_at",)
