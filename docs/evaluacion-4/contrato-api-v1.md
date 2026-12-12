# Contrato de integración /api/v1/ entre tiendas

Acuerdo entre **SoundShop CL (Sistema B)** y **Sinewave Music Pro (Sistema A)**. Las dos tiendas publican estos mismos servicios y cada una consume los de la otra. Todo el intercambio es JSON y, salvo el token, exige `Authorization: Bearer <access>`.

## Datos que se intercambian

| Dato | Ejemplo | Detalle |
| --- | --- | --- |
| URL base | `http://192.168.1.10:8001/api/v1` | Cada tienda informa su IP y puerto. SoundShop usa el puerto 8001. |
| Cuenta de integración | usuario `tienda_a` en SoundShop, usuario `soundshop` en Sinewave Music Pro | Cada tienda crea en su sistema la cuenta para la otra y entrega la clave por un medio privado. |
| Código de producto | `SS-0003` | Identifica el producto en la tienda que lo publica. |
| Estados | `pendiente`, `despachada`, `rechazada`, `recibida` | Los tres primeros los decide la tienda que recibe la solicitud; `recibida` lo marca la confirmación de recepción de quien pidió. |

## 0. Obtener el token

`POST /api/v1/auth/token/`

```json
{"username": "tienda_a", "password": "••••"}
```

`200 OK`

```json
{"access": "<jwt>", "refresh": "<refresh>"}
```

Credenciales incorrectas: `401`. El cliente reutiliza el `access` y pide uno nuevo cuando recibe `401`.

## 1. Consultar disponibilidad

`GET /api/v1/productos/disponibilidad/` (opcional `?q=texto`)

`200 OK`

```json
{
  "sucursal": "SoundShop CL",
  "productos": [
    {"codigo": "SS-0001", "nombre": "Pulse X ANC", "marca": "SoundLab", "categoria": "Audífonos", "precio": 89990, "stock": 8, "disponible": true}
  ]
}
```

`GET /api/v1/productos/disponibilidad/?codigo=SS-0002`

`200 OK`

```json
{"sucursal": "SoundShop CL", "codigo": "SS-0002", "nombre": "Studio M40", "marca": "North Audio", "categoria": "Audífonos", "precio": 59990, "stock": 12, "disponible": true}
```

Código inexistente o producto desactivado: `404 {"detail": "..."}`.

## 2. Registrar una solicitud de traspaso

`POST /api/v1/solicitudes-traspaso/`

```json
{"codigo": "SS-0003", "cantidad": 2, "observacion": "Reposición por stock bajo"}
```

`201 Created`

```json
{
  "id": 2,
  "codigo": "SS-0003",
  "producto": "Orbit One",
  "cantidad": 2,
  "estado": "pendiente",
  "estado_texto": "Pendiente",
  "sucursal_solicitante": "Sinewave Music Pro",
  "observacion": "Reposición por stock bajo",
  "fecha": "2026-12-06T15:54:10-03:00",
  "actualizada": "2026-12-06T15:54:10-03:00"
}
```

| Caso | Respuesta |
| --- | --- |
| Falta `codigo` o `cantidad` < 1 | `400` con los campos a corregir |
| Código inexistente | `404 {"detail": "..."}` |
| Cantidad mayor al stock | `409 {"detail": "...", "codigo": "SS-0003", "stock": 5}` |
| Sin token / token inválido | `401` |
| Cuenta sin permiso de integración | `403` |

La solicitud queda pendiente; el stock se descuenta cuando la tienda proveedora la despacha.

## 3. Consultar el estado de la solicitud

`GET /api/v1/solicitudes-traspaso/2/`

`200 OK`: mismo JSON del punto 2 con el estado actual (`pendiente`, `despachada`, `rechazada` o `recibida`). Una solicitud de otra cuenta o inexistente responde `404`.

## 4. Confirmar la recepción

Cuando la tienda que pidió recibe las unidades despachadas, avisa a la tienda que las envió.

`POST /api/v1/confirmaciones-recepcion/`

```json
{"solicitud_id": 2, "observacion": "Recibidas 2 unidades."}
```

`201 Created`: mismo JSON del punto 2 con `"estado": "recibida"`.

| Caso | Respuesta |
| --- | --- |
| La solicitud ya estaba confirmada | `200` con el mismo JSON (se puede repetir sin efectos) |
| Falta `solicitud_id` o no es un entero positivo | `400` con los campos a corregir |
| La solicitud no existe o la creó otra cuenta | `404` |
| La solicitud todavía no está despachada (pendiente o rechazada) | `409 {"detail": "...", "estado": "pendiente"}` |

## Campos mínimos que SoundShop lee de la otra tienda

Para que el cliente de SoundShop funcione, la API de la otra tienda debe entregar al menos:

- Token: `access`.
- Disponibilidad (lista): `productos[]` con `codigo`, `nombre`, `precio`, `stock`.
- Disponibilidad por código: `codigo`, `nombre`, `stock`.
- Solicitud creada: `id` (entero) y `estado`.
- Estado de la solicitud: `estado` y, si existe, `observacion`.
- Confirmación de recepción: cualquier respuesta `200` o `201`.
