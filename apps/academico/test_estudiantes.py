from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Carrera, Curso, Estudiante, Matricula, Periodo

CLAVE = 'Zorro-Violeta!4821'
RUTAS = [('lista', []), ('crear', []), ('editar', [999]), ('eliminar', [999])]


def crear_usuario(username, grupo=None, **extra):
    usuario = get_user_model().objects.create_user(username=username, **extra)
    if grupo:
        usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


@override_settings(SECURE_SSL_REDIRECT=False)
class GestionEstudiantesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        cls.usuario_ana = crear_usuario('ana', 'Estudiante', first_name='Ana', last_name='Prueba')
        cls.carrera = Carrera.objects.create(codigo='INF', nombre='Informática')
        cls.ana = Estudiante.objects.create(user=cls.usuario_ana, carrera=cls.carrera, codigo='A001')

    def datos(self, **cambios):
        datos = {
            'username': 'nuevo.est', 'first_name': 'Nuevo', 'last_name': 'Estudiante', 'email': 'nuevo@example.com',
            'password1': CLAVE, 'password2': CLAVE,
            'carrera': self.carrera.pk, 'codigo': 'N001', 'telefono': '', 'direccion': '',
        }
        datos.update(cambios)
        return datos

    # --- CRUD -----------------------------------------------------------

    def test_crear_registra_cuenta_cifrada_con_grupo_y_perfil(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('estudiante_crear')).status_code, 200)
        respuesta = self.client.post(reverse('estudiante_crear'), self.datos())
        self.assertRedirects(respuesta, reverse('estudiante_lista'))
        usuario = get_user_model().objects.get(username='nuevo.est')
        self.assertTrue(usuario.check_password(CLAVE))
        self.assertNotEqual(usuario.password, CLAVE)
        self.assertTrue(usuario.groups.filter(name='Estudiante').exists())
        self.assertFalse(usuario.is_staff or usuario.is_superuser)
        self.assertEqual(usuario.estudiante.codigo, 'N001')

    def test_estudiante_nuevo_puede_iniciar_sesion(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('estudiante_crear'), self.datos())
        cliente = Client()
        respuesta = cliente.post(reverse('login'), {'username': 'nuevo.est', 'password': CLAVE})
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(cliente.get(reverse('dashboard')).status_code, 200)
        self.assertEqual(cliente.get(reverse('perfil')).status_code, 200)

    def test_editar_actualiza_perfil_y_nombre_sin_tocar_usuario_ni_clave(self):
        self.client.force_login(self.admin)
        clave_antes = self.usuario_ana.password
        self.assertContains(self.client.get(reverse('estudiante_editar', args=[self.ana.pk])), 'Ana')
        respuesta = self.client.post(reverse('estudiante_editar', args=[self.ana.pk]), {
            'first_name': 'Anita', 'last_name': 'Prueba', 'email': 'ana@example.com',
            'carrera': self.carrera.pk, 'codigo': 'A009', 'telefono': '', 'direccion': '',
        })
        self.assertEqual(respuesta.status_code, 302)
        self.usuario_ana.refresh_from_db()
        self.ana.refresh_from_db()
        self.assertEqual(self.usuario_ana.first_name, 'Anita')
        self.assertEqual(self.usuario_ana.username, 'ana')
        self.assertEqual(self.usuario_ana.password, clave_antes)
        self.assertEqual(self.ana.codigo, 'A009')

    def test_eliminar_borra_perfil_y_cuenta(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('estudiante_eliminar', args=[self.ana.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse('estudiante_eliminar', args=[self.ana.pk]), {}).status_code, 302)
        self.assertFalse(Estudiante.objects.filter(pk=self.ana.pk).exists())
        self.assertFalse(get_user_model().objects.filter(username='ana').exists())

    def test_eliminar_con_matriculas_esta_protegido(self):
        periodo = Periodo.objects.create(nombre='III', fecha_inicio=date(2026, 9, 1), fecha_fin=date(2026, 12, 20))
        curso = Curso.objects.create(codigo='WEB', nombre='Web')
        Matricula.objects.create(estudiante=self.ana, curso=curso, periodo=periodo)
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('estudiante_eliminar', args=[self.ana.pk]), {}, follow=True)
        self.assertContains(respuesta, 'existen registros relacionados')
        self.assertTrue(Estudiante.objects.filter(pk=self.ana.pk).exists())
        self.assertTrue(get_user_model().objects.filter(username='ana').exists())

    def test_eliminar_no_borra_cuenta_con_privilegios(self):
        personal = crear_usuario('personal', 'Estudiante', is_staff=True)
        perfil = Estudiante.objects.create(user=personal, carrera=self.carrera, codigo='P777')
        self.client.force_login(self.admin)
        self.client.post(reverse('estudiante_eliminar', args=[perfil.pk]), {})
        self.assertFalse(Estudiante.objects.filter(pk=perfil.pk).exists())
        self.assertTrue(get_user_model().objects.filter(username='personal').exists())

    # --- Validaciones ---------------------------------------------------

    def test_datos_invalidos_no_crean_nada(self):
        self.client.force_login(self.admin)
        usuarios_antes = get_user_model().objects.count()
        casos = {
            'usuario repetido sin distinguir mayúsculas': (self.datos(username='ANA'), 'username'),
            'código repetido': (self.datos(codigo='A001'), 'codigo'),
            'contraseñas distintas': (self.datos(password2='Otra-Clave!9999'), 'password2'),
            'contraseña débil': (self.datos(password1='12345678', password2='12345678'), 'password1'),
            'usuario con símbolos inválidos': (self.datos(username='mal usuario!'), 'username'),
            'nombre vacío': (self.datos(first_name=''), 'first_name'),
        }
        for descripcion, (datos, campo) in casos.items():
            with self.subTest(descripcion):
                respuesta = self.client.post(reverse('estudiante_crear'), datos)
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn(campo, respuesta.context['form'].errors)
        self.assertEqual(get_user_model().objects.count(), usuarios_antes)
        self.assertEqual(Estudiante.objects.count(), 1)

    def test_busqueda_de_estudiantes(self):
        self.client.force_login(self.admin)
        for termino in ('A001', 'ana', 'Informática'):
            with self.subTest(termino=termino):
                self.assertContains(self.client.get(reverse('estudiante_lista'), {'q': termino}), 'A001')
        self.assertNotContains(self.client.get(reverse('estudiante_lista'), {'q': 'ausente'}), 'A001')

    # --- Seguridad ------------------------------------------------------

    def test_estudiante_recibe_403_en_todas_las_rutas(self):
        self.client.force_login(self.usuario_ana)
        for accion, argumentos in RUTAS:
            with self.subTest(accion=accion):
                url = reverse(f'estudiante_{accion}', args=argumentos)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_anonimo_es_enviado_a_login(self):
        for accion, argumentos in RUTAS:
            with self.subTest(accion=accion):
                respuesta = self.client.get(reverse(f'estudiante_{accion}', args=argumentos))
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn(reverse('login'), respuesta.url)

    def test_csrf_exigido_al_crear(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        self.assertEqual(cliente.post(reverse('estudiante_crear'), self.datos()).status_code, 403)
        self.assertFalse(get_user_model().objects.filter(username='nuevo.est').exists())
