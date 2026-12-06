# SoundShop CL — Tienda musical

> **Evaluación 4.** SoundShop CL es el **Sistema B** de la integración entre tiendas. Agrega una API interna `/api/v0/` con JWT consumida por una aplicación React (`frontend/`) y una API de integración `/api/v1/` con la que intercambia stock y solicitudes de traspaso con la tienda del compañero (Sistema A). La instalación y la demostración están en la [sección 6](#6-evaluación-4-api-restful-jwt-react-e-integración).

La Evaluación 3 continúa la misma tienda de E2. Conserva el catálogo, las imágenes, los estilos, los diez modelos y el historial de migraciones, y utiliza **MySQL local** como base de datos, según la guía de E3. Esta etapa agrega un panel propio con autenticación de Django, gestión de productos, categorías, clientes, ventas y usuarios, y veinte consultas ORM del caso Tienda. Los formularios están escritos en HTML y se procesan en las vistas con `request.POST`, sin `forms.py` ni Django Admin.

## 1. Preparación del entorno y de MySQL

Abrir en Visual Studio Code la carpeta que contiene `manage.py`. Se requiere Python y un servidor **MySQL** local activo (verificado con MySQL Community Server 8.4 y `mysqlclient` 2.2.8, que se instala con `requirements.txt` sin compilar en Windows). La descarga del proyecto no incluye el servidor de base de datos, el entorno virtual, datos locales ni contraseñas.

La carga inicial utiliza datos de muestra definidos directamente, sin bibliotecas para generar personas ficticias. El resumen y los reportes calculan sus cifras desde los registros de MySQL; las ventas de demostración son datos locales y no forman parte de la descarga del repositorio.

En la terminal integrada seleccionar **Command Prompt / Símbolo del sistema (CMD)**. Los siguientes comandos corresponden a CMD; se ejecutan uno por uno:

```bat
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

En MySQL Workbench, o en la consola `mysql`, crear la base antes de aplicar las migraciones:

```sql
CREATE DATABASE soundshop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

En la misma terminal CMD donde está activo `venv`, indicar los datos de la conexión. Se sustituyen `USUARIO_MYSQL` y `CLAVE_MYSQL` por la cuenta de MySQL; es distinta de las cuentas que inician sesión en la tienda.

```bat
set MYSQL_DATABASE=soundshop
set MYSQL_HOST=127.0.0.1
set MYSQL_PORT=3306
set MYSQL_USER=USUARIO_MYSQL
set MYSQL_PASSWORD=CLAVE_MYSQL
```

Los valores duran mientras la terminal permanezca abierta y no se guardan en archivos publicados. Si no se indican, `settings.py` usa la base `soundshop` en `127.0.0.1:3306` con el usuario `root` sin clave. La conexión usa `utf8mb4`, modo estricto (`STRICT_TRANS_TABLES`) y la zona horaria `America/Santiago` para que los reportes por día, mes y año funcionen aunque MySQL no tenga cargadas sus tablas de zonas horarias, como ocurre en Windows. Para ejecutar las pruebas, la cuenta de MySQL necesita permiso para crear la base temporal `test_soundshop`.

## 2. Preparación y ejecución de la tienda

Con MySQL activo y las variables anteriores configuradas, ejecutar:

```bat
python manage.py migrate
python manage.py cargar_catalogo
python manage.py createsuperuser
python manage.py configurar_grupos
python manage.py runserver
```

`migrate` crea las tablas en la base MySQL aplicando el historial existente. No se vuelve a ejecutar `startproject` ni `startapp` al descargar un proyecto ya creado. `cargar_catalogo` incorpora los equipos y los registros ficticios relacionados sin sobrescribir los que ya fueron editados. Cada computador conserva sus datos en su propia base MySQL.

`createsuperuser` crea la primera cuenta de administración. Se eligen el nombre, correo y contraseña; la contraseña no aparece mientras se escribe. Esta cuenta ingresa al panel propio de E3. No se publica una contraseña administrativa predeterminada ni se habilita la ruta de Django Admin.

- Tienda: <http://127.0.0.1:8000/>.
- Panel propio: <http://127.0.0.1:8000/gestion/>.
- Inicio de sesión: <http://127.0.0.1:8000/login/>.

El grupo **Administrador** tiene acceso completo a productos, categorías, clientes, ventas, detalles y cuentas de usuario. El grupo **Operador** puede consultar el catálogo, categorías, clientes, ventas y reportes; también puede crear y editar clientes, ventas y sus detalles. Los cambios del catálogo, las eliminaciones y la gestión de usuarios quedan reservados al Administrador. Las cuentas nuevas creadas desde el panel reciben el grupo Operador. Las contraseñas se guardan con el sistema de Django, nunca como texto legible.

`configurar_grupos` crea los dos grupos y asigna sus permisos nativos de Django: consultar, crear, modificar y eliminar. Administrador recibe esos permisos para las cinco entidades principales de Tienda y las cuentas de usuario. Operador recibe consulta para las cinco entidades y creación y modificación para clientes, ventas y detalles. Los permisos de la aplicación se identifican con `core`, por ejemplo, `core.add_producto`; los de cuentas utilizan `auth`, por ejemplo, `auth.change_user`.

El comando asigna Administrador a los superusuarios activos y Operador a las cuentas activas sin grupo. Puede ejecutarse nuevamente en una base ya preparada y conserva las contraseñas. Al actualizar una copia existente se ejecuta `python manage.py configurar_grupos` para preparar los permisos. La primera cuenta creada con `createsuperuser` puede acceder al panel para preparar el proyecto.

Desde Usuarios, el Administrador puede editar, desactivar o eliminar otras cuentas. Desactivar conserva la cuenta sin permitir su acceso; eliminar la borra después de confirmar mediante POST. El usuario no puede desactivar ni eliminar su propia cuenta durante la gestión. Los clientes y las ventas son registros comerciales independientes y se conservan al borrar una cuenta de acceso.

## 3. Continuidad del modelo de la tienda

Las ventas se almacenan en los modelos existentes `Boleta` y `DetalleBoleta`: corresponden a `Venta` y `DetalleVenta` del caso de la guía. El modelo de E3 incorpora RUT de cliente, fecha y hora de venta, estado, subtotal y total. Las longitudes y los importes de las entidades principales siguen el esquema de Tienda. `Producto.codigo` utiliza la columna `sku` y `Cliente.correo` la columna `email`; se conservan los nombres Python de E2 mediante `db_column`.

Cada detalle guarda `subtotal = cantidad × precio_unitario`. Al guardar o eliminar un detalle se actualiza y guarda el total de la venta. Registrar un producto en una venta descuenta su stock dentro de una transacción y solo si hay unidades suficientes; editar la cantidad o el producto ajusta la diferencia, y eliminar un detalle o la venta completa devuelve las unidades. El precio unitario histórico se conserva, por lo que cambiar el precio del catálogo no modifica ventas anteriores. Los estados Registrada, Pendiente y Finalizada permiten describir la venta; no ejecutan cobros ni cambian sus importes.

Las migraciones `0011` y `0012` completan los campos y trasladan los registros anteriores. Las ventas de E2 conservan su día y reciben las 00:00 como hora local; sus subtotales y totales se calculan a partir de los detalles existentes. El RUT es opcional y único cuando se informa; los clientes anteriores permanecen sin RUT hasta que se complete desde el panel.

El [diagrama de E3](docs/evaluacion-3/diagrama-base-datos.png) representa las diez tablas conservadas y sus campos actuales. También está disponible en [SVG](docs/evaluacion-3/diagrama-base-datos.svg) y como [editable de Excalidraw](docs/evaluacion-3/diagrama-base-datos.excalidraw). Los diagramas de `docs/evaluacion-2/` documentan la etapa anterior.

Los otros modelos heredados —marcas, proveedores, sucursales y compras a proveedores— se conservan como parte del proyecto anterior. El CRUD de E3 se concentra en las entidades del caso Tienda. Un producto, categoría o cliente utilizado en otros registros tiene protección de borrado; al eliminar una venta se eliminan sus detalles y se mantienen los productos y el cliente.

El carrito público conserva el recorrido anterior: su confirmación vacía la selección y no realiza cobros ni crea ventas. Las ventas persistentes de esta etapa se registran en el panel. E3 no agrega pagos reales, API ni JWT; la API REST con JWT se incorpora en E4 (sección 6).

## 4. Reportes comerciales y archivos de esta etapa

Los veinte reportes se abren desde **Reportes** dentro del panel y exigen iniciar sesión. Utilizan consultas ORM de Django con filtros, ordenamientos, conteos, sumas, promedios y agrupaciones. La [guía de consultas de E3](docs/evaluacion-3/README.md) identifica cada reporte y sus filtros. Cada reporte incluye **«Ver la consulta ORM y el SQL que genera Django»**, que muestra la expresión con `filter`, `annotate`, `order_by` o `aggregate` y la sentencia SQL que se ejecutó en MySQL.

El resumen del panel presenta gráficos de ingresos mensuales y de los cinco productos más vendidos del año seleccionado, junto con indicadores, accesos rápidos y un aviso de stock bajo. Los gráficos utilizan HTML y CSS, sin agregar librerías, y consultan los mismos registros de la tienda. Sus cifras se actualizan al volver a abrir el resumen después de modificar una venta o un producto; los meses sin ventas aparecen con cero.

Las pantallas del CRUD comparten animaciones breves en formularios, listados, indicadores, avisos y gráficos, junto con respuestas visuales de botones y campos. Se realizan con CSS y se desactivan cuando el sistema tiene activada la preferencia de reducir movimiento.

Los listados muestran el número de registros y distinguen entre una lista vacía y una búsqueda sin resultados. Productos permite combinar nombre, categoría, estado y existencias; el stock bajo comprende de una a cuatro unidades y los agotados tienen cero. Los filtros se pueden limpiar y se conservan al cambiar de página o categoría. Los formularios señalan los errores junto a cada campo, y la confirmación de eliminación muestra el registro y las consecuencias antes de enviar el POST.

El catálogo administrativo incluye accesos por categoría musical, botones de acción con iconos y avisos para productos sin foto, con stock bajo, agotados o desactivados. El formulario de producto está organizado por secciones y cuenta con una vista previa de fotografía, nombre, marca, categoría, código, precio y estado. La vista previa utiliza JavaScript del proyecto y solo refleja los campos que se están editando; los cambios se guardan al enviar el formulario.

```text
soundshop/settings.py            Conexión a MySQL y autenticación
soundshop/urls.py                Rutas del proyecto sin Django Admin
core/models.py                  Modelo de datos conservado de E2
core/migrations/                Historial conservado de E2
core/views.py                   Login, logout y CRUD con request.POST
core/decorators.py              Autorización reutilizable por grupos
core/context_processors.py      Perfil y acciones disponibles en la interfaz
core/reportes.py                Las veinte consultas ORM de Tienda
core/urls.py                    Rutas propias de la tienda y el panel
core/templates/core/e3/          Formularios y páginas del panel
static/css/gestion.css          Diseño propio del panel
core/tests.py                   Pruebas funcionales de E3
.vscode/tasks.json              Ejecución de tareas desde VS Code
```

Las páginas administrativas y las operaciones están protegidas con `login_required`, el decorador propio `grupos_permitidos` y los permisos nativos de Django. Los listados y borrados utilizan `permission_required`; los formularios comprueban `has_perm` para distinguir entre crear y modificar. Una cuenta autenticada sin perfil o sin el permiso requerido recibe HTTP 403. Las plantillas consultan `perms` para mostrar las acciones autorizadas, y la vista vuelve a comprobarlas para peticiones GET y POST. Cerrar sesión invalida el acceso y los formularios utilizan protección CSRF. El formulario de usuarios no permite otorgar privilegios administrativos a una cuenta nueva.

## 5. Comprobación y conservación de las entregas

Con MySQL activo y las variables configuradas, para revisar la configuración, comprobar que no faltan migraciones y ejecutar las pruebas en una base temporal de MySQL:

```bat
python manage.py check
python manage.py showmigrations core
python manage.py makemigrations core --check --dry-run
python manage.py test
```

Las pruebas crean y eliminan la base temporal `test_soundshop` y no modifican los registros de la base `soundshop`. Verifican sesiones, rutas protegidas, CRUD, validaciones, persistencia y resultados conocidos de los veinte reportes. No reemplazan la demostración presencial ni la explicación del código.

La rama `evaluacion-3` continúa el trabajo de `evaluacion-2`. La primera entrega se conserva en `evaluacion1` y la segunda en `evaluacion-2`; sus archivos e historiales no se sustituyen. Los materiales de `docs/evaluacion-2/`, los diagramas de flujo y los mockups anteriores permanecen como antecedentes de esas etapas. E2 utilizó SQLite y Django Admin como lo pedía esa etapa; desde E3 la base es MySQL y la instalación vigente es la descrita aquí.

La entrega de E3 se debe identificar con la rama y el hash del commit que efectivamente esté publicado en GitHub. Descargar o ejecutar el proyecto local no equivale a publicarlo ni a enviarlo a la plataforma.

## 6. Evaluación 4: API RESTful, JWT, React e integración

SoundShop CL corresponde al sistema **Sucursal** del caso y cumple el papel de **Sistema B**. La integración se realiza con otra tienda (Sistema A) mediante los servicios «Sucursal ↔ Otra Sucursal»: consulta de disponibilidad, solicitudes de traspaso y seguimiento de su estado. Ambas tiendas publican el mismo contrato, por lo que cada una es proveedora y cliente a la vez. El contrato para acordar con el compañero está en [docs/evaluacion-4/contrato-api-v1.md](docs/evaluacion-4/contrato-api-v1.md) y la documentación de endpoints y pruebas en [docs/evaluacion-4/E4_Documentacion_API_SoundShop.xlsx](docs/evaluacion-4/E4_Documentacion_API_SoundShop.xlsx).

### 6.1 Instalación del backend

Con `venv` activo, MySQL configurado como en la sección 1 y en la carpeta de `manage.py` (CMD):

```bat
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_catalogo
python manage.py configurar_grupos
python manage.py createsuperuser
python manage.py crear_cuenta_integracion tienda_a --nombre "Tienda A"
```

`requirements.txt` incluye `mysqlclient` y agrega Django REST Framework, `djangorestframework-simplejwt`, `django-cors-headers` y `requests`. `configurar_grupos` crea además el grupo **Sucursal externa**. `crear_cuenta_integracion` pide una clave (no se muestra) y crea la cuenta que usará la otra tienda para pedir su JWT; esa cuenta solo puede usar `/api/v1/` y no entra al panel ni al CRUD interno. El usuario y la clave se entregan al compañero por un medio privado.

### 6.2 Conexión con la tienda del compañero

Los datos de la otra tienda se configuran con variables de entorno antes de iniciar el servidor (CMD). Las IP son ejemplos: se usan las de cada computador en la misma red.

```bat
set SUCURSAL_EXTERNA_NOMBRE=Tienda A
set SUCURSAL_EXTERNA_URL=http://192.168.1.20:8000/api/v1
set SUCURSAL_EXTERNA_USUARIO=soundshop
set SUCURSAL_EXTERNA_CLAVE=clave-que-entregó-el-compañero
set SOUNDSHOP_HOSTS=192.168.1.10
python manage.py runserver 0.0.0.0:8001
```

| Variable | Uso |
| --- | --- |
| `SUCURSAL_EXTERNA_URL` | URL base de la API v1 de la otra tienda (sin `/` final). |
| `SUCURSAL_EXTERNA_USUARIO` y `SUCURSAL_EXTERNA_CLAVE` | Cuenta que el compañero creó en su sistema para SoundShop. |
| `SUCURSAL_EXTERNA_NOMBRE` | Nombre que muestra el panel. |
| `SOUNDSHOP_HOSTS` | IP propia para que el otro computador pueda llamar a este servidor (`ALLOWED_HOSTS`). |
| `SOUNDSHOP_SUCURSAL_NOMBRE` | Nombre propio en las respuestas JSON (por defecto `SoundShop CL`). |

Si Windows pregunta por el firewall al iniciar `runserver 0.0.0.0:8001`, se permite el acceso en redes privadas. Para probar en un solo computador se usa `http://127.0.0.1:8000/api/v1`.

### 6.3 Frontend React (`/api/v0/`)

En otra terminal:

```bat
cd frontend
npm install
copy .env.example .env
npm run dev
```

La aplicación abre en <http://localhost:5173> y usa `VITE_API_URL` (por defecto `http://127.0.0.1:8001/api/v0`). Se inicia sesión con una cuenta del panel: el Administrador puede listar, consultar, crear, editar (PUT), ajustar stock (PATCH) y eliminar; el Operador solo consulta y React oculta las acciones que el backend rechazaría con 403. Los tokens se guardan en `sessionStorage`; si el access vence, el servicio lo renueva con el refresh y, si no puede, vuelve al inicio de sesión con un aviso.

### 6.4 Endpoints

API interna (React ↔ Django), todos con `Authorization: Bearer <access>` salvo el login y el refresh:

| Método | Endpoint | Respuesta |
| --- | --- | --- |
| POST | `/api/v0/auth/login/` | 200 `{"access","refresh"}` · 401 |
| POST | `/api/v0/auth/refresh/` | 200 `{"access"}` · 401 |
| GET | `/api/v0/auth/me/` | 200 usuario, perfil y permisos |
| GET · POST | `/api/v0/productos/` | 200 lista (`?q=`, `?categoria=`) · 201 · 400 · 403 |
| GET · PUT · PATCH · DELETE | `/api/v0/productos/<id>/` | 200 · 204 · 400 · 403 · 404 · 409 |
| GET | `/api/v0/categorias/`, `/api/v0/marcas/`, `/api/v0/proveedores/` | 200 opciones del formulario |

API de integración, publicada por SoundShop y consumida desde la otra tienda (y la misma ruta en sentido inverso):

| Método | Endpoint | Propósito | Códigos |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/token/` | JWT de la cuenta de integración | 200 · 401 |
| GET | `/api/v1/productos/disponibilidad/` | Stock disponible (`?codigo=` o `?q=`) | 200 · 401 · 403 · 404 |
| POST | `/api/v1/solicitudes-traspaso/` | Registrar una solicitud de productos | 201 · 400 · 404 · 409 |
| GET | `/api/v1/solicitudes-traspaso/<id>/` | Consultar el estado de la solicitud | 200 · 404 |

### 6.5 Flujo de integración en el panel

**Gestión › Traspasos** reúne las dos direcciones:

1. **SoundShop como cliente.** «Consultar stock de Tienda A» llama a `GET /productos/disponibilidad/` de la otra tienda. «Solicitar» llama a `POST /solicitudes-traspaso/` y guarda la solicitud enviada con el número externo. «Consultar estado» llama a `GET /solicitudes-traspaso/<id>/`; cuando la otra tienda la despacha, «Confirmar recepción» suma las unidades al stock local una sola vez.
2. **SoundShop como proveedor.** Las solicitudes que llegan por `POST /api/v1/solicitudes-traspaso/` aparecen como recibidas. El Administrador las **despacha** (descuenta el stock en una transacción y solo si alcanza) o las **rechaza**. La otra tienda ve el cambio al consultar el estado.

El Operador puede ver los traspasos; las acciones quedan reservadas al Administrador.

### 6.6 Archivos de esta etapa

```text
api_v0/urls.py, views.py         Login JWT, sesión y CRUD de productos para React
api_v0/serializers.py           Validación y JSON de productos
api_v0/errores.py               Errores no controlados como JSON 500 sin datos internos
api_v1/urls.py, views.py         Servicios publicados para la otra tienda
api_v1/permisos.py              Permiso del grupo Sucursal externa
api_v1/serializers.py           Validación de solicitudes y JSON de respuesta
core/sucursal_externa.py        Cliente requests con JWT hacia la otra tienda
core/traspasos.py               Pantallas y acciones de traspasos del panel
core/models.py                  Modelo SolicitudTraspaso (migración 0013)
core/management/commands/       crear_cuenta_integracion y grupos actualizados
frontend/                       Aplicación React (Vite) conectada a /api/v0/
api_v0/tests.py, api_v1/tests.py Pruebas de la API, permisos e integración
docs/evaluacion-4/              Excel de endpoints y pruebas, y contrato v1
```

### 6.7 Comprobación

```bat
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Las pruebas (83 en total) usan la base temporal de MySQL `test_soundshop`. Las de `api_v1/tests.py` simulan las respuestas de la otra tienda; la demostración con el compañero se hace con los dos servidores reales.
