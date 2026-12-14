from django.urls import path

from . import views

urlpatterns = [
    path('avisos/', views.MisAvisosView.as_view(), name='avisos_lista'),
    path('avisos/<int:pk>/', views.AvisoDetalleView.as_view(), name='aviso_detalle'),
    path('gestion/avisos/', views.AvisoListaView.as_view(), name='aviso_lista'),
    path('gestion/avisos/crear/', views.AvisoCrearView.as_view(), name='aviso_crear'),
    path('gestion/avisos/<int:pk>/editar/', views.AvisoEditarView.as_view(), name='aviso_editar'),
    path('gestion/avisos/<int:pk>/eliminar/', views.AvisoEliminarView.as_view(), name='aviso_eliminar'),
]
