from django.contrib import messages
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect

from .estudiantes_forms import EstudianteCrearForm, EstudianteEditarForm
from .gestion import CrearGestionView, EditarGestionView, EliminarGestionView, ListaGestionView
from .models import Estudiante


class EstudianteConfig:
    model = Estudiante
    queryset = Estudiante.objects.select_related('user', 'carrera')
    entidad = 'estudiante'
    titulo = 'Estudiantes'
    columnas = ('Código', 'Nombre', 'Usuario', 'Carrera')
    campos_fila = ()
    campos_busqueda = (
        'codigo', 'user__username', 'user__first_name', 'user__last_name', 'user__email', 'carrera__nombre',
    )


class EstudianteListaView(EstudianteConfig, ListaGestionView):
    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        for fila in contexto['filas']:
            estudiante = fila['objeto']
            fila['valores'] = [
                estudiante.codigo, estudiante.user.get_full_name() or '—',
                estudiante.user.username, str(estudiante.carrera),
            ]
        return contexto


class EstudianteCrearView(EstudianteConfig, CrearGestionView):
    form_class = EstudianteCrearForm


class EstudianteEditarView(EstudianteConfig, EditarGestionView):
    form_class = EstudianteEditarForm


class EstudianteEliminarView(EstudianteConfig, EliminarGestionView):
    """Elimina el perfil y su cuenta de acceso, salvo que existan registros relacionados."""

    def form_valid(self, form):
        usuario = self.object.user
        try:
            with transaction.atomic():
                self.object.delete()
                # Una cuenta con privilegios administrativos nunca se borra desde esta pantalla.
                if not (usuario.is_staff or usuario.is_superuser):
                    usuario.delete()
        except ProtectedError:
            messages.error(
                self.request,
                'No se puede eliminar: existen registros relacionados (por ejemplo matrículas). '
                'Conservá su historial o revisá las dependencias con administración.',
            )
            return redirect(self.get_success_url())
        messages.success(self.request, 'Estudiante eliminado correctamente.')
        return redirect(self.get_success_url())
