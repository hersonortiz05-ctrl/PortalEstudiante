import logging

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import Error as ErrorBaseDatos
from django.db import connection
from django.db.models import Avg
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.views.generic import TemplateView

from apps.academico.models import Calificacion, Estudiante, Matricula
from apps.avisos.visibilidad import avisos_vigentes, avisos_visibles_para

logger = logging.getLogger(__name__)


@require_safe
@never_cache
def salud(request):
    """Comprobación de salud para Render: responde 200 si la base de datos contesta. No requiere sesión."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except ErrorBaseDatos:
        # El detalle va al registro; la respuesta pública no revela nada del servidor.
        logger.warning('Comprobación de salud: la base de datos no respondió.', exc_info=True)
        return JsonResponse({'estado': 'error'}, status=503)
    return JsonResponse({'estado': 'ok'})


class DashboardView(LoginRequiredMixin, TemplateView):
    """Panel principal.

    Contexto del administrador: total_estudiantes, total_matriculas, total_calificaciones,
    matriculas_sin_nota, avisos_vigentes, avisos_recientes (hasta 3) y ultimas_matriculas (hasta 5).
    Contexto del estudiante: estudiante, matriculas, total_materias, total_notas, promedio (None sin notas),
    avisos_recientes (hasta 3, solo los que puede ver) y ultimas_notas (hasta 3, solo propias).
    """
    template_name = 'principal/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        usuario = self.request.user
        # Esta base funciona antes de aplicar el módulo de permisos de Antonid.
        grupos = set(usuario.groups.values_list('name', flat=True))
        administrador = usuario.is_superuser or 'Administrador' in grupos
        if not administrador and 'Estudiante' not in grupos:
            raise PermissionDenied('Tu cuenta no tiene un rol asignado. Contactá a administración.')
        context['es_admin'] = administrador
        context['nombre_usuario'] = usuario.get_full_name() or usuario.username
        if administrador:
            vigentes = avisos_vigentes()
            context['total_estudiantes'] = Estudiante.objects.count()
            context['total_matriculas'] = Matricula.objects.count()
            context['total_calificaciones'] = Calificacion.objects.count()
            context['matriculas_sin_nota'] = Matricula.objects.filter(calificacion__isnull=True).count()
            context['avisos_vigentes'] = vigentes.count()
            context['avisos_recientes'] = vigentes.select_related('curso').order_by('-fecha_publicacion', '-pk')[:3]
            context['ultimas_matriculas'] = Matricula.objects.select_related(
                'estudiante__user', 'curso', 'periodo',
            ).order_by('-fecha_registro', '-pk')[:5]
        else:
            context['estudiante'] = Estudiante.objects.select_related('carrera').filter(user=usuario).first()
            matriculas = Matricula.objects.filter(estudiante__user=usuario).select_related('curso', 'periodo')
            context['matriculas'] = matriculas
            context['total_materias'] = matriculas.count()
            notas = Calificacion.objects.filter(matricula__estudiante__user=usuario)
            context['total_notas'] = notas.count()
            promedio = notas.aggregate(promedio=Avg('nota'))['promedio']
            # None cuando todavía no hay notas registradas.
            context['promedio'] = round(promedio, 2) if promedio is not None else None
            context['avisos_recientes'] = avisos_visibles_para(usuario).select_related('curso').order_by(
                '-fecha_publicacion', '-pk')[:3]
            context['ultimas_notas'] = notas.select_related('matricula__curso', 'matricula__periodo').order_by(
                '-actualizada_en', '-pk')[:3]
        return context
