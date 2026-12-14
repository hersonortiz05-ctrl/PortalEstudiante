from django import forms
from django.core.exceptions import NON_FIELD_ERRORS

from .models import Calificacion, Estudiante, Matricula


class MatriculaForm(forms.ModelForm):
    """Registro de una matrícula: un estudiante en un curso durante un período."""

    class Meta:
        model = Matricula
        fields = ['estudiante', 'curso', 'periodo']
        error_messages = {
            NON_FIELD_ERRORS: {
                'unique_together': 'Este estudiante ya está matriculado en ese curso durante ese período.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # select_related evita una consulta por cada estudiante en la lista desplegable.
        self.fields['estudiante'].queryset = Estudiante.objects.select_related('user', 'carrera')


class CalificacionForm(forms.ModelForm):
    """Registro de la nota de una matrícula (0 a 100, máximo dos decimales)."""

    class Meta:
        model = Calificacion
        fields = ['matricula', 'nota', 'observacion']
        widgets = {
            'nota': forms.NumberInput(attrs={'min': 0, 'max': 100, 'step': '0.01'}),
        }
        error_messages = {
            'matricula': {
                'invalid_choice': 'Elegí una matrícula que todavía no tenga calificación.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        matriculas = Matricula.objects.select_related('estudiante__user', 'curso', 'periodo')
        if self.instance.pk:
            # Al editar, la matrícula queda fija: solo cambian la nota y la observación.
            self.fields['matricula'].queryset = matriculas.filter(pk=self.instance.matricula_id)
            self.fields['matricula'].disabled = True
        else:
            # Al crear, solo se ofrecen matrículas sin nota (relación uno a uno).
            self.fields['matricula'].queryset = matriculas.filter(calificacion__isnull=True)
