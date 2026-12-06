from django.db.models import ProtectedError, Q
from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.decorators import es_administrador
from core.models import Categoria, Marca, Producto, Proveedor
from .serializers import (
    CategoriaSerializer,
    MarcaSerializer,
    ProductoSerializer,
    ProveedorSerializer,
)

ACCIONES = {"GET": "view", "POST": "add", "PUT": "change", "PATCH": "change", "DELETE": "delete"}
SIN_PERMISO = {"detail": "No tienes permiso para realizar esta acción."}


def tiene_permiso(usuario, metodo, modelo):
    return usuario.has_perm(f"core.{ACCIONES[metodo]}_{modelo}")


@api_view(["GET"])
def sesion(request):
    usuario = request.user
    if es_administrador(usuario):
        rol = "Administrador"
    elif usuario.groups.filter(name="Operador").exists():
        rol = "Operador"
    else:
        rol = "Sin perfil"
    return Response(
        {
            "id": usuario.id,
            "username": usuario.username,
            "nombre": usuario.get_full_name(),
            "rol": rol,
            "permisos": {
                "ver": usuario.has_perm("core.view_producto"),
                "crear": usuario.has_perm("core.add_producto"),
                "editar": usuario.has_perm("core.change_producto"),
                "eliminar": usuario.has_perm("core.delete_producto"),
            },
        }
    )


@api_view(["GET", "POST"])
def productos(request):
    if not tiene_permiso(request.user, request.method, "producto"):
        return Response(SIN_PERMISO, status=403)

    if request.method == "GET":
        consulta = Producto.objects.select_related("categoria", "marca", "proveedor").order_by(
            "codigo"
        )
        busqueda = request.query_params.get("q", "").strip()
        categoria = request.query_params.get("categoria", "")
        if busqueda:
            consulta = consulta.filter(Q(nombre__icontains=busqueda) | Q(codigo__icontains=busqueda))
        if categoria.isdigit():
            consulta = consulta.filter(categoria_id=categoria)
        return Response(ProductoSerializer(consulta, many=True).data)

    serializer = ProductoSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    serializer.save()
    return Response(serializer.data, status=201)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
def producto_detalle(request, producto_id):
    if not tiene_permiso(request.user, request.method, "producto"):
        return Response(SIN_PERMISO, status=403)

    try:
        producto = Producto.objects.select_related("categoria", "marca", "proveedor").get(
            pk=producto_id
        )
    except Producto.DoesNotExist:
        return Response({"detail": "El producto solicitado no existe."}, status=404)

    if request.method == "GET":
        return Response(ProductoSerializer(producto).data)

    if request.method == "DELETE":
        try:
            producto.delete()
        except ProtectedError:
            return Response(
                {
                    "detail": "El producto está asociado a ventas, compras o traspasos. "
                    "Puedes desactivarlo en lugar de eliminarlo."
                },
                status=409,
            )
        return Response(status=204)

    serializer = ProductoSerializer(producto, data=request.data, partial=request.method == "PATCH")
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)
    serializer.save()
    return Response(serializer.data)


@api_view(["GET"])
def categorias(request):
    if not tiene_permiso(request.user, "GET", "producto"):
        return Response(SIN_PERMISO, status=403)
    return Response(CategoriaSerializer(Categoria.objects.order_by("nombre"), many=True).data)


@api_view(["GET"])
def marcas(request):
    if not tiene_permiso(request.user, "GET", "producto"):
        return Response(SIN_PERMISO, status=403)
    return Response(MarcaSerializer(Marca.objects.order_by("nombre"), many=True).data)


@api_view(["GET"])
def proveedores(request):
    if not tiene_permiso(request.user, "GET", "producto"):
        return Response(SIN_PERMISO, status=403)
    return Response(ProveedorSerializer(Proveedor.objects.order_by("nombre"), many=True).data)
