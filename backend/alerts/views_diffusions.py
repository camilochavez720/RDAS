from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from drf_spectacular.utils import extend_schema

from .models import Diffusion, Attachment
from .serializers_attachments import AttachmentSerializer, AttachmentUploadSerializer
from .serializers_diffusions import DiffusionSerializer
from .permissions import RoleBasedPermission


class DiffusionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Diffusion.objects.all().order_by("-created_at")
    permission_classes = [IsAuthenticated, RoleBasedPermission]
    serializer_class = DiffusionSerializer

    @extend_schema(
        request=AttachmentUploadSerializer,
        responses={201: AttachmentSerializer},
    )

    @action(detail=True, methods=["post"], url_path="attachments", parser_classes=[MultiPartParser, FormParser], serializer_class=AttachmentUploadSerializer,)
    def upload_attachment(self, request, pk=None):
        diffusion = self.get_object()

        ser = AttachmentUploadSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        f = ser.validated_data["file"]

        att = Attachment.objects.create(
            diffusion=diffusion,
            file=f,
            content_type=getattr(f, "content_type", "") or "",
        )

        out = AttachmentSerializer(att, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)
