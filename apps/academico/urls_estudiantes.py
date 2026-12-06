from django.urls import path

from . import estudiantes_views as views

urlpatterns = [
    path('gestion/estudiantes/', views.EstudianteListaView.as_view(), name='estudiante_lista'),
    path('gestion/estudiantes/crear/', views.EstudianteCrearView.as_view(), name='estudiante_crear'),
    path('gestion/estudiantes/<int:pk>/editar/', views.EstudianteEditarView.as_view(), name='estudiante_editar'),
    path('gestion/estudiantes/<int:pk>/eliminar/', views.EstudianteEliminarView.as_view(), name='estudiante_eliminar'),
]
