from django.conf import settings
from django.db.models import Q
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from core.models import Producto, SolicitudTraspaso
from .permisos import EsSucursalExterna
from .serializers import (
    ConfirmacionRecepcionSerializer,
    SolicitudTraspasoEntradaSerializer,
    SolicitudTraspasoSerializer,
)


def producto_disponible(producto):
    return {
        "codigo": producto.codigo,
        "nombre": producto.nombre,
        "marca": producto.marca.nombre,
        "categoria": producto.categoria.nombre,
        "precio": int(producto.precio),
        "stock": producto.stock,
        "disponible": producto.stock > 0,
    }


def nombre_sucursal(usuario):
    return usuario.get_full_name() or usuario.username


@api_view(["GET"])
@permission_classes([EsSucursalExterna])
def disponibilidad(request):
    productos = Producto.objects.filter(activo=True).select_related("marca", "categoria")
    codigo = request.query_params.get("codigo", "").strip()

    if codigo:
        producto = productos.filter(codigo__iexact=codigo).first()
        if producto is None:
            return Response(
                {"detail": f"No existe un producto activo con el código {codigo}."}, status=404
            )
        return Response({"sucursal": settings.SUCURSAL_NOMBRE, **producto_disponible(producto)})

    busqueda = request.query_params.get("q", "").strip()
    if busqueda:
        productos = productos.filter(Q(nombre__icontains=busqueda) | Q(codigo__icontains=busqueda))
    return Response(
        {
            "sucursal": settings.SUCURSAL_NOMBRE,
            "productos": [producto_disponible(producto) for producto in productos.order_by("codigo")],
        }
    )


@api_view(["POST"])
@permission_classes([EsSucursalExterna])
def solicitudes_traspaso(request):
    entrada = SolicitudTraspasoEntradaSerializer(data=request.data)
    if not entrada.is_valid():
        return Response(entrada.errors, status=400)

    datos = entrada.validated_data
    producto = Producto.objects.filter(activo=True, codigo__iexact=datos["codigo"].strip()).first()
    if producto is None:
        return Response(
            {"detail": f"No existe un producto activo con el código {datos['codigo']}."},
            status=404,
        )
    if datos["cantidad"] > producto.stock:
        return Response(
            {
                "detail": "La cantidad solicitada supera el stock disponible.",
                "codigo": producto.codigo,
                "stock": producto.stock,
            },
            status=409,
        )

    solicitud = SolicitudTraspaso.objects.create(
        tipo="recibida",
        sucursal=nombre_sucursal(request.user),
        producto=producto,
        codigo=producto.codigo,
        nombre_producto=producto.nombre,
        cantidad=datos["cantidad"],
        observacion=datos.get("observacion", ""),
        cuenta=request.user,
    )
    return Response(SolicitudTraspasoSerializer(solicitud).data, status=201)


@api_view(["GET"])
@permission_classes([EsSucursalExterna])
def solicitud_traspaso_detalle(request, solicitud_id):
    solicitud = SolicitudTraspaso.objects.filter(
        pk=solicitud_id, tipo="recibida", cuenta=request.user
    ).first()
    if solicitud is None:
        return Response({"detail": "La solicitud de traspaso no existe."}, status=404)
    return Response(SolicitudTraspasoSerializer(solicitud).data)


@api_view(["POST"])
@permission_classes([EsSucursalExterna])
def confirmaciones_recepcion(request):
    entrada = ConfirmacionRecepcionSerializer(data=request.data)
    if not entrada.is_valid():
        return Response(entrada.errors, status=400)

    datos = entrada.validated_data
    solicitud = SolicitudTraspaso.objects.filter(
        pk=datos["solicitud_id"], tipo="recibida", cuenta=request.user
    ).first()
    if solicitud is None:
        return Response({"detail": "La solicitud de traspaso no existe."}, status=404)
    if solicitud.estado == "recibida":
        return Response(SolicitudTraspasoSerializer(solicitud).data)
    if solicitud.estado != "despachada":
        return Response(
            {
                "detail": "Solo se puede confirmar la recepción de una solicitud despachada.",
                "estado": solicitud.estado,
            },
            status=409,
        )

    solicitud.estado = "recibida"
    if datos.get("observacion"):
        solicitud.observacion = datos["observacion"]
    solicitud.save(update_fields=["estado", "observacion", "actualizada"])
    return Response(SolicitudTraspasoSerializer(solicitud).data, status=201)
