from django.urls import path

from . import matriculas_views as views

urlpatterns = [
    path('gestion/matriculas/', views.MatriculaListaView.as_view(), name='matricula_lista'),
    path('gestion/matriculas/crear/', views.MatriculaCrearView.as_view(), name='matricula_crear'),
    path('gestion/matriculas/<int:pk>/editar/', views.MatriculaEditarView.as_view(), name='matricula_editar'),
    path('gestion/matriculas/<int:pk>/eliminar/', views.MatriculaEliminarView.as_view(), name='matricula_eliminar'),
    path('gestion/calificaciones/', views.CalificacionListaView.as_view(), name='calificacion_lista'),
    path('gestion/calificaciones/crear/', views.CalificacionCrearView.as_view(), name='calificacion_crear'),
    path('gestion/calificaciones/<int:pk>/editar/', views.CalificacionEditarView.as_view(), name='calificacion_editar'),
    path('gestion/calificaciones/<int:pk>/eliminar/', views.CalificacionEliminarView.as_view(), name='calificacion_eliminar'),
]
