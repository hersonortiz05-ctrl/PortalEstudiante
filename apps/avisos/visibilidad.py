"""Reglas de vigencia y visibilidad de avisos, compartidas por las vistas.

Un aviso está VIGENTE cuando está publicado, su fecha de inicio ya llegó y no ha vencido.
Un estudiante ve los avisos vigentes generales y los de cursos en los que está matriculado.
"""
from django.db.models import Q
from django.utils import timezone

from apps.academico.models import Matricula

from .models import Aviso

ESTADOS = (
    ('vigente', 'Vigente'),
    ('programado', 'Programado'),
    ('vencido', 'Vencido'),
    ('borrador', 'Borrador'),
)


def avisos_vigentes(ahora=None):
    ahora = ahora or timezone.now()
    return Aviso.objects.filter(publicado=True, fecha_publicacion__lte=ahora).filter(
        Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=ahora)
    )


def avisos_visibles_para(usuario, ahora=None):
    # El estudiante sale de la sesión: nunca de un identificador recibido.
    cursos = Matricula.objects.filter(estudiante__user=usuario).values('curso_id')
    return avisos_vigentes(ahora).filter(Q(curso__isnull=True) | Q(curso_id__in=cursos))


def estado_aviso(aviso, ahora=None):
    ahora = ahora or timezone.now()
    if not aviso.publicado:
        return 'Borrador'
    if aviso.fecha_fin and aviso.fecha_fin < ahora:
        return 'Vencido'
    if aviso.fecha_publicacion > ahora:
        return 'Programado'
    return 'Vigente'


def filtrar_por_estado(consulta, estado, ahora=None):
    """Aplica el filtro de estado de administración. Un estado desconocido no filtra."""
    ahora = ahora or timezone.now()
    if estado == 'borrador':
        return consulta.filter(publicado=False)
    if estado == 'programado':
        return consulta.filter(publicado=True, fecha_publicacion__gt=ahora)
    if estado == 'vencido':
        return consulta.filter(publicado=True, fecha_fin__lt=ahora)
    if estado == 'vigente':
        return consulta.filter(
            publicado=True, fecha_publicacion__lte=ahora,
        ).filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=ahora))
    return consulta
