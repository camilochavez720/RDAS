import os
from django.http import FileResponse, Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .models import Attachment
from .permissions import RoleBasedPermission
from .permissions import CanDownloadAttachment

class AttachmentDownloadView(APIView):
    permission_classes = [CanDownloadAttachment]

    def get(self, request, pk: int):
        try:
            att = Attachment.objects.select_related("diffusion__alert").get(pk=pk)
        except Attachment.DoesNotExist:
            raise Http404

        # dispara has_object_permission con el objeto real
        self.check_object_permissions(request, att)

        if not att.file:
            raise Http404

        try:
            f = att.file.open("rb")
        except FileNotFoundError:
            raise Http404

        filename = os.path.basename(att.file.name)
        return FileResponse(
            f,
            as_attachment=True,
            filename=filename,
            content_type=att.content_type or "application/octet-stream",
        )
