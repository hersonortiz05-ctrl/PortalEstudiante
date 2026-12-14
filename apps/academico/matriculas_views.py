from .gestion import CrearGestionView, EditarGestionView, EliminarGestionView, ListaGestionView
from .matriculas_forms import CalificacionForm, MatriculaForm
from .models import Calificacion, Matricula


class MatriculaConfig:
    model = Matricula
    queryset = Matricula.objects.select_related('estudiante__user', 'curso', 'periodo', 'calificacion')
    form_class = MatriculaForm
    entidad = 'matricula'
    titulo = 'Matrículas'
    columnas = ('Estudiante', 'Curso', 'Período', 'Nota')
    campos_fila = ()
    campos_busqueda = (
        'estudiante__codigo', 'estudiante__user__first_name', 'estudiante__user__last_name',
        'estudiante__user__username', 'curso__codigo', 'curso__nombre', 'periodo__nombre',
    )


class CalificacionConfig:
    model = Calificacion
    queryset = Calificacion.objects.select_related(
        'matricula__estudiante__user', 'matricula__curso', 'matricula__periodo',
    )
    form_class = CalificacionForm
    entidad = 'calificacion'
    titulo = 'Calificaciones'
    columnas = ('Estudiante', 'Curso', 'Período', 'Nota', 'Observación')
    campos_fila = ()
    campos_busqueda = (
        'matricula__estudiante__codigo', 'matricula__estudiante__user__first_name',
        'matricula__estudiante__user__last_name', 'matricula__estudiante__user__username',
        'matricula__curso__codigo', 'matricula__curso__nombre', 'matricula__periodo__nombre',
    )


class MatriculaListaView(MatriculaConfig, ListaGestionView):
    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        for fila in contexto['filas']:
            matricula = fila['objeto']
            # Sin calificación, getattr devuelve None en lugar de lanzar excepción.
            calificacion = getattr(matricula, 'calificacion', None)
            fila['valores'] = [
                str(matricula.estudiante), str(matricula.curso), str(matricula.periodo),
                str(calificacion.nota) if calificacion else 'Sin nota',
            ]
        return contexto


class MatriculaCrearView(MatriculaConfig, CrearGestionView):
    pass


class MatriculaEditarView(MatriculaConfig, EditarGestionView):
    pass


class MatriculaEliminarView(MatriculaConfig, EliminarGestionView):
    pass


class CalificacionListaView(CalificacionConfig, ListaGestionView):
    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        for fila in contexto['filas']:
            calificacion = fila['objeto']
            matricula = calificacion.matricula
            fila['valores'] = [
                str(matricula.estudiante), str(matricula.curso), str(matricula.periodo),
                str(calificacion.nota), calificacion.observacion or '—',
            ]
        return contexto


class CalificacionCrearView(CalificacionConfig, CrearGestionView):
    pass


class CalificacionEditarView(CalificacionConfig, EditarGestionView):
    pass


class CalificacionEliminarView(CalificacionConfig, EliminarGestionView):
    pass
