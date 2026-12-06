from datetime import date

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)

    def __str__(self):
        return self.nombre


class Marca(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    pais = models.CharField(max_length=60, blank=True)

    def __str__(self):
        return self.nombre


class Proveedor(models.Model):
    nombre = models.CharField(max_length=120)
    correo = models.EmailField()
    telefono = models.CharField(max_length=20, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "proveedores"

    def __str__(self):
        return self.nombre


class Sucursal(models.Model):
    nombre = models.CharField(max_length=80)
    direccion = models.CharField(max_length=180)
    comuna = models.CharField(max_length=60)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "sucursales"

    def __str__(self):
        return self.nombre


class Cliente(models.Model):
    rut = models.CharField(max_length=20, unique=True, null=True, blank=True)
    nombre = models.CharField(max_length=150)
    correo = models.EmailField(max_length=150, unique=True, db_column="email")
    telefono = models.CharField(max_length=30, blank=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    codigo = models.CharField(max_length=50, unique=True, db_column="sku")
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(max_length=500)
    precio = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(1)],
    )
    stock = models.PositiveIntegerField(default=0)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    marca = models.ForeignKey(Marca, on_delete=models.PROTECT)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT)
    imagen = models.CharField(max_length=200, blank=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Boleta(models.Model):
    ESTADOS = [
        ("registrada", "Registrada"),
        ("pendiente", "Pendiente"),
        ("finalizada", "Finalizada"),
    ]

    numero = models.PositiveIntegerField(unique=True, validators=[MinValueValidator(1)])
    fecha = models.DateTimeField(default=timezone.now)
    estado = models.CharField(max_length=25, choices=ESTADOS, default="registrada")
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0, editable=False)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)
    sucursal = models.ForeignKey(Sucursal, on_delete=models.PROTECT)
    productos = models.ManyToManyField(Producto, through="DetalleBoleta")

    def __str__(self):
        return f"Boleta {self.numero}"

    def actualizar_total(self):
        self.total = self.detalleboleta_set.aggregate(total=Sum("subtotal", default=0))["total"]
        self.save(update_fields=["total"])


class DetalleBoleta(models.Model):
    boleta = models.ForeignKey(Boleta, on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(1)],
    )
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0, editable=False)

    class Meta:
        unique_together = ("boleta", "producto")
        verbose_name_plural = "detalles de boleta"

    def save(self, *args, **kwargs):
        self.subtotal = self.cantidad * self.precio_unitario
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"subtotal"}
        super().save(*args, **kwargs)
        self.boleta.actualizar_total()

    def delete(self, *args, **kwargs):
        boleta = self.boleta
        resultado = super().delete(*args, **kwargs)
        boleta.actualizar_total()
        return resultado

    def __str__(self):
        return f"{self.boleta} / {self.producto}"


class CompraProveedor(models.Model):
    numero = models.PositiveIntegerField(unique=True, validators=[MinValueValidator(1)])
    fecha = models.DateField(default=date.today)
    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT)
    sucursal = models.ForeignKey(Sucursal, on_delete=models.PROTECT)
    productos = models.ManyToManyField(Producto, through="DetalleCompra")

    class Meta:
        verbose_name_plural = "compras a proveedores"

    def __str__(self):
        return f"Compra {self.numero}"


class DetalleCompra(models.Model):
    compra = models.ForeignKey(CompraProveedor, on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_costo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(1)],
    )

    class Meta:
        unique_together = ("compra", "producto")
        verbose_name_plural = "detalles de compra"

    @property
    def subtotal(self):
        return self.cantidad * self.precio_costo

    def __str__(self):
        return f"{self.compra} / {self.producto}"


class SolicitudTraspaso(models.Model):
    TIPOS = [
        ("recibida", "Recibida de otra tienda"),
        ("enviada", "Enviada a otra tienda"),
    ]
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("despachada", "Despachada"),
        ("rechazada", "Rechazada"),
        ("recibida", "Recibida"),
    ]

    tipo = models.CharField(max_length=10, choices=TIPOS)
    sucursal = models.CharField(max_length=120)
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    codigo = models.CharField(max_length=50)
    nombre_producto = models.CharField(max_length=150)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    estado = models.CharField(max_length=12, choices=ESTADOS, default="pendiente")
    observacion = models.CharField(max_length=255, blank=True)
    id_externo = models.PositiveIntegerField(null=True, blank=True)
    recepcion_notificada = models.BooleanField(default=False)
    cuenta = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    fecha = models.DateTimeField(auto_now_add=True)
    actualizada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "solicitud de traspaso"
        verbose_name_plural = "solicitudes de traspaso"

    def __str__(self):
        return f"Traspaso {self.pk} ({self.get_tipo_display()})"
