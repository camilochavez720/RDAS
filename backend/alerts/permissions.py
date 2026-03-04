from rest_framework.permissions import BasePermission, SAFE_METHODS


class RoleBasedPermission(BasePermission):
    """
    VIEWER: solo lectura
    EDITOR: lectura + ingest
    ADMIN: todo
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        # Lectura siempre permitida a cualquier autenticado
        if request.method in SAFE_METHODS:
            return True

        role = getattr(user, "role", None)
        action = getattr(view, "action", None)

        # Ingest permitido a EDITOR/ADMIN
        if action == "ingest":
            return role in ("EDITOR", "ADMIN")

        # Subida de adjuntos permitido a EDITOR/ADMIN
        if action == "upload_attachment":
            return role in ("EDITOR", "ADMIN")

        # Modificaciones generales
        return role == "ADMIN"

class CanDownloadAttachment(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        role = getattr(request.user, "role", None) or "VIEWER"
        if role == "VIEWER":
            return False

        tlp = obj.diffusion.alert.tlp_effective
        if tlp == "RED":
            return role == "ADMIN"

        if tlp in ("AMBER", "AMBER_STRICT", "GREEN", "CLEAR"):
            return role in ("EDITOR", "ADMIN")

        return False