from django import forms

from apps.academico.models import Curso

from .models import Aviso

FORMATO_FECHA = '%Y-%m-%dT%H:%M'


class AvisoForm(forms.ModelForm):
    """Aviso académico. El autor no se elige: lo asigna la vista con el usuario que lo crea."""

    class Meta:
        model = Aviso
        fields = ['curso', 'titulo', 'contenido', 'fecha_publicacion', 'fecha_fin', 'publicado']
        labels = {'curso': 'Curso'}
        help_texts = {
            'fecha_fin': 'Opcional. Pasada esta fecha el aviso deja de mostrarse a los estudiantes.',
            'publicado': 'Si no está marcado, el aviso queda como borrador y nadie lo ve.',
        }
        widgets = {
            'contenido': forms.Textarea(attrs={'rows': 6}),
            'fecha_publicacion': forms.DateTimeInput(format=FORMATO_FECHA, attrs={'type': 'datetime-local'}),
            'fecha_fin': forms.DateTimeInput(format=FORMATO_FECHA, attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['curso'].queryset = Curso.objects.order_by('codigo')
        self.fields['curso'].empty_label = 'Aviso general (para todos los estudiantes)'
