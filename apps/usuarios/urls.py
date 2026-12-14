from django.urls import include, path

from .views import (
    ContrasenaCambiarView, IngresoView, MateriaDetalleView, MisCalificacionesView, MisMateriasView,
    PerfilEditarView, PerfilView, SalidaView,
)

urlpatterns = [
    path('login/', IngresoView.as_view(), name='login'),
    path('logout/', SalidaView.as_view(), name='logout'),
    path('cuenta/contrasena/', ContrasenaCambiarView.as_view(), name='contrasena_cambiar'),
    path('perfil/', PerfilView.as_view(), name='perfil'),
    path('perfil/editar/', PerfilEditarView.as_view(), name='perfil_editar'),
    path('materias/', MisMateriasView.as_view(), name='mis_materias'),
    path('materias/<int:pk>/', MateriaDetalleView.as_view(), name='materia_detalle'),
    path('calificaciones/', MisCalificacionesView.as_view(), name='mis_calificaciones'),
    # Gestión administrativa de estudiantes (vistas en apps/academico).
    path('', include('apps.academico.urls_estudiantes')),
]
