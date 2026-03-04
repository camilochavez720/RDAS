import hashlib

from django.db.models import Q
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from .permissions import RoleBasedPermission
from rest_framework.response import Response

from .filters import AlertFilter
from .models import Alert, Diffusion, TLP
from .serializers import AlertDetailSerializer, AlertListSerializer


class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by("-updated_at")
    permission_classes = [RoleBasedPermission]

    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = AlertFilter
    ordering_fields = ["updated_at", "created_at", "published_at", "severity"]
    ordering = ["-updated_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        
        user = self.request.user
        role = getattr(user, "role", "VIEWER")

        allowed = ["CLEAR", "GREEN"]
        if role == "EDITOR":
            allowed = ["CLEAR", "GREEN", "AMBER", "AMBER_STRICT"]
        elif role == "ADMIN":
            allowed = ["CLEAR", "GREEN", "AMBER", "AMBER_STRICT", "RED"]

        qs = qs.filter(tlp_effective__in=allowed)
        q = self.request.query_params.get("q")
        if q:
            q = q.strip()
            qs = qs.filter(
                Q(code__icontains=q)
                | Q(title__icontains=q)
                | Q(incident_type__icontains=q)
                | Q(source_org__icontains=q)
                | Q(compiled_by__icontains=q)
            )
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return AlertListSerializer
        return AlertDetailSerializer

    @action(detail=False, methods=["post"], url_path="ingest")
    def ingest(self, request, *args, **kwargs):
        payload = request.data or {}
        alert_data = payload.get("alert") or {}
        diffusion_data = payload.get("diffusion") or {}

        code = (alert_data.get("code") or "").strip()
        title = (alert_data.get("title") or "").strip()
        incident_type = (alert_data.get("incident_type") or "").strip()

        if not code or not title or not incident_type:
            return Response(
                {"detail": "Faltan campos obligatorios: alert.code, alert.title, alert.incident_type"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        defaults = {
            "title": title,
            "incident_type": incident_type,
            "status": alert_data.get("status") or "NEW",
            "severity": alert_data.get("severity") or "MEDIUM",
            "tlp_original": alert_data.get("tlp_original") or TLP.CLEAR,
            "tlp_effective": alert_data.get("tlp_effective") or (alert_data.get("tlp_original") or TLP.CLEAR),
            "published_at": alert_data.get("published_at"),
            "last_updated_at": alert_data.get("last_updated_at"),
            "source_org": alert_data.get("source_org") or "",
            "compiled_by": alert_data.get("compiled_by") or "",
            "executive_summary": alert_data.get("executive_summary") or "",
            "technical_details": alert_data.get("technical_details") or "",
            "risk_justification": alert_data.get("risk_justification") or "",
            "immediate_actions": alert_data.get("immediate_actions") or "",
            "recommended_mitigation": alert_data.get("recommended_mitigation") or "",
        }

        alert, created = Alert.objects.update_or_create(code=code, defaults=defaults)

        raw_body = diffusion_data.get("raw_body") or ""
        if not raw_body.strip():
            return Response(
                {"detail": "Falta diffusion.raw_body (snapshot)"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_hash = hashlib.sha256(raw_body.encode("utf-8", errors="ignore")).hexdigest()

        existing = Diffusion.objects.filter(alert=alert, raw_hash=raw_hash).order_by("-created_at").first()
        if existing:
            serializer = AlertDetailSerializer(alert)
            return Response(
                {
                    "created": created,
                    "alert": serializer.data,
                    "detail": "Diffusion duplicada (raw_hash)",
                    "diffusion_id": str(existing.id),
                },
                status=status.HTTP_200_OK,
            )

        diffusion = Diffusion.objects.create(
            alert=alert,
            direction=diffusion_data.get("direction") or "IN",
            received_at=diffusion_data.get("received_at") or timezone.now(),
            subject=diffusion_data.get("subject") or "",
            from_email=diffusion_data.get("from_email") or "",
            tlp_original=diffusion_data.get("tlp_original"),
            raw_format=diffusion_data.get("raw_format") or "TEXT",
            raw_body=raw_body,
            created_by=request.user,
        )

        serializer = AlertDetailSerializer(alert)
        return Response(
            {"created": created, "alert": serializer.data, "diffusion_id": str(diffusion.id)},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
