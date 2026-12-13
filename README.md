# SoundShop CL — Evaluación 4: API RESTful con JWT, React e integración

SoundShop CL es una tienda musical desarrollada en Django con MySQL. En el caso semestral corresponde al sistema **Sucursal** y en esta evaluación cumple el papel de **Sistema B**: se integra con la tienda de un compañero (**Sistema A**) mediante API REST con autenticación JWT Bearer.

| Parte de la evaluación | Implementación en este repositorio |
| --- | --- |
| Frontend conectado a `/api/v0/` | Aplicación React en `frontend/` con inicio de sesión JWT y CRUD de productos. |
| API interna `/api/v0/` | `api_v0/`: login, renovación del token, sesión y CRUD de productos. |
| Rol Proveedor (4 servicios) | `api_v1/`: disponibilidad de productos, registro de solicitudes de traspaso, consulta de su estado y confirmación de recepción. |
| Rol Cliente (4 servicios) | `core/sucursal_externa.py` y `core/traspasos.py`: consumen los mismos cuatro servicios en la tienda del compañero (Sinewave Music Pro) desde el panel **Gestión › Traspasos**. |
| Documentación | `docs/evaluacion-4/`: Excel de endpoints y pruebas, contrato de la API v1 y evidencias. |

## 1. Requisitos

- Python 3.12 y un servidor **MySQL** local (verificado con MySQL Community Server 8.4).
- Node.js 20 o superior para la aplicación React.
- Comandos para **CMD** (Símbolo del sistema) en Visual Studio Code, desde la carpeta que contiene `manage.py`. Las mismas acciones están en `.vscode/tasks.json` como tareas «E4».

## 2. Backend Django

```bat
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

Crear la base en MySQL Workbench o en la consola `mysql`:

```sql
CREATE DATABASE soundshop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Indicar la conexión en la misma terminal (se reemplazan `USUARIO_MYSQL` y `CLAVE_MYSQL` por la cuenta de MySQL):

```bat
set MYSQL_DATABASE=soundshop
set MYSQL_HOST=127.0.0.1
set MYSQL_PORT=3306
set MYSQL_USER=USUARIO_MYSQL
set MYSQL_PASSWORD=CLAVE_MYSQL
```

Preparar la base y crear las cuentas:

```bat
python manage.py migrate
python manage.py cargar_catalogo
python manage.py createsuperuser
python manage.py configurar_grupos
python manage.py crear_cuenta_integracion tienda_a --nombre "Sinewave Music Pro"
python manage.py runserver 0.0.0.0:8001
```

- `cargar_catalogo` agrega los productos, categorías, marcas y registros de muestra.
- `configurar_grupos` crea los grupos **Administrador**, **Operador** y **Sucursal externa** con sus permisos nativos de Django.
- `crear_cuenta_integracion` pide una clave (no se muestra) y crea la cuenta que usará la otra tienda para obtener su JWT. Solo puede usar `/api/v1/`; no entra al panel ni al CRUD interno. El usuario y la clave se entregan al compañero por un medio privado.

La conexión usa `utf8mb4`, modo estricto y la zona horaria `America/Santiago` en `DATABASES`, para que los filtros por fecha funcionen aunque MySQL en Windows no tenga cargadas sus tablas de zonas horarias. El panel de la tienda queda en <http://127.0.0.1:8001/gestion/>.

## 3. Frontend React (Etapa 1)

En otra terminal:

```bat
cd frontend
npm install
copy .env.example .env
npm run dev
```

La aplicación abre en <http://localhost:5173> y llama a `VITE_API_URL` (por defecto `http://127.0.0.1:8001/api/v0`). Django permite ese origen con `django-cors-headers`.

Funcionalidad:

- Inicio de sesión con usuario y contraseña del panel: recibe `access` y `refresh` y los guarda en `sessionStorage`.
- Listado y búsqueda de productos, consulta por ID, creación (POST), edición completa (PUT), ajuste de stock (PATCH) y eliminación (DELETE).
- El Administrador puede modificar; el Operador solo consulta y no ve las acciones que el backend rechazaría con 403.
- Si el `access` vence, se renueva con el `refresh`; si no es posible, vuelve al inicio de sesión con un aviso.

| Situación | Código | Comportamiento en React |
| --- | --- | --- |
| Credenciales incorrectas | 401 | «Usuario o contraseña incorrectos.» |
| Sesión expirada o token inválido | 401 | Intenta renovar el token; si falla, pide iniciar sesión nuevamente. |
| Usuario sin permisos | 403 | «Acceso denegado…» |
| Producto inexistente | 404 | «El producto solicitado no existe.» |
| Datos inválidos | 400 | Muestra el error junto a cada campo. |
| Producto con ventas | 409 | Sugiere desactivarlo en lugar de eliminarlo. |
| Error interno | 500 | Mensaje general, sin detalles técnicos. |

### Endpoints `/api/v0/`

Todos exigen `Authorization: Bearer <access>`, salvo el login y la renovación.

| N.° | Método | Endpoint | Propósito | Código |
| --- | --- | --- | --- | --- |
| 1 | POST | `/api/v0/auth/login/` | Iniciar sesión y obtener el JWT | 200 · 401 |
| 2 | POST | `/api/v0/auth/refresh/` | Renovar el `access` | 200 · 401 |
| 3 | GET | `/api/v0/auth/me/` | Usuario autenticado, perfil y permisos | 200 |
| 4 | GET | `/api/v0/productos/` | Listar productos (`?q=`, `?categoria=`) | 200 |
| 5 | GET | `/api/v0/productos/<id>/` | Consultar un producto | 200 · 404 |
| 6 | POST | `/api/v0/productos/` | Crear producto | 201 · 400 · 403 |
| 7 | PUT | `/api/v0/productos/<id>/` | Actualizar todos los campos | 200 · 400 · 403 |
| 8 | PATCH | `/api/v0/productos/<id>/` | Actualizar algunos campos | 200 · 400 · 403 |
| 9 | DELETE | `/api/v0/productos/<id>/` | Eliminar producto | 204 · 403 · 409 |
| 10 | GET | `/api/v0/categorias/`, `/marcas/`, `/proveedores/` | Opciones del formulario | 200 |

## 4. Integración con la otra tienda (Etapa 2)

Las dos tiendas publican el mismo contrato ([docs/evaluacion-4/contrato-api-v1.md](docs/evaluacion-4/contrato-api-v1.md)), por lo que cada una es proveedora y cliente. El token se obtiene con `POST /api/v1/auth/token/` usando la cuenta de integración.

| Rol de SoundShop | Método | Endpoint | Propósito |
| --- | --- | --- | --- |
| Proveedor | GET | `/api/v1/productos/disponibilidad/` | Entregar el stock disponible (`?codigo=` o `?q=`). |
| Proveedor | POST | `/api/v1/solicitudes-traspaso/` | Registrar una solicitud de productos de la otra tienda (201 · 400 · 404 · 409). |
| Proveedor | GET | `/api/v1/solicitudes-traspaso/<id>/` | Informar el estado de la solicitud (pendiente, despachada, rechazada o recibida). |
| Proveedor | POST | `/api/v1/confirmaciones-recepcion/` | Registrar que la otra tienda recibió un traspaso despachado (201 · 200 · 400 · 404 · 409). |
| Cliente | GET | `<Sinewave>/api/v1/productos/disponibilidad/` | Ver el stock de la otra tienda antes de pedir. |
| Cliente | POST | `<Sinewave>/api/v1/solicitudes-traspaso/` | Pedir unidades a la otra tienda. |
| Cliente | GET | `<Sinewave>/api/v1/solicitudes-traspaso/<id>/` | Seguir el estado de la solicitud enviada. |
| Cliente | POST | `<Sinewave>/api/v1/confirmaciones-recepcion/` | Avisar a la otra tienda que llegaron las unidades. |

Datos de la tienda del compañero, antes de `runserver` (las IP son ejemplos de la red local):

```bat
set SUCURSAL_EXTERNA_NOMBRE=Sinewave Music Pro
set SUCURSAL_EXTERNA_URL=http://192.168.1.20:8000/api/v1
set SUCURSAL_EXTERNA_USUARIO=soundshop
set SUCURSAL_EXTERNA_CLAVE=clave-que-entregó-el-compañero
set SOUNDSHOP_HOSTS=192.168.1.10
```

`SOUNDSHOP_HOSTS` agrega la IP propia a `ALLOWED_HOSTS` para que el otro computador pueda llamar a este servidor. Si Windows pregunta por el firewall, se permite el acceso en redes privadas.

### Uso de las respuestas en el proyecto

En **Gestión › Traspasos**:

1. **Como cliente:** «Consultar stock de Sinewave Music Pro» muestra la disponibilidad de la otra tienda. «Solicitar» envía el POST y guarda la solicitud con el número que devolvió la otra tienda. «Consultar estado» hace el GET de seguimiento; cuando la solicitud está despachada, «Confirmar recepción» suma las unidades al stock local una sola vez y avisa a la otra tienda con `POST /confirmaciones-recepcion/`. Si la otra tienda no responde, el stock igual se suma y aparece «Avisar recepción» para reintentar.
2. **Como proveedor:** las solicitudes que llegan por la API aparecen como recibidas. El Administrador las despacha (descuenta el stock en una transacción y solo si alcanza) o las rechaza; la otra tienda ve el cambio al consultar el estado. Cuando ella confirma la recepción, la solicitud queda como «Recibida» con el aviso «Recepción confirmada por Sinewave Music Pro».
3. **En las ventas:** si al agregar un producto a una venta no hay stock suficiente, el formulario consulta la disponibilidad de ese código en la otra tienda, informa cuántas unidades tiene y ofrece «Solicitar traspaso».

### Seguridad

- JWT con `djangorestframework-simplejwt`: `access` de 15 minutos y `refresh` de 8 horas, prefijo `Bearer`.
- Sin token o con token inválido: 401. En `/api/v0/` se respetan los permisos nativos (`has_perm`); en `/api/v1/` solo entran cuentas del grupo **Sucursal externa** (`api_v1/permisos.py`); en ambos casos, sin permiso: 403.
- Las solicitudes se validan con serializers y cada tienda solo puede consultar las solicitudes que ella creó.
- El cliente reutiliza el token, lo renueva al recibir 401 y muestra en el panel los errores de conexión o credenciales sin detener la aplicación.

## 5. Documentación de la entrega

| Archivo | Contenido |
| --- | --- |
| [E4_Documentacion_API_SoundShop.xlsx](docs/evaluacion-4/E4_Documentacion_API_SoundShop.xlsx) | Endpoints `/api/v0/` y `/api/v1/` con métodos, parámetros, JWT, respuestas JSON y códigos; pruebas realizadas y registro del uso de IA. |
| [contrato-api-v1.md](docs/evaluacion-4/contrato-api-v1.md) | Contrato acordado con la otra tienda, con ejemplos JSON. |
| [evidencias/](docs/evaluacion-4/evidencias/) | Capturas de React (login, CRUD y errores), del flujo de traspasos en ambos sentidos y `respuestas-api.txt` con peticiones reales y sus códigos HTTP. Cada caso de prueba del Excel enlaza su evidencia. |

## 6. Estructura del proyecto

```text
soundshop/settings.py        MySQL, DRF, JWT, CORS y datos de la otra tienda
soundshop/urls.py            Rutas /api/v0/, /api/v1/ y del panel
api_v0/                      API interna para React (vistas, serializers, errores)
api_v1/                      Servicios publicados para la otra tienda
core/models.py               Modelos de la tienda y SolicitudTraspaso
core/sucursal_externa.py     Cliente HTTP con JWT hacia la otra tienda
core/traspasos.py            Pantallas y acciones de traspasos del panel
core/templates/core/e3/      Plantillas del panel, incluidas las de traspasos
frontend/                    Aplicación React (Vite)
```

## 7. Comprobación

Con MySQL activo y las variables configuradas:

```bat
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Las 88 pruebas usan la base temporal `test_soundshop`: API v0 (login, 401, 403, 404, 400, CRUD), API v1 (permisos, validaciones, 409 y confirmación de recepción) y el flujo de traspasos con respuestas simuladas de la otra tienda, incluido el 503 cuando la otra tienda no responde. La demostración de la integración se realiza con los dos servidores reales.
