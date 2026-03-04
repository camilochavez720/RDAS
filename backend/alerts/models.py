import hashlib
from django.conf import settings
from django.db import models


class TLP(models.TextChoices):
    CLEAR = "CLEAR", "TLP:CLEAR"
    GREEN = "GREEN", "TLP:GREEN"
    AMBER = "AMBER", "TLP:AMBER"
    AMBER_STRICT = "AMBER_STRICT", "TLP:AMBER+STRICT"
    RED = "RED", "TLP:RED"


class Severity(models.TextChoices):
    LOW = "LOW", "Bajo"
    MEDIUM = "MEDIUM", "Medio"
    HIGH = "HIGH", "Alto"
    CRITICAL = "CRITICAL", "Crítico"


class AlertStatus(models.TextChoices):
    NEW = "NEW", "Nuevo"
    TRIAGE = "TRIAGE", "En análisis"
    MITIGATING = "MITIGATING", "Mitigación"
    CLOSED = "CLOSED", "Cerrado"


class Alert(models.Model):
    code = models.CharField(max_length=32, unique=True)  # AIC26-00002
    title = models.CharField(max_length=255)
    incident_type = models.CharField(max_length=80)

    status = models.CharField(max_length=16, choices=AlertStatus.choices, default=AlertStatus.NEW)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.MEDIUM)

    tlp_original = models.CharField(max_length=16, choices=TLP.choices, default=TLP.CLEAR)
    tlp_effective = models.CharField(max_length=16, choices=TLP.choices, default=TLP.CLEAR)

    published_at = models.DateTimeField(null=True, blank=True)
    last_updated_at = models.DateTimeField(null=True, blank=True)

    source_org = models.CharField(max_length=120, blank=True, default="")
    compiled_by = models.CharField(max_length=120, blank=True, default="")

    executive_summary = models.TextField(blank=True, default="")
    technical_details = models.TextField(blank=True, default="")
    risk_justification = models.TextField(blank=True, default="")
    immediate_actions = models.TextField(blank=True, default="")
    recommended_mitigation = models.TextField(blank=True, default="")

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_alerts"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.code} - {self.title}"

    def save(self, *args, **kwargs):
        if self.tlp_effective == TLP.CLEAR and self.tlp_original != TLP.CLEAR:
            self.tlp_effective = self.tlp_original
        super().save(*args, **kwargs)


class DiffusionDirection(models.TextChoices):
    IN = "IN", "Entrante"
    OUT = "OUT", "Saliente"


class RawFormat(models.TextChoices):
    TEXT = "TEXT", "Texto"
    HTML = "HTML", "HTML"
    PDF = "PDF", "PDF"


class Diffusion(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="diffusions")
    direction = models.CharField(max_length=8, choices=DiffusionDirection.choices, default=DiffusionDirection.IN)

    received_at = models.DateTimeField()
    subject = models.CharField(max_length=255, blank=True, default="")
    from_email = models.EmailField(blank=True, default="")

    tlp_original = models.CharField(max_length=16, choices=TLP.choices, null=True, blank=True)

    raw_format = models.CharField(max_length=8, choices=RawFormat.choices, default=RawFormat.TEXT)
    raw_body = models.TextField()

    raw_hash = models.CharField(max_length=64, editable=False, db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="created_diffusions"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.raw_hash = hashlib.sha256(self.raw_body.encode("utf-8", errors="ignore")).hexdigest()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.alert.code} diffusion {self.created_at.isoformat()}"

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["alert", "raw_hash"], name="uniq_diffusion_per_alert_rawhash"),
        ]

def attachment_upload_to(instance: "Attachment", filename: str) -> str:
    return f"attachments/{instance.diffusion.alert.code}/{instance.diffusion_id}/{filename}"


class Attachment(models.Model):
    diffusion = models.ForeignKey(Diffusion, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to=attachment_upload_to)

    sha256 = models.CharField(max_length=64, blank=True, default="")
    size_bytes = models.PositiveBigIntegerField(default=0)
    content_type = models.CharField(max_length=120, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        f = self.file
        if f and hasattr(f, "file"):
            # size
            self.size_bytes = getattr(f, "size", 0) or 0

            # hash
            pos = f.file.tell()
            f.file.seek(0)
            h = hashlib.sha256()
            for chunk in iter(lambda: f.file.read(1024 * 1024), b""):
                h.update(chunk)
            self.sha256 = h.hexdigest()
            f.file.seek(pos)
        super().save(*args, **kwargs)
