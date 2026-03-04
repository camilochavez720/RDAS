from rest_framework import serializers
from .models import Alert, Diffusion
from .serializers_attachments import AttachmentSerializer as AttachmentDetailSerializer

class DiffusionSerializer(serializers.ModelSerializer):
    attachments = AttachmentDetailSerializer(many=True, read_only=True)

    class Meta:
        model = Diffusion
        fields = [
            "id",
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
        read_only_fields = ["id", "raw_hash", "created_at", "attachments"]


class AlertListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = [
            "id",
            "code",
            "title",
            "incident_type",
            "status",
            "severity",
            "tlp_effective",
            "published_at",
            "last_updated_at",
            "updated_at",
        ]


class AlertDetailSerializer(serializers.ModelSerializer):
    diffusions = DiffusionSerializer(many=True, read_only=True)

    class Meta:
        model = Alert
        fields = [
            "id",
            "code",
            "title",
            "incident_type",
            "status",
            "severity",
            "tlp_original",
            "tlp_effective",
            "published_at",
            "last_updated_at",
            "source_org",
            "compiled_by",
            "executive_summary",
            "technical_details",
            "risk_justification",
            "immediate_actions",
            "recommended_mitigation",
            "assigned_to",
            "created_at",
            "updated_at",
            "diffusions",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "diffusions"]
