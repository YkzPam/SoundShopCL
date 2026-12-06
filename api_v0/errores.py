import logging

from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework.views import exception_handler

registro = logging.getLogger("soundshop.api")

MENSAJES_JWT = {
    "no_active_account": "No existe una cuenta activa con ese usuario y contraseña.",
    "token_not_valid": "El token no es válido o ya expiró. Inicia sesión nuevamente.",
    "bad_authorization_header": "La cabecera Authorization debe tener la forma: Bearer <token>.",
    "user_not_found": "El usuario del token no existe.",
    "user_inactive": "El usuario del token está desactivado.",
    "password_changed": "La contraseña cambió. Inicia sesión nuevamente.",
}


def codigo_error(exc):
    if isinstance(exc.detail, dict):
        return str(exc.detail.get("code", ""))
    return exc.get_codes()


def manejar_error(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is None:
        registro.error("Error no controlado en la API", exc_info=exc)
        return Response({"detail": "Error interno del servidor. Intenta nuevamente."}, status=500)
    if isinstance(exc, AuthenticationFailed):
        codigo = codigo_error(exc)
        if codigo in MENSAJES_JWT:
            respuesta.data = {"detail": MENSAJES_JWT[codigo], "code": codigo}
    return respuesta
