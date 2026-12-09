import requests
from django.conf import settings

TIEMPO_ESPERA = 5
token_actual = {"access": None}


class ErrorSucursal(Exception):
    def __init__(self, estado, detalle):
        super().__init__(detalle)
        self.estado = estado
        self.detalle = detalle


def configuracion():
    return settings.SUCURSAL_EXTERNA


def nombre_sucursal():
    return configuracion()["NOMBRE"]


def leer_detalle(respuesta):
    try:
        datos = respuesta.json()
    except ValueError:
        return f"La otra tienda respondió con el código HTTP {respuesta.status_code}."
    if isinstance(datos, dict) and "detail" in datos:
        return str(datos["detail"])
    if isinstance(datos, dict):
        return " ".join(
            f"{campo}: {', '.join(map(str, errores)) if isinstance(errores, list) else errores}"
            for campo, errores in datos.items()
        )
    return str(datos)


def obtener_token(renovar=False):
    if token_actual["access"] and not renovar:
        return token_actual["access"]
    datos = configuracion()
    if not datos["USUARIO"] or not datos["CLAVE"]:
        raise ErrorSucursal(
            503,
            "Falta configurar SUCURSAL_EXTERNA_USUARIO y SUCURSAL_EXTERNA_CLAVE para conectarse con la otra tienda.",
        )
    respuesta = requests.post(
        f"{datos['URL']}/auth/token/",
        json={"username": datos["USUARIO"], "password": datos["CLAVE"]},
        timeout=TIEMPO_ESPERA,
    )
    if respuesta.status_code in (400, 401):
        token_actual["access"] = None
        raise ErrorSucursal(401, "La otra tienda rechazó el usuario o la clave de integración.")
    if respuesta.status_code != 200:
        raise ErrorSucursal(503, leer_detalle(respuesta))
    token_actual["access"] = respuesta.json()["access"]
    return token_actual["access"]


def enviar(metodo, url, datos, parametros, token):
    encabezados = {"Authorization": f"Bearer {token}"}
    if metodo == "GET":
        return requests.get(url, params=parametros, headers=encabezados, timeout=TIEMPO_ESPERA)
    return requests.post(url, json=datos, headers=encabezados, timeout=TIEMPO_ESPERA)


def solicitar(metodo, ruta, datos=None, parametros=None):
    url = f"{configuracion()['URL']}/{ruta}"
    try:
        respuesta = enviar(metodo, url, datos, parametros, obtener_token())
        if respuesta.status_code == 401:
            respuesta = enviar(metodo, url, datos, parametros, obtener_token(renovar=True))
        if respuesta.status_code == 401:
            raise ErrorSucursal(401, "La otra tienda no aceptó el token de integración.")
        if respuesta.status_code == 403:
            raise ErrorSucursal(403, "La otra tienda no autorizó a esta cuenta de integración.")
        if respuesta.status_code >= 400:
            raise ErrorSucursal(respuesta.status_code, leer_detalle(respuesta))
        return respuesta.json()
    except requests.exceptions.JSONDecodeError as error:
        raise ErrorSucursal(503, "La otra tienda entregó una respuesta que no es JSON válido.") from error
    except requests.RequestException as error:
        raise ErrorSucursal(
            503, f"No fue posible conectar con {nombre_sucursal()} en {configuracion()['URL']}."
        ) from error
    except KeyError as error:
        raise ErrorSucursal(503, "La otra tienda no entregó el token de acceso.") from error


def consultar_disponibilidad(codigo=None, busqueda=None):
    parametros = {}
    if codigo:
        parametros["codigo"] = codigo
    if busqueda:
        parametros["q"] = busqueda
    return solicitar("GET", "productos/disponibilidad/", parametros=parametros)


def crear_solicitud_traspaso(codigo, cantidad, observacion=""):
    return solicitar(
        "POST",
        "solicitudes-traspaso/",
        datos={"codigo": codigo, "cantidad": cantidad, "observacion": observacion},
    )


def consultar_solicitud_traspaso(id_externo):
    return solicitar("GET", f"solicitudes-traspaso/{id_externo}/")


def confirmar_recepcion(id_externo, observacion=""):
    return solicitar(
        "POST",
        "confirmaciones-recepcion/",
        datos={"solicitud_id": id_externo, "observacion": observacion},
    )
