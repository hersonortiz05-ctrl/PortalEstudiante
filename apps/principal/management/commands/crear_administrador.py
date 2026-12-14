import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = (
        'Crea la cuenta Administrador inicial con ADMIN_USERNAME, ADMIN_PASSWORD y ADMIN_EMAIL (opcional). '
        'Es idempotente y nunca modifica una cuenta existente.'
    )

    @transaction.atomic
    def handle(self, *args, **options):
        usuario = os.getenv('ADMIN_USERNAME', '').strip()
        clave = os.getenv('ADMIN_PASSWORD', '')
        correo = os.getenv('ADMIN_EMAIL', '').strip()
        if not usuario:
            raise CommandError('Configurá ADMIN_USERNAME en el entorno.')
        try:
            grupo = Group.objects.get(name='Administrador')
        except Group.DoesNotExist:
            raise CommandError('Falta el grupo Administrador. Ejecutá antes: python manage.py crear_grupos') from None

        Usuario = get_user_model()
        existente = Usuario.objects.filter(username=usuario).first()
        if existente:
            if existente.groups.filter(pk=grupo.pk).exists():
                self.stdout.write('La cuenta de administración ya existe. No se modificó.')
                return
            raise CommandError('Ya existe una cuenta con ese usuario que no es Administrador. No se modificó su acceso.')

        if not clave:
            raise CommandError('Configurá ADMIN_PASSWORD en el entorno.')
        nueva = Usuario(username=usuario, email=correo, is_staff=True)
        try:
            nueva.clean_fields(exclude=['password'])
            validate_password(clave, user=nueva)
        except ValidationError as error:
            raise CommandError('; '.join(error.messages)) from None
        nueva.set_password(clave)
        nueva.save()
        nueva.groups.add(grupo)
        # Nunca se escribe la contraseña en la salida.
        self.stdout.write(self.style.SUCCESS(f'Cuenta de administración «{usuario}» creada.'))
