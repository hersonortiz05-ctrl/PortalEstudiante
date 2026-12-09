import os
from datetime import date, timedelta
from io import StringIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.academico.models import Calificacion, Carrera, Curso, Estudiante, Matricula, Periodo
from apps.avisos.models import Aviso

CLAVE = 'Zorro-Violeta!4821'


def crear_usuario(username, grupo=None, **extra):
    usuario = get_user_model().objects.create_user(username=username, **extra)
    if grupo:
        usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


# --- Comprobación de salud -----------------------------------------------------

class SaludTests(TestCase):
    def test_responde_ok_sin_iniciar_sesion(self):
        respuesta = self.client.get(reverse('salud'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json(), {'estado': 'ok'})

    def test_acepta_head_y_rechaza_post(self):
        self.assertEqual(self.client.head(reverse('salud')).status_code, 200)
        self.assertEqual(self.client.post(reverse('salud'), {}).status_code, 405)

    def test_no_se_guarda_en_cache(self):
        self.assertIn('no-store', self.client.get(reverse('salud'))['Cache-Control'])

    def test_responde_503_sin_revelar_detalles_si_la_base_falla(self):
        with patch('apps.principal.views.connection') as conexion, \
                self.assertLogs('apps.principal.views', level='WARNING'):
            conexion.cursor.side_effect = OperationalError('conexión rechazada por 10.0.0.5')
            respuesta = self.client.get(reverse('salud'))
        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(respuesta.json(), {'estado': 'error'})
        self.assertNotIn('10.0.0.5', respuesta.content.decode())

    def test_la_ruta_esta_exenta_de_la_redireccion_https(self):
        self.assertIn(r'^salud/$', settings.SECURE_REDIRECT_EXEMPT)

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_con_redireccion_https_activa_solo_salud_responde_por_http(self):
        self.assertEqual(self.client.get(reverse('salud')).status_code, 200)
        self.assertEqual(self.client.get(reverse('login')).status_code, 301)


# --- Cuenta de administración inicial ------------------------------------------

class CrearAdministradorTests(TestCase):
    def setUp(self):
        self.grupo = Group.objects.get_or_create(name='Administrador')[0]

    def ejecutar(self, **variables):
        entorno = {'ADMIN_USERNAME': 'coordinacion', 'ADMIN_PASSWORD': CLAVE, 'ADMIN_EMAIL': 'coord@example.com'}
        entorno.update(variables)
        presentes = {nombre: valor for nombre, valor in entorno.items() if valor is not None}
        ausentes = [nombre for nombre, valor in entorno.items() if valor is None]
        salida = StringIO()
        # patch.dict restaura el entorno original al salir, incluidas las variables que se quiten aquí.
        with patch.dict(os.environ, presentes):
            for nombre in ausentes:
                os.environ.pop(nombre, None)
            call_command('crear_administrador', stdout=salida)
        return salida.getvalue()

    def test_crea_la_cuenta_con_rol_y_contrasena_cifrada(self):
        salida = self.ejecutar()
        usuario = get_user_model().objects.get(username='coordinacion')
        self.assertTrue(usuario.check_password(CLAVE))
        self.assertNotEqual(usuario.password, CLAVE)
        self.assertTrue(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)
        self.assertTrue(usuario.groups.filter(name='Administrador').exists())
        self.assertEqual(usuario.email, 'coord@example.com')
        self.assertNotIn(CLAVE, salida)

    def test_es_idempotente_y_no_cambia_la_contrasena(self):
        self.ejecutar()
        salida = self.ejecutar(ADMIN_PASSWORD='Otra-Clave!7712x')
        self.assertIn('ya existe', salida)
        self.assertEqual(get_user_model().objects.filter(username='coordinacion').count(), 1)
        self.assertTrue(get_user_model().objects.get(username='coordinacion').check_password(CLAVE))

    def test_exige_usuario(self):
        with self.assertRaises(CommandError):
            self.ejecutar(ADMIN_USERNAME='')

    def test_exige_contrasena_y_no_crea_nada_sin_ella(self):
        with self.assertRaises(CommandError):
            self.ejecutar(ADMIN_PASSWORD=None)
        self.assertFalse(get_user_model().objects.filter(username='coordinacion').exists())

    def test_rechaza_contrasenas_debiles(self):
        for clave in ('12345678', 'corta', 'password'):
            with self.subTest(clave=clave), self.assertRaises(CommandError):
                self.ejecutar(ADMIN_PASSWORD=clave)
        self.assertFalse(get_user_model().objects.filter(username='coordinacion').exists())

    def test_rechaza_nombres_de_usuario_invalidos(self):
        with self.assertRaises(CommandError):
            self.ejecutar(ADMIN_USERNAME='mal usuario!')
        self.assertFalse(get_user_model().objects.exists())

    def test_exige_el_grupo_administrador(self):
        self.grupo.delete()
        with self.assertRaises(CommandError) as contexto:
            self.ejecutar()
        self.assertIn('crear_grupos', str(contexto.exception))

    def test_no_modifica_una_cuenta_existente_sin_rol(self):
        crear_usuario('coordinacion')
        with self.assertRaises(CommandError):
            self.ejecutar()
        usuario = get_user_model().objects.get(username='coordinacion')
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.groups.exists())


# --- Panel completo ---------------------------------------------------------------

@override_settings(SECURE_SSL_REDIRECT=False)
class PanelCompletoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        carrera = Carrera.objects.create(codigo='INF', nombre='Informática')
        cls.u_ana = crear_usuario('ana', 'Estudiante')
        cls.u_luis = crear_usuario('luis', 'Estudiante')
        cls.ana = Estudiante.objects.create(user=cls.u_ana, carrera=carrera, codigo='A001')
        cls.luis = Estudiante.objects.create(user=cls.u_luis, carrera=carrera, codigo='L002')
        cls.periodo = Periodo.objects.create(nombre='III 2026', fecha_inicio=date(2026, 9, 1), fecha_fin=date(2026, 12, 20))
        cls.cursos = [Curso.objects.create(codigo=f'C{i}', nombre=f'Curso {i}') for i in range(6)]
        cls.redes, cls.web = cls.cursos[0], cls.cursos[1]

    def matricular(self, estudiante, curso, nota=None):
        matricula = Matricula.objects.create(estudiante=estudiante, curso=curso, periodo=self.periodo)
        if nota is not None:
            Calificacion.objects.create(matricula=matricula, nota=nota)
        return matricula

    def aviso(self, titulo, dias, curso=None, publicado=True, fin_dias=None):
        ahora = timezone.now()
        return Aviso.objects.create(
            autor=self.admin, curso=curso, titulo=titulo, contenido='x', publicado=publicado,
            fecha_publicacion=ahora - timedelta(days=dias),
            fecha_fin=ahora + timedelta(days=fin_dias) if fin_dias is not None else None,
        )

    def crear_avisos(self):
        self.aviso('G1', 5)
        self.aviso('G2', 4)
        self.aviso('G3', 3)
        self.aviso('R1', 2, curso=self.redes)
        self.aviso('W1', 1, curso=self.web)
        self.aviso('Borrador', 1, publicado=False)
        self.aviso('Vencido', 9, fin_dias=-1)

    def test_administrador_ve_ultimas_matriculas_en_orden_y_con_tope(self):
        creadas = [self.matricular(self.ana, curso) for curso in self.cursos]
        self.client.force_login(self.admin)
        recientes = list(self.client.get(reverse('dashboard')).context['ultimas_matriculas'])
        self.assertEqual([m.pk for m in recientes], [m.pk for m in reversed(creadas)][:5])

    def test_administrador_ve_solo_avisos_vigentes_recientes(self):
        self.crear_avisos()
        self.client.force_login(self.admin)
        contexto = self.client.get(reverse('dashboard')).context
        self.assertEqual(contexto['avisos_vigentes'], 5)
        self.assertEqual([a.titulo for a in contexto['avisos_recientes']], ['W1', 'R1', 'G3'])

    def test_estudiante_ve_solo_avisos_que_le_corresponden(self):
        self.crear_avisos()
        self.matricular(self.ana, self.redes)
        self.client.force_login(self.u_ana)
        titulos = [a.titulo for a in self.client.get(reverse('dashboard')).context['avisos_recientes']]
        self.assertEqual(titulos, ['R1', 'G3', 'G2'])

    def test_estudiante_sin_matriculas_solo_ve_avisos_generales(self):
        self.crear_avisos()
        self.client.force_login(self.u_luis)
        titulos = [a.titulo for a in self.client.get(reverse('dashboard')).context['avisos_recientes']]
        self.assertEqual(titulos, ['G3', 'G2', 'G1'])

    def test_estudiante_ve_sus_ultimas_notas_y_ninguna_ajena(self):
        creadas = [self.matricular(self.ana, curso, nota=70 + indice) for indice, curso in enumerate(self.cursos[:4])]
        self.matricular(self.luis, self.cursos[5], nota=10)
        self.client.force_login(self.u_ana)
        notas = list(self.client.get(reverse('dashboard')).context['ultimas_notas'])
        self.assertEqual([n.matricula_id for n in notas], [m.pk for m in reversed(creadas)][:3])
        self.assertTrue(all(n.matricula.estudiante_id == self.ana.pk for n in notas))

    def test_el_panel_sigue_respondiendo_para_ambos_roles(self):
        for usuario in (self.admin, self.u_ana):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
