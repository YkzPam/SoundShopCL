from getpass import getpass

from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Crea o actualiza la cuenta que usa la otra tienda para consumir /api/v1/."

    def add_arguments(self, parser):
        parser.add_argument("usuario")
        parser.add_argument("--nombre", default="Tienda A")
        parser.add_argument("--clave", default=None)

    def handle(self, *args, **options):
        clave = options["clave"]
        if clave is None:
            clave = getpass("Clave de la cuenta de integración: ")
            if clave != getpass("Repite la clave: "):
                raise CommandError("Las claves no coinciden.")
        usuario = User.objects.filter(username=options["usuario"]).first() or User(
            username=options["usuario"]
        )
        try:
            validate_password(clave, usuario)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages))
        usuario.first_name = options["nombre"]
        usuario.is_active = True
        usuario.is_staff = False
        usuario.is_superuser = False
        usuario.set_password(clave)
        usuario.save()
        grupo, _ = Group.objects.get_or_create(name="Sucursal externa")
        usuario.groups.set([grupo])
        self.stdout.write(
            self.style.SUCCESS(
                f"Cuenta {usuario.username} lista para {options['nombre']} en el grupo Sucursal externa."
            )
        )
