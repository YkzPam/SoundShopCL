import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler

registro = logging.getLogger("soundshop.api")


def manejar_error(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is None:
        registro.error("Error no controlado en la API", exc_info=exc)
        return Response({"detail": "Error interno del servidor. Intenta nuevamente."}, status=500)
    return respuesta
