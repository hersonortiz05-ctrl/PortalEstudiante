import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from apps.academico.models import Estudiante


class IngresoForm(AuthenticationForm):
    error_messages = {
        'invalid_login': 'Usuario o contraseña incorrectos. Revisá tus datos.',
        'inactive': 'Tu cuenta está desactivada. Contactá a administración.',
    }


class PerfilContactoForm(forms.ModelForm):
    """Datos de contacto que el propio estudiante puede cambiar.

    La carrera y el número de cuenta no figuran aquí: aunque alguien los envíe
    en la solicitud, el formulario los ignora y los administra administración.
    """

    class Meta:
        model = Estudiante
        fields = ['telefono', 'direccion']

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono', '').strip()
        if telefono and not re.fullmatch(r'[0-9+()\- ]{6,25}', telefono):
            raise ValidationError('Usá solo números, espacios, +, - y paréntesis (mínimo 6 caracteres).')
        return telefono

    def clean_direccion(self):
        return self.cleaned_data.get('direccion', '').strip()
