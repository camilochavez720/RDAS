import os
from django.urls import reverse
from rest_framework import serializers

from .models import Attachment, TLP


class AttachmentSerializer(serializers.ModelSerializer):
    filename = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    can_download = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = [
            "id",
            "filename",
            "download_url",
            "can_download",
            "sha256",
            "size_bytes",
            "content_type",
            "created_at",
        ]
        read_only_fields = fields

    def _get_role(self):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        return getattr(request.user, "role", None) or "VIEWER"

    def get_filename(self, obj: Attachment):
        return os.path.basename(obj.file.name) if obj.file else ""

    def get_can_download(self, obj: Attachment):
        role = self._get_role()
        if role is None:
            return False
        if role == "VIEWER":
            return False

        tlp = obj.diffusion.alert.tlp_effective
        if tlp == TLP.RED:
            return role == "ADMIN"

        # AMBER, AMBER_STRICT, GREEN, CLEAR => ADMIN/EDITOR
        return role in ("ADMIN", "EDITOR")

    def get_download_url(self, obj: Attachment):
        # Solo entregamos URL si puede descargar
        if not self.get_can_download(obj):
            return None

        # URL RELATIVA: el frontend la arma con API_BASE
        return reverse("attachment-download", kwargs={"pk": obj.id})


class AttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
