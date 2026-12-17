from django.contrib import admin
from .models import AdmissionDocuments


@admin.register(AdmissionDocuments)
class AdmissionDocumentsAdmin(admin.ModelAdmin):
    list_display = ("id", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not AdmissionDocuments.objects.exists() and super().has_add_permission(request)
