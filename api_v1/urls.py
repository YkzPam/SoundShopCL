from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

app_name = "api_v1"
urlpatterns = [
    path("auth/token/", TokenObtainPairView.as_view(), name="token"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("productos/disponibilidad/", views.disponibilidad, name="disponibilidad"),
    path("solicitudes-traspaso/", views.solicitudes_traspaso, name="solicitudes_traspaso"),
    path(
        "solicitudes-traspaso/<int:solicitud_id>/",
        views.solicitud_traspaso_detalle,
        name="solicitud_traspaso_detalle",
    ),
    path(
        "confirmaciones-recepcion/",
        views.confirmaciones_recepcion,
        name="confirmaciones_recepcion",
    ),
]
