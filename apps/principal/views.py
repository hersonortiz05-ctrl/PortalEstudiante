from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Q
from django.utils import timezone
from django.views.generic import TemplateView

from apps.academico.models import Calificacion, Estudiante, Matricula
from apps.avisos.models import Aviso


class DashboardView(LoginRequiredMixin, TemplateView):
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
            ahora = timezone.now()
            context['total_estudiantes'] = Estudiante.objects.count()
            context['total_matriculas'] = Matricula.objects.count()
            context['total_calificaciones'] = Calificacion.objects.count()
            context['matriculas_sin_nota'] = Matricula.objects.filter(calificacion__isnull=True).count()
            context['avisos_vigentes'] = Aviso.objects.filter(
                publicado=True, fecha_publicacion__lte=ahora,
            ).filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=ahora)).count()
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
        return context
