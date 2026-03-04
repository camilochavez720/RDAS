from rest_framework import serializers
from .models import Diffusion
from .serializers_attachments import AttachmentSerializer

class DiffusionSerializer(serializers.ModelSerializer):
    # si tu FK en Attachment usa related_name="attachments"
    attachments = AttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = Diffusion
        fields = [
            "id",
            "alert",
            "direction",
            "received_at",
            "subject",
            "from_email",
            "tlp_original",
            "raw_format",
            "raw_body",
            "raw_hash",
            "created_at",
            "attachments",
        ]
