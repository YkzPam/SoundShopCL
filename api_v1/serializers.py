from rest_framework import serializers

from core.models import SolicitudTraspaso


class SolicitudTraspasoEntradaSerializer(serializers.Serializer):
    codigo = serializers.CharField(max_length=50)
    cantidad = serializers.IntegerField(min_value=1, max_value=1000)
    observacion = serializers.CharField(max_length=255, required=False, allow_blank=True)


class ConfirmacionRecepcionSerializer(serializers.Serializer):
    solicitud_id = serializers.IntegerField(min_value=1)
    observacion = serializers.CharField(max_length=255, required=False, allow_blank=True)


class SolicitudTraspasoSerializer(serializers.ModelSerializer):
    estado_texto = serializers.CharField(source="get_estado_display", read_only=True)
    producto = serializers.CharField(source="nombre_producto", read_only=True)
    sucursal_solicitante = serializers.CharField(source="sucursal", read_only=True)

    class Meta:
        model = SolicitudTraspaso
        fields = [
            "id",
            "codigo",
            "producto",
            "cantidad",
            "estado",
            "estado_texto",
            "sucursal_solicitante",
            "observacion",
            "fecha",
            "actualizada",
        ]
