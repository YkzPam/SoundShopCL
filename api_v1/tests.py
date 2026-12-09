from io import StringIO
from unittest.mock import Mock, patch

import requests
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core import sucursal_externa
from core.models import (
    Boleta,
    Categoria,
    Cliente,
    DetalleBoleta,
    Marca,
    Producto,
    Proveedor,
    SolicitudTraspaso,
    Sucursal,
)

CLAVE = "Madera!Sonido9f2026"
SUCURSAL = {
    "NOMBRE": "Tienda A",
    "URL": "http://tienda-a.test/api/v1",
    "USUARIO": "soundshop",
    "CLAVE": "clave-de-prueba",
}


def respuesta_http(estado, datos):
    respuesta = Mock()
    respuesta.status_code = estado
    respuesta.json.return_value = datos
    return respuesta


class ProveedorV1Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("configurar_grupos", stdout=StringIO())
        call_command(
            "crear_cuenta_integracion", "tienda_a", "--nombre", "Tienda A", "--clave", CLAVE,
            stdout=StringIO(),
        )
        call_command(
            "crear_cuenta_integracion", "tienda_c", "--nombre", "Tienda C", "--clave", CLAVE,
            stdout=StringIO(),
        )
        cls.operador = User.objects.create_user("operador", password=CLAVE)
        cls.operador.groups.add(Group.objects.get(name="Operador"))
        categoria = Categoria.objects.create(nombre="Audio", slug="audio")
        marca = Marca.objects.create(nombre="SoundLab")
        proveedor = Proveedor.objects.create(nombre="Distribuidor", correo="d@example.test")
        cls.producto = Producto.objects.create(
            codigo="SS-0001",
            nombre="Pulse X",
            descripcion="Audífonos",
            precio=89990,
            stock=8,
            categoria=categoria,
            marca=marca,
            proveedor=proveedor,
        )
        Producto.objects.create(
            codigo="SS-0099",
            nombre="Producto oculto",
            descripcion="Desactivado",
            precio=1000,
            stock=3,
            categoria=categoria,
            marca=marca,
            proveedor=proveedor,
            activo=False,
        )

    def setUp(self):
        self.api = APIClient()

    def autenticar(self, username):
        respuesta = self.api.post(
            "/api/v1/auth/token/", {"username": username, "password": CLAVE}, format="json"
        )
        self.assertEqual(respuesta.status_code, 200)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {respuesta.json()['access']}")

    def test_sin_token_responde_401(self):
        self.assertEqual(self.api.get("/api/v1/productos/disponibilidad/").status_code, 401)
        self.assertEqual(
            self.api.post("/api/v1/solicitudes-traspaso/", {}, format="json").status_code, 401
        )

    def test_cuenta_interna_sin_permiso_responde_403(self):
        self.autenticar("operador")
        self.assertEqual(self.api.get("/api/v1/productos/disponibilidad/").status_code, 403)

    def test_disponibilidad_lista_solo_productos_activos(self):
        self.autenticar("tienda_a")
        datos = self.api.get("/api/v1/productos/disponibilidad/").json()
        self.assertEqual(datos["sucursal"], "SoundShop CL")
        self.assertEqual([p["codigo"] for p in datos["productos"]], ["SS-0001"])
        self.assertEqual(datos["productos"][0]["stock"], 8)

    def test_disponibilidad_por_codigo(self):
        self.autenticar("tienda_a")
        respuesta = self.api.get("/api/v1/productos/disponibilidad/", {"codigo": "ss-0001"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["nombre"], "Pulse X")
        self.assertTrue(respuesta.json()["disponible"])
        no_existe = self.api.get("/api/v1/productos/disponibilidad/", {"codigo": "NO-EXISTE"})
        self.assertEqual(no_existe.status_code, 404)

    def test_registrar_y_consultar_solicitud(self):
        self.autenticar("tienda_a")
        respuesta = self.api.post(
            "/api/v1/solicitudes-traspaso/",
            {"codigo": "SS-0001", "cantidad": 3, "observacion": "Reposición"},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos["estado"], "pendiente")
        self.assertEqual(datos["sucursal_solicitante"], "Tienda A")
        solicitud = SolicitudTraspaso.objects.get(pk=datos["id"])
        self.assertEqual(solicitud.tipo, "recibida")
        self.assertEqual(Producto.objects.get(pk=self.producto.pk).stock, 8)

        detalle = self.api.get(f"/api/v1/solicitudes-traspaso/{datos['id']}/")
        self.assertEqual(detalle.status_code, 200)
        self.assertEqual(detalle.json()["cantidad"], 3)

        self.autenticar("tienda_c")
        ajena = self.api.get(f"/api/v1/solicitudes-traspaso/{datos['id']}/")
        self.assertEqual(ajena.status_code, 404)

    def test_confirmacion_de_recepcion(self):
        self.autenticar("tienda_a")
        creada = self.api.post(
            "/api/v1/solicitudes-traspaso/", {"codigo": "SS-0001", "cantidad": 2}, format="json"
        ).json()
        pendiente = self.api.post(
            "/api/v1/confirmaciones-recepcion/", {"solicitud_id": creada["id"]}, format="json"
        )
        self.assertEqual(pendiente.status_code, 409)
        SolicitudTraspaso.objects.filter(pk=creada["id"]).update(estado="despachada")
        confirmada = self.api.post(
            "/api/v1/confirmaciones-recepcion/",
            {"solicitud_id": creada["id"], "observacion": "Llegó completo"},
            format="json",
        )
        self.assertEqual(confirmada.status_code, 201)
        self.assertEqual(confirmada.json()["estado"], "recibida")
        self.assertEqual(SolicitudTraspaso.objects.get(pk=creada["id"]).observacion, "Llegó completo")
        repetida = self.api.post(
            "/api/v1/confirmaciones-recepcion/", {"solicitud_id": creada["id"]}, format="json"
        )
        self.assertEqual(repetida.status_code, 200)
        invalida = self.api.post("/api/v1/confirmaciones-recepcion/", {"solicitud_id": 0}, format="json")
        self.assertEqual(invalida.status_code, 400)
        self.autenticar("tienda_c")
        ajena = self.api.post(
            "/api/v1/confirmaciones-recepcion/", {"solicitud_id": creada["id"]}, format="json"
        )
        self.assertEqual(ajena.status_code, 404)

    def test_validaciones_de_la_solicitud(self):
        self.autenticar("tienda_a")
        invalida = self.api.post(
            "/api/v1/solicitudes-traspaso/", {"codigo": "", "cantidad": 0}, format="json"
        )
        self.assertEqual(invalida.status_code, 400)
        self.assertIn("codigo", invalida.json())
        self.assertIn("cantidad", invalida.json())
        inexistente = self.api.post(
            "/api/v1/solicitudes-traspaso/", {"codigo": "SS-0099", "cantidad": 1}, format="json"
        )
        self.assertEqual(inexistente.status_code, 404)
        excedida = self.api.post(
            "/api/v1/solicitudes-traspaso/", {"codigo": "SS-0001", "cantidad": 50}, format="json"
        )
        self.assertEqual(excedida.status_code, 409)
        self.assertEqual(excedida.json()["stock"], 8)
        self.assertFalse(SolicitudTraspaso.objects.exists())


@override_settings(SUCURSAL_EXTERNA=SUCURSAL)
class TraspasosPanelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("configurar_grupos", stdout=StringIO())
        cls.admin = User.objects.create_user("administracion", password=CLAVE)
        cls.admin.groups.add(Group.objects.get(name="Administrador"))
        cls.operador = User.objects.create_user("operador", password=CLAVE)
        cls.operador.groups.add(Group.objects.get(name="Operador"))
        categoria = Categoria.objects.create(nombre="Audio", slug="audio")
        marca = Marca.objects.create(nombre="SoundLab")
        proveedor = Proveedor.objects.create(nombre="Distribuidor", correo="d@example.test")
        cls.producto = Producto.objects.create(
            codigo="SS-0001",
            nombre="Pulse X",
            descripcion="Audífonos",
            precio=89990,
            stock=8,
            categoria=categoria,
            marca=marca,
            proveedor=proveedor,
        )

    def setUp(self):
        sucursal_externa.token_actual["access"] = None
        self.client.force_login(self.admin)

    def test_despachar_descuenta_stock_una_vez(self):
        solicitud = SolicitudTraspaso.objects.create(
            tipo="recibida", sucursal="Tienda A", producto=self.producto,
            codigo="SS-0001", nombre_producto="Pulse X", cantidad=5,
        )
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/despachar/")
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/despachar/")
        solicitud.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(solicitud.estado, "despachada")
        self.assertEqual(self.producto.stock, 3)

    def test_despachar_sin_stock_suficiente_no_cambia_nada(self):
        solicitud = SolicitudTraspaso.objects.create(
            tipo="recibida", sucursal="Tienda A", producto=self.producto,
            codigo="SS-0001", nombre_producto="Pulse X", cantidad=20,
        )
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/despachar/")
        solicitud.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(solicitud.estado, "pendiente")
        self.assertEqual(self.producto.stock, 8)

    def test_rechazar_solicitud(self):
        solicitud = SolicitudTraspaso.objects.create(
            tipo="recibida", sucursal="Tienda A", producto=self.producto,
            codigo="SS-0001", nombre_producto="Pulse X", cantidad=1,
        )
        self.client.post(
            f"/gestion/traspasos/{solicitud.pk}/rechazar/", {"observacion": "Sin unidades"}
        )
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "rechazada")
        self.assertEqual(solicitud.observacion, "Sin unidades")

    def test_operador_solo_consulta_traspasos(self):
        self.client.force_login(self.operador)
        self.assertEqual(self.client.get("/gestion/traspasos/").status_code, 200)
        solicitud = SolicitudTraspaso.objects.create(
            tipo="recibida", sucursal="Tienda A", producto=self.producto,
            codigo="SS-0001", nombre_producto="Pulse X", cantidad=1,
        )
        respuesta = self.client.post(f"/gestion/traspasos/{solicitud.pk}/despachar/")
        self.assertEqual(respuesta.status_code, 403)

    @patch("core.sucursal_externa.requests.get")
    @patch("core.sucursal_externa.requests.post")
    def test_consultar_stock_de_la_otra_tienda(self, post, get):
        post.return_value = respuesta_http(200, {"access": "abc", "refresh": "def"})
        get.return_value = respuesta_http(
            200,
            {"sucursal": "Tienda A", "productos": [
                {"codigo": "TA-01", "nombre": "Guitarra", "marca": "Fender", "precio": 300000, "stock": 4}
            ]},
        )
        respuesta = self.client.get("/gestion/traspasos/otra-tienda/")
        self.assertContains(respuesta, "Guitarra")
        self.assertContains(respuesta, "$300.000")
        argumentos = get.call_args
        self.assertEqual(argumentos.args[0], "http://tienda-a.test/api/v1/productos/disponibilidad/")
        self.assertEqual(argumentos.kwargs["headers"]["Authorization"], "Bearer abc")

    @patch("core.sucursal_externa.requests.get")
    @patch("core.sucursal_externa.requests.post")
    def test_solicitar_actualizar_y_recibir_traspaso(self, post, get):
        get.return_value = respuesta_http(
            200, {"sucursal": "Tienda A", "codigo": "TA-01", "nombre": "Pulse X", "stock": 4}
        )
        post.side_effect = [
            respuesta_http(200, {"access": "abc", "refresh": "def"}),
            respuesta_http(201, {"id": 77, "estado": "pendiente", "producto": "Pulse X"}),
        ]
        self.client.post(
            "/gestion/traspasos/solicitar/",
            {"codigo": "TA-01", "producto": self.producto.pk, "cantidad": "2"},
        )
        solicitud = SolicitudTraspaso.objects.get(tipo="enviada")
        self.assertEqual(solicitud.id_externo, 77)
        self.assertEqual(post.call_args.kwargs["json"]["cantidad"], 2)

        get.return_value = respuesta_http(200, {"id": 77, "estado": "despachada"})
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/actualizar/")
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "despachada")

        post.side_effect = [respuesta_http(201, {"id": 77, "estado": "recibida"})]
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/recibir/")
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/recibir/")
        solicitud.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(solicitud.estado, "recibida")
        self.assertTrue(solicitud.recepcion_notificada)
        self.assertEqual(self.producto.stock, 10)
        self.assertEqual(post.call_args.args[0], "http://tienda-a.test/api/v1/confirmaciones-recepcion/")
        self.assertEqual(post.call_args.kwargs["json"]["solicitud_id"], 77)

    @patch("core.sucursal_externa.requests.post")
    def test_aviso_de_recepcion_fallido_se_puede_reintentar(self, post):
        solicitud = SolicitudTraspaso.objects.create(
            tipo="enviada", sucursal="Tienda A", producto=self.producto, codigo="TA-01",
            nombre_producto="Pulse X", cantidad=2, estado="despachada", id_externo=5,
        )
        post.side_effect = [respuesta_http(200, {"access": "abc"}), requests.ConnectionError("sin red")]
        respuesta = self.client.post(f"/gestion/traspasos/{solicitud.pk}/recibir/", follow=True)
        self.assertContains(respuesta, "No se pudo avisar la recepción")
        solicitud.refresh_from_db()
        self.producto.refresh_from_db()
        self.assertEqual(solicitud.estado, "recibida")
        self.assertFalse(solicitud.recepcion_notificada)
        self.assertEqual(self.producto.stock, 10)
        self.assertContains(self.client.get("/gestion/traspasos/"), "Avisar recepción")

        post.side_effect = [respuesta_http(201, {"id": 5, "estado": "recibida"})]
        self.client.post(f"/gestion/traspasos/{solicitud.pk}/notificar/")
        solicitud.refresh_from_db()
        self.assertTrue(solicitud.recepcion_notificada)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)

    @patch("core.sucursal_externa.requests.get")
    @patch("core.sucursal_externa.requests.post")
    def test_venta_sin_stock_ofrece_la_otra_tienda(self, post, get):
        post.return_value = respuesta_http(200, {"access": "abc"})
        cliente = Cliente.objects.create(nombre="Ana", correo="ana@example.test")
        sucursal = Sucursal.objects.create(nombre="Centro", direccion="Calle 1", comuna="Santiago")
        venta = Boleta.objects.create(numero=80, cliente=cliente, sucursal=sucursal)
        get.return_value = respuesta_http(
            200, {"sucursal": "Tienda A", "codigo": "SS-0001", "nombre": "Pulse X", "stock": 4}
        )
        respuesta = self.client.post(
            f"/gestion/ventas/{venta.pk}/productos/agregar/",
            {"producto": self.producto.pk, "cantidad": "20", "precio_unitario": "89990"},
        )
        self.assertIn("cantidad", respuesta.context["errores"])
        self.assertEqual(respuesta.context["otra_tienda"]["stock"], 4)
        self.assertContains(respuesta, "Solicitar traspaso a Tienda A")
        self.assertContains(respuesta, "/gestion/traspasos/solicitar/?codigo=SS-0001")
        self.assertFalse(DetalleBoleta.objects.filter(boleta=venta).exists())

        get.return_value = respuesta_http(404, {"detail": "No existe"})
        respuesta = self.client.post(
            f"/gestion/ventas/{venta.pk}/productos/agregar/",
            {"producto": self.producto.pk, "cantidad": "20", "precio_unitario": "89990"},
        )
        self.assertContains(respuesta, "Tienda A tampoco tiene unidades disponibles")

    @patch("core.sucursal_externa.requests.get")
    @patch("core.sucursal_externa.requests.post")
    def test_token_vencido_se_renueva_una_vez(self, post, get):
        post.return_value = respuesta_http(200, {"access": "nuevo"})
        sucursal_externa.token_actual["access"] = "vencido"
        get.side_effect = [
            respuesta_http(401, {"detail": "Token vencido"}),
            respuesta_http(200, {"sucursal": "Tienda A", "productos": []}),
        ]
        datos = sucursal_externa.consultar_disponibilidad()
        self.assertEqual(datos["productos"], [])
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer nuevo")

    @patch("core.sucursal_externa.requests.post")
    def test_errores_de_la_otra_tienda_se_informan(self, post):
        post.side_effect = requests.ConnectionError("sin red")
        respuesta = self.client.get("/gestion/traspasos/otra-tienda/")
        self.assertContains(respuesta, "No fue posible conectar con Tienda A")
        post.side_effect = None
        post.return_value = respuesta_http(401, {"detail": "Credenciales"})
        respuesta = self.client.get("/gestion/traspasos/otra-tienda/")
        self.assertContains(respuesta, "rechazó el usuario o la clave")

    @patch("core.sucursal_externa.requests.get")
    @patch("core.sucursal_externa.requests.post")
    def test_otra_tienda_sin_servicio_responde_503(self, post, get):
        post.return_value = respuesta_http(200, {"access": "abc"})
        get.side_effect = requests.ConnectionError("sin red")
        with self.assertRaises(sucursal_externa.ErrorSucursal) as falla:
            sucursal_externa.consultar_disponibilidad()
        self.assertEqual(falla.exception.estado, 503)
        self.assertIn("No fue posible conectar con Tienda A", falla.exception.detalle)

        get.side_effect = None
        get.return_value = respuesta_http(200, None)
        get.return_value.json.side_effect = requests.exceptions.JSONDecodeError("Expecting value", "", 0)
        with self.assertRaises(sucursal_externa.ErrorSucursal) as falla:
            sucursal_externa.consultar_disponibilidad()
        self.assertEqual(falla.exception.estado, 503)
        self.assertIn("no es JSON válido", falla.exception.detalle)
