from io import StringIO

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import Boleta, Categoria, Cliente, DetalleBoleta, Marca, Producto, Proveedor, Sucursal

CLAVE = "Madera!Sonido9f2026"


class ApiV0Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("configurar_grupos", stdout=StringIO())
        cls.admin = User.objects.create_user("administracion", password=CLAVE)
        cls.admin.groups.add(Group.objects.get(name="Administrador"))
        cls.operador = User.objects.create_user("operador", password=CLAVE)
        cls.operador.groups.add(Group.objects.get(name="Operador"))
        cls.categoria = Categoria.objects.create(nombre="Audio", slug="audio")
        cls.marca = Marca.objects.create(nombre="SoundLab")
        cls.proveedor = Proveedor.objects.create(nombre="Distribuidor", correo="d@example.test")
        cls.producto = Producto.objects.create(
            codigo="SS-0001",
            nombre="Pulse X",
            descripcion="Audífonos",
            precio=89990,
            stock=8,
            categoria=cls.categoria,
            marca=cls.marca,
            proveedor=cls.proveedor,
        )

    def setUp(self):
        self.api = APIClient()

    def token(self, username):
        respuesta = self.api.post(
            "/api/v0/auth/login/", {"username": username, "password": CLAVE}, format="json"
        )
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.json()

    def autenticar(self, username):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token(username)['access']}")

    def datos_producto(self, **cambios):
        datos = {
            "codigo": "SS-0100",
            "nombre": "Studio M40",
            "descripcion": "Monitores cerrados",
            "precio": 59990,
            "stock": 12,
            "categoria": self.categoria.pk,
            "marca": self.marca.pk,
            "proveedor": self.proveedor.pk,
        }
        datos.update(cambios)
        return datos

    def test_login_entrega_access_y_refresh(self):
        tokens = self.token("administracion")
        self.assertIn("access", tokens)
        self.assertIn("refresh", tokens)

    def test_login_incorrecto_responde_401(self):
        respuesta = self.api.post(
            "/api/v0/auth/login/", {"username": "administracion", "password": "mala"}, format="json"
        )
        self.assertEqual(respuesta.status_code, 401)

    def test_mensajes_de_autenticacion_en_espanol(self):
        respuesta = self.api.post(
            "/api/v0/auth/login/", {"username": "operador", "password": "mala"}, format="json"
        )
        self.assertEqual(respuesta.json()["detail"], "No existe una cuenta activa con ese usuario y contraseña.")
        self.api.credentials(HTTP_AUTHORIZATION="Bearer token-falso")
        respuesta = self.api.get("/api/v0/productos/")
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.json()["code"], "token_not_valid")
        self.assertIn("no es válido", respuesta.json()["detail"])
        self.api.credentials()
        respuesta = self.api.post("/api/v0/auth/refresh/", {"refresh": "x.y.z"}, format="json")
        self.assertEqual(respuesta.status_code, 401)
        self.assertIn("no es válido", respuesta.json()["detail"])
        self.api.credentials(HTTP_AUTHORIZATION="Bearer")
        respuesta = self.api.get("/api/v0/productos/")
        self.assertEqual(respuesta.status_code, 401)
        self.assertIn("Bearer <token>", respuesta.json()["detail"])

    def test_refresh_renueva_el_access(self):
        refresh = self.token("administracion")["refresh"]
        respuesta = self.api.post("/api/v0/auth/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("access", respuesta.json())

    def test_sin_token_o_token_invalido_responde_401(self):
        self.assertEqual(self.api.get("/api/v0/productos/").status_code, 401)
        self.api.credentials(HTTP_AUTHORIZATION="Bearer token-falso")
        self.assertEqual(self.api.get("/api/v0/productos/").status_code, 401)

    def test_sesion_informa_usuario_y_permisos(self):
        self.autenticar("operador")
        datos = self.api.get("/api/v0/auth/me/").json()
        self.assertEqual(datos["username"], "operador")
        self.assertEqual(datos["rol"], "Operador")
        self.assertTrue(datos["permisos"]["ver"])
        self.assertFalse(datos["permisos"]["crear"])

    def test_listar_y_consultar_productos(self):
        self.autenticar("administracion")
        lista = self.api.get("/api/v0/productos/")
        self.assertEqual(lista.status_code, 200)
        self.assertEqual(lista.json()[0]["codigo"], "SS-0001")
        self.assertEqual(lista.json()[0]["marca_nombre"], "SoundLab")
        detalle = self.api.get(f"/api/v0/productos/{self.producto.pk}/")
        self.assertEqual(detalle.status_code, 200)
        self.assertEqual(detalle.json()["precio"], 89990)
        self.assertEqual(self.api.get("/api/v0/productos/9999/").status_code, 404)

    def test_crear_actualizar_y_eliminar_producto(self):
        self.autenticar("administracion")
        creado = self.api.post("/api/v0/productos/", self.datos_producto(), format="json")
        self.assertEqual(creado.status_code, 201)
        identificador = creado.json()["id"]
        self.assertTrue(Producto.objects.filter(codigo="SS-0100").exists())

        editado = self.api.put(
            f"/api/v0/productos/{identificador}/",
            self.datos_producto(nombre="Studio M40 Pro", precio=64990),
            format="json",
        )
        self.assertEqual(editado.status_code, 200)
        self.assertEqual(Producto.objects.get(pk=identificador).nombre, "Studio M40 Pro")

        parcial = self.api.patch(f"/api/v0/productos/{identificador}/", {"stock": 3}, format="json")
        self.assertEqual(parcial.status_code, 200)
        self.assertEqual(Producto.objects.get(pk=identificador).stock, 3)

        eliminado = self.api.delete(f"/api/v0/productos/{identificador}/")
        self.assertEqual(eliminado.status_code, 204)
        self.assertFalse(Producto.objects.filter(pk=identificador).exists())

    def test_datos_invalidos_responden_400_con_los_campos(self):
        self.autenticar("administracion")
        respuesta = self.api.post(
            "/api/v0/productos/", self.datos_producto(codigo="SS-0001", precio=-5), format="json"
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("codigo", respuesta.json())
        self.assertIn("precio", respuesta.json())

    def test_producto_con_ventas_no_se_elimina(self):
        cliente = Cliente.objects.create(nombre="Ana", correo="ana@example.test")
        sucursal = Sucursal.objects.create(nombre="Centro", direccion="Calle 1", comuna="Santiago")
        boleta = Boleta.objects.create(numero=1, cliente=cliente, sucursal=sucursal)
        DetalleBoleta.objects.create(
            boleta=boleta, producto=self.producto, cantidad=1, precio_unitario=89990
        )
        self.autenticar("administracion")
        respuesta = self.api.delete(f"/api/v0/productos/{self.producto.pk}/")
        self.assertEqual(respuesta.status_code, 409)
        self.assertTrue(Producto.objects.filter(pk=self.producto.pk).exists())

    def test_operador_consulta_pero_no_modifica(self):
        self.autenticar("operador")
        self.assertEqual(self.api.get("/api/v0/productos/").status_code, 200)
        self.assertEqual(
            self.api.post("/api/v0/productos/", self.datos_producto(), format="json").status_code,
            403,
        )
        self.assertEqual(self.api.delete(f"/api/v0/productos/{self.producto.pk}/").status_code, 403)
        self.assertTrue(Producto.objects.filter(pk=self.producto.pk).exists())

    def test_cuenta_de_integracion_no_usa_el_crud_interno(self):
        call_command(
            "crear_cuenta_integracion", "tienda_a", "--clave", CLAVE, stdout=StringIO()
        )
        self.autenticar("tienda_a")
        self.assertEqual(self.api.get("/api/v0/productos/").status_code, 403)

    def test_listas_para_el_formulario(self):
        self.autenticar("operador")
        self.assertEqual(self.api.get("/api/v0/categorias/").json()[0]["nombre"], "Audio")
        self.assertEqual(self.api.get("/api/v0/marcas/").json()[0]["nombre"], "SoundLab")
        self.assertEqual(self.api.get("/api/v0/proveedores/").json()[0]["nombre"], "Distribuidor")
