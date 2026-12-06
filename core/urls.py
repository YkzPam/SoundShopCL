from django.urls import path

from . import views, reportes, traspasos

app_name = "core"
urlpatterns = [
    # Tienda pública
    path("", views.inicio, name="inicio"),
    path("productos/", views.catalogo, name="catalogo"),
    path("productos/<int:producto_id>/", views.detalle_producto, name="detalle_producto"),
    path("categorias/", views.categorias, name="categorias"),
    path("nosotros/", views.nosotros, name="nosotros"),
    # Acceso y cuenta
    path("login/", views.login, name="login"),
    path("gestion/ingresar/", views.login, {"acceso_admin": True}, name="login_admin"),
    path("registro/", views.registro, name="registro"),
    path("cuenta/", views.cliente, name="cliente"),
    path("cuenta/salir/", views.salir, name="salir"),
    # Carrito
    path("carrito/", views.carrito, name="carrito"),
    path("carrito/agregar/<int:producto_id>/", views.agregar_carrito, name="agregar_carrito"),
    path("carrito/quitar/<int:producto_id>/", views.quitar_carrito, name="quitar_carrito"),
    path("carrito/confirmar/", views.confirmar, name="confirmar"),
    # Resumen
    path("gestion/", views.gestion, name="gestion"),
    # Productos
    path("gestion/productos/", views.gestion_productos, name="gestion_productos"),
    path("gestion/productos/nuevo/", views.producto_formulario, name="producto_nuevo"),
    path("gestion/productos/<int:producto_id>/", views.producto_formulario, name="producto_editar"),
    path(
        "gestion/productos/<int:producto_id>/eliminar/",
        views.producto_eliminar,
        name="producto_eliminar",
    ),
    # Usuarios
    path("gestion/usuarios/", views.gestion_usuarios, name="gestion_usuarios"),
    path("gestion/usuarios/nuevo/", views.usuario_formulario, name="usuario_nuevo"),
    path(
        "gestion/usuarios/<int:usuario_id>/editar/", views.usuario_formulario, name="usuario_editar"
    ),
    path(
        "gestion/usuarios/<int:usuario_id>/desactivar/",
        views.usuario_desactivar,
        name="usuario_desactivar",
    ),
    path(
        "gestion/usuarios/<int:usuario_id>/eliminar/",
        views.usuario_eliminar,
        name="usuario_eliminar",
    ),
    # Categorías
    path("gestion/categorias/", views.gestion_categorias, name="gestion_categorias"),
    path("gestion/categorias/nueva/", views.categoria_formulario, name="categoria_nueva"),
    path(
        "gestion/categorias/<int:categoria_id>/editar/",
        views.categoria_formulario,
        name="categoria_editar",
    ),
    path(
        "gestion/categorias/<int:categoria_id>/eliminar/",
        views.categoria_eliminar,
        name="categoria_eliminar",
    ),
    # Clientes
    path("gestion/clientes/", views.gestion_clientes, name="gestion_clientes"),
    path("gestion/clientes/nuevo/", views.cliente_formulario, name="cliente_nuevo"),
    path(
        "gestion/clientes/<int:cliente_id>/editar/", views.cliente_formulario, name="cliente_editar"
    ),
    path(
        "gestion/clientes/<int:cliente_id>/eliminar/",
        views.cliente_eliminar,
        name="cliente_eliminar",
    ),
    # Ventas y detalles
    path("gestion/ventas/", views.gestion_ventas, name="gestion_ventas"),
    path("gestion/ventas/nueva/", views.venta_formulario, name="venta_nueva"),
    path("gestion/ventas/<int:venta_id>/", views.venta_detalle, name="venta_detalle"),
    path("gestion/ventas/<int:venta_id>/editar/", views.venta_formulario, name="venta_editar"),
    path("gestion/ventas/<int:venta_id>/eliminar/", views.venta_eliminar, name="venta_eliminar"),
    path(
        "gestion/ventas/<int:venta_id>/productos/agregar/",
        views.detalle_formulario,
        name="detalle_nuevo",
    ),
    path(
        "gestion/ventas/<int:venta_id>/productos/<int:detalle_id>/editar/",
        views.detalle_formulario,
        name="detalle_editar",
    ),
    path(
        "gestion/ventas/<int:venta_id>/productos/<int:detalle_id>/eliminar/",
        views.detalle_eliminar,
        name="detalle_eliminar",
    ),
    # Reportes ORM
    path("gestion/reportes/", reportes.reportes, name="reportes"),
    path("gestion/traspasos/", traspasos.traspasos, name="traspasos"),
    path("gestion/traspasos/otra-tienda/", traspasos.otra_tienda, name="otra_tienda"),
    path("gestion/traspasos/solicitar/", traspasos.traspaso_solicitar, name="traspaso_solicitar"),
    path(
        "gestion/traspasos/<int:solicitud_id>/actualizar/",
        traspasos.traspaso_actualizar,
        name="traspaso_actualizar",
    ),
    path(
        "gestion/traspasos/<int:solicitud_id>/recibir/",
        traspasos.traspaso_recibir,
        name="traspaso_recibir",
    ),
    path(
        "gestion/traspasos/<int:solicitud_id>/notificar/",
        traspasos.traspaso_notificar,
        name="traspaso_notificar",
    ),
    path(
        "gestion/traspasos/<int:solicitud_id>/despachar/",
        traspasos.traspaso_despachar,
        name="traspaso_despachar",
    ),
    path(
        "gestion/traspasos/<int:solicitud_id>/rechazar/",
        traspasos.traspaso_rechazar,
        name="traspaso_rechazar",
    ),
]
