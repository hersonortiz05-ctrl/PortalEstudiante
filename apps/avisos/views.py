from urllib.parse import urlencode

from django.db.models import Q
from django.utils import timezone
from django.views.generic import DetailView, ListView

from apps.academico.gestion import CrearGestionView, EditarGestionView, EliminarGestionView, ListaGestionView
from apps.usuarios.permisos import SoloEstudianteMixin

from .forms import AvisoForm
from .models import Aviso
from .visibilidad import ESTADOS, avisos_visibles_para, estado_aviso, filtrar_por_estado


# --- Consulta del estudiante -------------------------------------------------

class MisAvisosView(SoloEstudianteMixin, ListView):
    """Contexto: avisos (página), q y parametros. Solo avisos vigentes y visibles para el usuario."""
    template_name = 'avisos/lista.html'
    context_object_name = 'avisos'
    paginate_by = 10

    def texto_busqueda(self):
        return self.request.GET.get('q', '').strip()[:120]

    def get_queryset(self):
        consulta = avisos_visibles_para(self.request.user).select_related('curso')
        texto = self.texto_busqueda()
        if texto:
            consulta = consulta.filter(Q(titulo__icontains=texto) | Q(contenido__icontains=texto))
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        texto = self.texto_busqueda()
        contexto.update(q=texto, parametros=urlencode({'q': texto}) if texto else '')
        return contexto


class AvisoDetalleView(SoloEstudianteMixin, DetailView):
    """Si el aviso no es visible para el usuario (borrador, vencido, ajeno) responde 404."""
    template_name = 'avisos/detalle.html'
    context_object_name = 'aviso'

    def get_queryset(self):
        return avisos_visibles_para(self.request.user).select_related('curso')


# --- Gestión administrativa --------------------------------------------------

class AvisoConfig:
    model = Aviso
    queryset = Aviso.objects.select_related('curso')
    form_class = AvisoForm
    entidad = 'aviso'
    titulo = 'Avisos'
    columnas = ('Título', 'Curso', 'Publicación', 'Vence', 'Estado')
    campos_fila = ()
    campos_busqueda = ('titulo', 'contenido', 'curso__codigo', 'curso__nombre')


def formato_fecha(fecha):
    return timezone.localtime(fecha).strftime('%d/%m/%Y %H:%M') if fecha else '—'


class AvisoListaView(AvisoConfig, ListaGestionView):
    """Búsqueda (q) y filtro por estado: vigente, programado, vencido o borrador."""
    template_name = 'avisos/gestion_lista.html'

    def estado_elegido(self):
        estado = self.request.GET.get('estado', '')
        return estado if estado in dict(ESTADOS) else ''

    def get_queryset(self):
        return filtrar_por_estado(super().get_queryset(), self.estado_elegido())

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        ahora = timezone.now()
        for fila in contexto['filas']:
            aviso = fila['objeto']
            fila['valores'] = [
                aviso.titulo, str(aviso.curso) if aviso.curso else 'General',
                formato_fecha(aviso.fecha_publicacion), formato_fecha(aviso.fecha_fin),
                estado_aviso(aviso, ahora),
            ]
        parametros = {'q': contexto['q'], 'estado': self.estado_elegido()}
        contexto.update(
            estados=ESTADOS, estado_elegido=self.estado_elegido(),
            parametros=urlencode({clave: valor for clave, valor in parametros.items() if valor}),
        )
        return contexto


class AvisoCrearView(AvisoConfig, CrearGestionView):
    def form_valid(self, form):
        # El autor es siempre quien crea el aviso; no viene del formulario.
        form.instance.autor = self.request.user
        return super().form_valid(form)


class AvisoEditarView(AvisoConfig, EditarGestionView):
    pass


class AvisoEliminarView(AvisoConfig, EliminarGestionView):
    pass
