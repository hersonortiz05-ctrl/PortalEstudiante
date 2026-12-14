from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import password_validators_help_text_html, validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError

from .models import Estudiante

CAMPOS_PERFIL = ['carrera', 'codigo', 'telefono', 'direccion']


class EstudianteCrearForm(forms.ModelForm):
    """Crea la cuenta de acceso y el perfil de estudiante en un solo paso.

    La contraseña inicial se guarda cifrada (set_password); nunca se muestra ni se registra.
    """

    username = forms.CharField(
        label='Usuario', max_length=150, validators=[UnicodeUsernameValidator()],
        help_text='Letras, números y los símbolos @ . + - _',
    )
    first_name = forms.CharField(label='Nombre', max_length=150)
    last_name = forms.CharField(label='Apellido', max_length=150)
    email = forms.EmailField(label='Correo', required=False)
    password1 = forms.CharField(
        label='Contraseña inicial', strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text=password_validators_help_text_html(),
    )
    password2 = forms.CharField(
        label='Confirmar contraseña', strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )

    class Meta:
        model = Estudiante
        fields = CAMPOS_PERFIL

    field_order = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2'] + CAMPOS_PERFIL

    def clean_username(self):
        usuario = self.cleaned_data['username'].strip()
        if get_user_model().objects.filter(username__iexact=usuario).exists():
            raise ValidationError('Ya existe una cuenta con ese usuario.')
        return usuario

    def clean(self):
        datos = super().clean()
        clave1, clave2 = datos.get('password1'), datos.get('password2')
        if clave1 and clave2 and clave1 != clave2:
            self.add_error('password2', 'Las contraseñas no coinciden.')
        elif clave1 and clave2:
            temporal = get_user_model()(
                username=datos.get('username', ''), first_name=datos.get('first_name', ''),
                last_name=datos.get('last_name', ''), email=datos.get('email', ''),
            )
            try:
                validate_password(clave1, user=temporal)
            except ValidationError as error:
                self.add_error('password1', error)
        return datos

    def save(self, commit=True):
        # Siempre se guarda: el perfil necesita la cuenta recién creada. La vista lo envuelve en una transacción.
        datos = self.cleaned_data
        usuario = get_user_model()(
            username=datos['username'], first_name=datos['first_name'],
            last_name=datos['last_name'], email=datos['email'],
        )
        usuario.set_password(datos['password1'])
        usuario.save()
        usuario.groups.add(Group.objects.get_or_create(name='Estudiante')[0])
        estudiante = super().save(commit=False)
        estudiante.user = usuario
        estudiante.save()
        return estudiante


class EstudianteEditarForm(forms.ModelForm):
    """Edita los datos del perfil y el nombre y correo de la cuenta. No cambia usuario ni contraseña."""

    first_name = forms.CharField(label='Nombre', max_length=150)
    last_name = forms.CharField(label='Apellido', max_length=150)
    email = forms.EmailField(label='Correo', required=False)

    class Meta:
        model = Estudiante
        fields = CAMPOS_PERFIL

    field_order = ['first_name', 'last_name', 'email'] + CAMPOS_PERFIL

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            usuario = self.instance.user
            self.initial.update(first_name=usuario.first_name, last_name=usuario.last_name, email=usuario.email)

    def save(self, commit=True):
        estudiante = super().save(commit=False)
        usuario = estudiante.user
        usuario.first_name = self.cleaned_data['first_name']
        usuario.last_name = self.cleaned_data['last_name']
        usuario.email = self.cleaned_data['email']
        usuario.save(update_fields=['first_name', 'last_name', 'email'])
        estudiante.save()
        return estudiante
