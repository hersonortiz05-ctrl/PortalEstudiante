from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

CLAVE_ACTUAL = 'Cielo-Abierto!3729'
CLAVE_NUEVA = 'Zorro-Violeta!4821'


def crear_usuario(username, grupo, clave=CLAVE_ACTUAL):
    usuario = get_user_model().objects.create_user(username=username)
    usuario.set_password(clave)
    usuario.save()
    usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


def datos(actual=CLAVE_ACTUAL, nueva=CLAVE_NUEVA, confirmacion=None):
    return {'old_password': actual, 'new_password1': nueva, 'new_password2': confirmacion or nueva}


@override_settings(SECURE_SSL_REDIRECT=False)
class CambioDeContrasenaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.estudiante = crear_usuario('ana.prueba', 'Estudiante')
        cls.otra = crear_usuario('luis.prueba', 'Estudiante')
        cls.admin = crear_usuario('gestor', 'Administrador')

    def clave_vigente(self, usuario, clave):
        usuario.refresh_from_db()
        return usuario.check_password(clave)

    def test_anonimo_es_enviado_a_login(self):
        for metodo in (self.client.get, self.client.post):
            respuesta = metodo(reverse('contrasena_cambiar'))
            self.assertEqual(respuesta.status_code, 302)
            self.assertIn(reverse('login'), respuesta.url)

    def test_estudiante_y_administrador_ven_el_formulario(self):
        for usuario in (self.estudiante, self.admin):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(reverse('contrasena_cambiar')).status_code, 200)

    def test_cambio_correcto_conserva_la_sesion_y_avisa(self):
        for usuario in (self.estudiante, self.admin):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                respuesta = self.client.post(reverse('contrasena_cambiar'), datos(), follow=True)
                self.assertRedirects(respuesta, reverse('dashboard'))
                self.assertContains(respuesta, 'Tu contraseña se cambió correctamente')
                self.assertTrue(self.clave_vigente(usuario, CLAVE_NUEVA))
                self.assertFalse(self.clave_vigente(usuario, CLAVE_ACTUAL))
                # La sesión sigue abierta: el panel responde sin pedir iniciar sesión otra vez.
                self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_contrasena_actual_incorrecta_es_rechazada(self):
        self.client.force_login(self.estudiante)
        respuesta = self.client.post(reverse('contrasena_cambiar'), datos(actual='Equivocada!9999'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('old_password', respuesta.context['form'].errors)
        self.assertTrue(self.clave_vigente(self.estudiante, CLAVE_ACTUAL))

    def test_confirmacion_distinta_es_rechazada(self):
        self.client.force_login(self.estudiante)
        respuesta = self.client.post(reverse('contrasena_cambiar'), datos(confirmacion='Otra-Clave!7712x'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('new_password2', respuesta.context['form'].errors)
        self.assertTrue(self.clave_vigente(self.estudiante, CLAVE_ACTUAL))

    def test_contrasenas_debiles_son_rechazadas(self):
        self.client.force_login(self.estudiante)
        for nueva in ('12345678', 'corta', 'password', 'ana.prueba1'):
            with self.subTest(nueva=nueva):
                respuesta = self.client.post(reverse('contrasena_cambiar'), datos(nueva=nueva))
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn('new_password2', respuesta.context['form'].errors)
                self.assertTrue(self.clave_vigente(self.estudiante, CLAVE_ACTUAL))

    def test_solo_cambia_la_contrasena_de_quien_tiene_la_sesion(self):
        self.client.force_login(self.estudiante)
        self.client.post(reverse('contrasena_cambiar'), {**datos(), 'username': self.otra.username, 'user': self.otra.pk})
        self.assertTrue(self.clave_vigente(self.estudiante, CLAVE_NUEVA))
        self.assertTrue(self.clave_vigente(self.otra, CLAVE_ACTUAL))

    def test_csrf_exigido(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.estudiante)
        self.assertEqual(cliente.post(reverse('contrasena_cambiar'), datos()).status_code, 403)
        self.assertTrue(self.clave_vigente(self.estudiante, CLAVE_ACTUAL))

    def test_las_contrasenas_no_vuelven_en_la_pagina_de_error(self):
        self.client.force_login(self.estudiante)
        respuesta = self.client.post(reverse('contrasena_cambiar'), datos(confirmacion='Otra-Clave!7712x'))
        for clave in (CLAVE_ACTUAL, CLAVE_NUEVA, 'Otra-Clave!7712x'):
            self.assertNotContains(respuesta, clave)

    def test_nueva_contrasena_permite_iniciar_sesion(self):
        self.client.force_login(self.estudiante)
        self.client.post(reverse('contrasena_cambiar'), datos())
        self.assertFalse(Client().login(username='ana.prueba', password=CLAVE_ACTUAL))
        self.assertTrue(Client().login(username='ana.prueba', password=CLAVE_NUEVA))
