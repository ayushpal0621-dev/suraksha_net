from django.contrib import admin

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("at", "actor", "actor_role", "action", "object_type", "object_id")
    list_filter = ("action", "actor_role", "object_type")
    search_fields = ("object_id", "request_id")
    readonly_fields = tuple(field.name for field in AuditLog._meta.fields)
    ordering = ("-at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
