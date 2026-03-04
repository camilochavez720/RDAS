from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView #TokenObtainPairView
from accounts.views import EmailTokenObtainPairView
from alerts.views import AlertViewSet
from alerts.views_diffusions import DiffusionViewSet
from alerts.views_attachments import AttachmentDownloadView

router = DefaultRouter()
router.register(r"alerts", AlertViewSet, basename="alerts")
router.register(r"diffusions", DiffusionViewSet, basename="diffusions")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),

    # Login principal (email)
    path("api/token/", EmailTokenObtainPairView.as_view(), name="token_obtain_pair"),

    # Refresh estándar
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    path("api/attachments/<int:pk>/download/", AttachmentDownloadView.as_view(), name="attachment-download"),

    # Opcional: login estándar separado (porsiacaso)
    # path("api/token-username/", TokenObtainPairView.as_view(), name="token_obtain_pair_username"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

