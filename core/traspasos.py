from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import grupos_permitidos
from .models import Producto, SolicitudTraspaso
from . import sucursal_externa
from .sucursal_externa import ErrorSucursal

ESTADOS_EXTERNOS = ("pendiente", "despachada", "rechazada")


@login_required
@grupos_permitidos("Administrador", "Operador")
@permission_required("core.view_solicitudtraspaso", raise_exception=True)
def traspasos(request):
    solicitudes = SolicitudTraspaso.objects.select_related("producto")
    return render(
        request,
        "core/e3/traspasos.html",
        {
            "titulo": "Traspasos",
            "recibidas": solicitudes.filter(tipo="recibida"),
            "enviadas": solicitudes.filter(tipo="enviada"),
            "sucursal_externa": sucursal_externa.nombre_sucursal(),
            "sucursal_propia": settings.SUCURSAL_NOMBRE,
        },
    )


@login_required
@grupos_permitidos("Administrador", "Operador")
@permission_required("core.view_solicitudtraspaso", raise_exception=True)
def otra_tienda(request):
    busqueda = request.GET.get("q", "").strip()
    productos = []
    error = None
    try:
        respuesta = sucursal_externa.consultar_disponibilidad(busqueda=busqueda)
        productos = respuesta.get("productos", [])
    except ErrorSucursal as falla:
        error = falla.detalle
    codigos_locales = set(Producto.objects.values_list("codigo", flat=True))
    for producto in productos:
        producto["existe_local"] = producto.get("codigo") in codigos_locales
        try:
            producto["precio"] = int(float(producto.get("precio")))
        except (TypeError, ValueError):
            producto["precio"] = None
    return render(
        request,
        "core/e3/otra_tienda.html",
        {
            "titulo": "Stock de la otra tienda",
            "productos": productos,
            "busqueda": busqueda,
            "error": error,
            "sucursal_externa": sucursal_externa.nombre_sucursal(),
            "sucursal_propia": settings.SUCURSAL_NOMBRE,
        },
    )


@login_required
@grupos_permitidos("Administrador")
@permission_required("core.add_solicitudtraspaso", raise_exception=True)
def traspaso_solicitar(request):
    codigo = (request.POST.get("codigo") or request.GET.get("codigo") or "").strip()
    if not codigo:
        messages.error(request, "Selecciona un producto de la otra tienda.")
        return redirect("core:otra_tienda")
    try:
        externo = sucursal_externa.consultar_disponibilidad(codigo=codigo)
    except ErrorSucursal as falla:
        messages.error(request, falla.detalle)
        return redirect("core:otra_tienda")

    errores = {}
    datos = request.POST if request.method == "POST" else {}
    if request.method == "POST":
        producto_local = Producto.objects.filter(pk=request.POST.get("producto") or None).first()
        cantidad = request.POST.get("cantidad", "")
        observacion = request.POST.get("observacion", "").strip()[:255]
        if producto_local is None:
            errores["producto"] = ["Selecciona el producto local que recibirá las unidades."]
        if not cantidad.isdigit() or int(cantidad) < 1:
            errores["cantidad"] = ["Ingresa una cantidad entera mayor que cero."]
        elif int(cantidad) > externo.get("stock", 0):
            errores["cantidad"] = [f"La otra tienda tiene {externo.get('stock', 0)} unidades."]
        if not errores:
            try:
                respuesta = sucursal_externa.crear_solicitud_traspaso(
                    codigo, int(cantidad), observacion
                )
            except ErrorSucursal as falla:
                messages.error(request, falla.detalle)
            else:
                if not isinstance(respuesta.get("id"), int):
                    messages.error(request, "La otra tienda no devolvió el número de la solicitud.")
                    return redirect("core:traspasos")
                SolicitudTraspaso.objects.create(
                    tipo="enviada",
                    sucursal=sucursal_externa.nombre_sucursal(),
                    producto=producto_local,
                    codigo=codigo,
                    nombre_producto=respuesta.get("producto") or externo.get("nombre", codigo),
                    cantidad=int(cantidad),
                    estado=respuesta.get("estado")
                    if respuesta.get("estado") in ESTADOS_EXTERNOS
                    else "pendiente",
                    observacion=observacion,
                    id_externo=respuesta["id"],
                    cuenta=request.user,
                )
                messages.success(
                    request,
                    f"Solicitud enviada a {sucursal_externa.nombre_sucursal()} con el número {respuesta['id']}.",
                )
                return redirect("core:traspasos")

    sugerido = Producto.objects.filter(codigo__iexact=codigo).first()
    return render(
        request,
        "core/e3/traspaso_form.html",
        {
            "titulo": "Solicitar traspaso",
            "externo": externo,
            "codigo": codigo,
            "productos": Producto.objects.order_by("nombre"),
            "sugerido": sugerido,
            "datos": datos,
            "errores": errores,
            "sucursal_externa": sucursal_externa.nombre_sucursal(),
            "sucursal_propia": settings.SUCURSAL_NOMBRE,
        },
    )


@require_POST
@login_required
@grupos_permitidos("Administrador")
@permission_required("core.change_solicitudtraspaso", raise_exception=True)
def traspaso_actualizar(request, solicitud_id):
    solicitud = get_object_or_404(SolicitudTraspaso, pk=solicitud_id, tipo="enviada")
    if solicitud.estado == "recibida":
        messages.info(request, "Esta solicitud ya fue recibida en la tienda.")
        return redirect("core:traspasos")
    try:
        respuesta = sucursal_externa.consultar_solicitud_traspaso(solicitud.id_externo)
    except ErrorSucursal as falla:
        messages.error(request, falla.detalle)
        return redirect("core:traspasos")
    estado = respuesta.get("estado")
    if estado not in ESTADOS_EXTERNOS:
        messages.error(request, "La otra tienda informó un estado desconocido.")
        return redirect("core:traspasos")
    solicitud.estado = estado
    solicitud.observacion = str(respuesta.get("observacion") or solicitud.observacion)[:255]
    solicitud.save(update_fields=["estado", "observacion", "actualizada"])
    messages.success(
        request, f"Estado de la solicitud {solicitud.id_externo}: {solicitud.get_estado_display()}."
    )
    return redirect("core:traspasos")


@require_POST
@login_required
@grupos_permitidos("Administrador")
@permission_required(("core.change_solicitudtraspaso", "core.change_producto"), raise_exception=True)
def traspaso_recibir(request, solicitud_id):
    with transaction.atomic():
        solicitud = get_object_or_404(
            SolicitudTraspaso.objects.select_for_update(), pk=solicitud_id, tipo="enviada"
        )
        if solicitud.estado != "despachada":
            messages.error(request, "Solo se puede recibir una solicitud despachada por la otra tienda.")
            return redirect("core:traspasos")
        Producto.objects.filter(pk=solicitud.producto_id).update(stock=F("stock") + solicitud.cantidad)
        solicitud.estado = "recibida"
        solicitud.save(update_fields=["estado", "actualizada"])
    messages.success(
        request,
        f"Se sumaron {solicitud.cantidad} unidades al stock de {solicitud.producto.nombre}.",
    )
    notificar_recepcion(request, solicitud)
    return redirect("core:traspasos")


def notificar_recepcion(request, solicitud):
    try:
        sucursal_externa.confirmar_recepcion(
            solicitud.id_externo, f"Recibidas {solicitud.cantidad} unidades."
        )
    except ErrorSucursal as falla:
        messages.warning(
            request,
            f"No se pudo avisar la recepción a {sucursal_externa.nombre_sucursal()}: {falla.detalle} "
            "Puedes reintentar con «Avisar recepción».",
        )
        return False
    solicitud.recepcion_notificada = True
    solicitud.save(update_fields=["recepcion_notificada", "actualizada"])
    messages.success(request, f"Recepción confirmada a {sucursal_externa.nombre_sucursal()}.")
    return True


@require_POST
@login_required
@grupos_permitidos("Administrador")
@permission_required("core.change_solicitudtraspaso", raise_exception=True)
def traspaso_notificar(request, solicitud_id):
    solicitud = get_object_or_404(SolicitudTraspaso, pk=solicitud_id, tipo="enviada")
    if solicitud.estado != "recibida":
        messages.error(request, "Primero se debe confirmar la recepción en esta tienda.")
    elif solicitud.recepcion_notificada:
        messages.info(request, "La recepción ya fue informada a la otra tienda.")
    else:
        notificar_recepcion(request, solicitud)
    return redirect("core:traspasos")


def stock_en_otra_tienda(codigo):
    datos = {"sucursal": sucursal_externa.nombre_sucursal(), "codigo": codigo, "stock": 0}
    try:
        respuesta = sucursal_externa.consultar_disponibilidad(codigo=codigo)
    except ErrorSucursal as falla:
        if falla.estado != 404:
            datos["error"] = falla.detalle
        return datos
    try:
        datos["stock"] = int(respuesta.get("stock") or 0)
    except (TypeError, ValueError):
        datos["stock"] = 0
    datos["nombre"] = respuesta.get("nombre", codigo)
    return datos


@require_POST
@login_required
@grupos_permitidos("Administrador")
@permission_required(("core.change_solicitudtraspaso", "core.change_producto"), raise_exception=True)
def traspaso_despachar(request, solicitud_id):
    with transaction.atomic():
        solicitud = get_object_or_404(
            SolicitudTraspaso.objects.select_for_update(), pk=solicitud_id, tipo="recibida"
        )
        if solicitud.estado != "pendiente":
            messages.error(request, "Solo se puede despachar una solicitud pendiente.")
            return redirect("core:traspasos")
        descontados = Producto.objects.filter(
            pk=solicitud.producto_id, stock__gte=solicitud.cantidad
        ).update(stock=F("stock") - solicitud.cantidad)
        if not descontados:
            messages.error(request, "No hay stock suficiente para despachar esta solicitud.")
            return redirect("core:traspasos")
        solicitud.estado = "despachada"
        solicitud.save(update_fields=["estado", "actualizada"])
    messages.success(
        request,
        f"Se despacharon {solicitud.cantidad} unidades de {solicitud.nombre_producto} a {solicitud.sucursal}.",
    )
    return redirect("core:traspasos")


@require_POST
@login_required
@grupos_permitidos("Administrador")
@permission_required("core.change_solicitudtraspaso", raise_exception=True)
def traspaso_rechazar(request, solicitud_id):
    solicitud = get_object_or_404(SolicitudTraspaso, pk=solicitud_id, tipo="recibida")
    if solicitud.estado != "pendiente":
        messages.error(request, "Solo se puede rechazar una solicitud pendiente.")
        return redirect("core:traspasos")
    solicitud.estado = "rechazada"
    solicitud.observacion = (
        request.POST.get("observacion", "").strip() or "Rechazada por la tienda."
    )[:255]
    solicitud.save(update_fields=["estado", "observacion", "actualizada"])
    messages.success(request, f"La solicitud {solicitud.pk} fue rechazada.")
    return redirect("core:traspasos")
