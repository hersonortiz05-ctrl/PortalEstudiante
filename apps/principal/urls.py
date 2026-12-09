from django.urls import path

from .views import DashboardView, salud

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),
    path('salud/', salud, name='salud'),
]
