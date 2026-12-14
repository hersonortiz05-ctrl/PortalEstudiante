from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.db.models import Avg, Q
from django.http import Http404
from django.urls import reverse_lazy
from django.utils.functional import cached_property
from django.views.generic import DetailView, ListView, TemplateView, UpdateView

from apps.academico.models import Estudiante, Matricula, Periodo

from .forms import CambioContrasenaForm, IngresoForm, PerfilContactoForm
from .permisos import SoloEstudianteMixin


class IngresoView(LoginView):
    template_name = 'usuarios/login.html'
    authentication_form = IngresoForm
    redirect_authenticated_user = True


class SalidaView(LogoutView):
    http_method_names = ['post', 'options']


class ContrasenaCambiarView(PasswordChangeView):
    """Cambio de la contraseña de quien tiene la sesión iniciada (cualquier rol). Exige la contraseña actual."""
    form_class = CambioContrasenaForm
    template_name = 'usuarios/contrasena_cambiar.html'
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        # PasswordChangeView mantiene la sesión abierta tras el cambio.
        respuesta = super().form_valid(form)
        messages.success(self.request, 'Tu contraseña se cambió correctamente.')
        return respuesta


# --- Consulta del estudiante -------------------------------------------------
# Regla de seguridad: el estudiante sale SIEMPRE de request.user. Ninguna vista
# recibe un identificador de estudiante desde la URL, la consulta o un formulario.

class EstudianteMixin(SoloEstudianteMixin):
    @cached_property
    def estudiante(self):
        return Estudiante.objects.select_related('carrera', 'user').filter(user=self.request.user).first()

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['estudiante'] = self.estudiante
        return contexto


class PerfilView(EstudianteMixin, TemplateView):
    """Contexto: estudiante (puede ser None si la cuenta no tiene perfil) y usuario."""
    template_name = 'usuarios/perfil.html'

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['usuario'] = self.request.user
        return contexto


class PerfilEditarView(EstudianteMixin, UpdateView):
    """Solo teléfono y dirección. Contexto: form y estudiante."""
    form_class = PerfilContactoForm
    template_name = 'usuarios/perfil_editar.html'
    success_url = reverse_lazy('perfil')

    def get_object(self, queryset=None):
        if self.estudiante is None:
            raise Http404('Tu cuenta no tiene un perfil de estudiante.')
        return self.estudiante

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(self.request, 'Tus datos de contacto se guardaron correctamente.')
        return respuesta


class FiltroPeriodoMixin(EstudianteMixin):
    """Matrículas del usuario con búsqueda opcional (q) y filtro por período."""

    def matriculas_propias(self):
        return Matricula.objects.filter(estudiante__user=self.request.user).select_related(
            'curso', 'periodo', 'calificacion',
        )

    def periodo_elegido(self):
        valor = self.request.GET.get('periodo', '')
        # isascii evita dígitos de otros alfabetos que int() no acepta.
        return int(valor) if valor.isascii() and valor.isdigit() else None

    def texto_busqueda(self):
        return self.request.GET.get('q', '').strip()[:120]

    def get_queryset(self):
        consulta = self.matriculas_propias()
        texto = self.texto_busqueda()
        if texto:
            consulta = consulta.filter(Q(curso__codigo__icontains=texto) | Q(curso__nombre__icontains=texto))
        periodo = self.periodo_elegido()
        if periodo is not None:
            consulta = consulta.filter(periodo_id=periodo)
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        parametros = {'q': self.texto_busqueda(), 'periodo': self.request.GET.get('periodo', '')}
        contexto.update(
            q=self.texto_busqueda(),
            periodo_elegido=self.periodo_elegido(),
            periodos=Periodo.objects.filter(matriculas__estudiante__user=self.request.user).distinct(),
            parametros=urlencode({clave: valor for clave, valor in parametros.items() if valor}),
        )
        return contexto


class MisMateriasView(FiltroPeriodoMixin, ListView):
    """Contexto: matriculas (página), q, periodos, periodo_elegido y parametros."""
    template_name = 'usuarios/mis_materias.html'
    context_object_name = 'matriculas'
    paginate_by = 10


class MateriaDetalleView(EstudianteMixin, DetailView):
    """El pk es de MATRÍCULA. Si no es del usuario responde 404 sin revelar nada."""
    template_name = 'usuarios/materia_detalle.html'
    context_object_name = 'matricula'

    def get_queryset(self):
        return Matricula.objects.filter(estudiante__user=self.request.user).select_related(
            'curso', 'periodo', 'calificacion',
        )

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        # Sin calificación, getattr devuelve None en lugar de lanzar excepción.
        contexto['calificacion'] = getattr(self.object, 'calificacion', None)
        return contexto


class MisCalificacionesView(FiltroPeriodoMixin, ListView):
    """Contexto: matriculas (con o sin nota), promedio (None sin notas), total_notas y filtros."""
    template_name = 'usuarios/mis_calificaciones.html'
    context_object_name = 'matriculas'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        con_nota = self.object_list.filter(calificacion__isnull=False)
        promedio = con_nota.aggregate(promedio=Avg('calificacion__nota'))['promedio']
        contexto['total_notas'] = con_nota.count()
        # None cuando todavía no hay notas en el filtro actual.
        contexto['promedio'] = round(promedio, 2) if promedio is not None else None
        return contexto
