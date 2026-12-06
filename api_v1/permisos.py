from rest_framework.permissions import BasePermission

GRUPO_SUCURSAL = "Sucursal externa"


class EsSucursalExterna(BasePermission):
    message = "Esta cuenta no está autorizada para la integración entre tiendas."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(
            usuario
            and usuario.is_authenticated
            and usuario.is_active
            and usuario.groups.filter(name=GRUPO_SUCURSAL).exists()
        )
