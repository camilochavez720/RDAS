from django.contrib import admin
from .models import Alert, Diffusion, Attachment

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "incident_type", "severity", "tlp_effective", "status", "updated_at")
    search_fields = ("code", "title", "incident_type")
    list_filter = ("severity", "status", "tlp_effective", "incident_type")

@admin.register(Diffusion)
class DiffusionAdmin(admin.ModelAdmin):
    list_display = ("alert", "direction", "received_at", "from_email", "raw_format", "created_at")
    search_fields = ("alert__code", "subject", "from_email")
    list_filter = ("direction", "raw_format")

@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ("diffusion", "file", "size_bytes", "created_at")
