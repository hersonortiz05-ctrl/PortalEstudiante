from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template.loader import render_to_string
from django.test import Client, TestCase, override_settings
from django.urls import reverse


def crear_usuario(username, grupo=None):
    usuario = get_user_model().objects.create_user(username=username)
    if grupo:
        usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


@override_settings(SECURE_SSL_REDIRECT=False)
class PaginasDeErrorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.estudiante = crear_usuario('ana', 'Estudiante')
        cls.sin_rol = crear_usuario('sinrol')

    def test_404_propio_para_anonimo_y_para_usuario(self):
        for usuario in (None, self.estudiante):
            cliente = Client()
            if usuario:
                cliente.force_login(usuario)
            respuesta = cliente.get('/esta-ruta-no-existe/')
            self.assertEqual(respuesta.status_code, 404)
            self.assertContains(respuesta, 'No encontramos esa página', status_code=404)

    def test_404_de_un_objeto_no_muestra_detalles_internos(self):
        self.client.force_login(self.estudiante)
        respuesta = self.client.get(reverse('aviso_detalle', args=[999999]))
        self.assertContains(respuesta, 'No encontramos esa página', status_code=404)
        self.assertNotContains(respuesta, 'coincida', status_code=404)

    def test_403_propio_para_un_estudiante_en_la_gestion(self):
        self.client.force_login(self.estudiante)
        respuesta = self.client.get(reverse('curso_lista'))
        self.assertContains(respuesta, 'No tenés permiso para ver esta página', status_code=403)

    def test_403_conserva_el_mensaje_de_una_cuenta_sin_rol(self):
        self.client.force_login(self.sin_rol)
        respuesta = self.client.get(reverse('dashboard'))
        self.assertContains(respuesta, 'Tu cuenta no tiene un rol asignado', status_code=403)

    def test_500_se_dibuja_sin_contexto_ni_base_de_datos(self):
        pagina = render_to_string('500.html')
        self.assertIn('Algo salió mal de nuestro lado', pagina)
        self.assertIn('Volver al inicio', pagina)
