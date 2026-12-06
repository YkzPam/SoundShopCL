from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

app_name = "api_v0"
urlpatterns = [
    path("auth/login/", TokenObtainPairView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("auth/me/", views.sesion, name="sesion"),
    path("productos/", views.productos, name="productos"),
    path("productos/<int:producto_id>/", views.producto_detalle, name="producto_detalle"),
    path("categorias/", views.categorias, name="categorias"),
    path("marcas/", views.marcas, name="marcas"),
    path("proveedores/", views.proveedores, name="proveedores"),
]
