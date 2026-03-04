import django_filters
from .models import Alert

class AlertFilter(django_filters.FilterSet):
    code = django_filters.CharFilter(field_name="code", lookup_expr="iexact")
    incident_type = django_filters.CharFilter(field_name="incident_type", lookup_expr="icontains")
    severity = django_filters.CharFilter(field_name="severity", lookup_expr="iexact")
    status = django_filters.CharFilter(field_name="status", lookup_expr="iexact")
    tlp_effective = django_filters.CharFilter(field_name="tlp_effective", lookup_expr="iexact")

    class Meta:
        model = Alert
        fields = ["code", "incident_type", "severity", "status", "tlp_effective"]
