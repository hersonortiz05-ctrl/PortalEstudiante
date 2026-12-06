from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.avisos.models import Aviso

from .models import Calificacion, Carrera, Curso, Estudiante, Matricula, Periodo

RUTAS_GESTION = [
    ('matricula', 'lista'), ('matricula', 'crear'), ('matricula', 'editar'), ('matricula', 'eliminar'),
    ('calificacion', 'lista'), ('calificacion', 'crear'), ('calificacion', 'editar'), ('calificacion', 'eliminar'),
]


def crear_usuario(username, grupo, nombre='', apellido=''):
    usuario = get_user_model().objects.create_user(username=username, first_name=nombre, last_name=apellido)
    usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


@override_settings(SECURE_SSL_REDIRECT=False)
class MatriculasCalificacionesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        cls.usuario_ana = crear_usuario('ana', 'Estudiante', 'Ana', 'Prueba')
        cls.usuario_luis = crear_usuario('luis', 'Estudiante', 'Luis', 'Prueba')
        cls.carrera = Carrera.objects.create(codigo='INF', nombre='Informática')
        cls.ana = Estudiante.objects.create(user=cls.usuario_ana, carrera=cls.carrera, codigo='T001')
        cls.luis = Estudiante.objects.create(user=cls.usuario_luis, carrera=cls.carrera, codigo='T002')
        cls.periodo = Periodo.objects.create(nombre='III 2026', fecha_inicio=date(2026, 9, 1), fecha_fin=date(2026, 12, 20))
        cls.web = Curso.objects.create(codigo='WEB', nombre='Desarrollo Web')
        cls.bd = Curso.objects.create(codigo='BD', nombre='Bases de Datos')

    def datos_matricula(self, estudiante=None, curso=None):
        return {
            'estudiante': (estudiante or self.ana).pk,
            'curso': (curso or self.web).pk,
            'periodo': self.periodo.pk,
        }

    # --- Matrículas ---------------------------------------------------

    def test_crud_matricula(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('matricula_crear')).status_code, 200)
        respuesta = self.client.post(reverse('matricula_crear'), self.datos_matricula())
        self.assertRedirects(respuesta, reverse('matricula_lista'))
        matricula = Matricula.objects.get()
        self.assertContains(self.client.get(reverse('matricula_lista')), 'T001')
        self.assertEqual(self.client.get(reverse('matricula_editar', args=[matricula.pk])).status_code, 200)
        respuesta = self.client.post(reverse('matricula_editar', args=[matricula.pk]), self.datos_matricula(curso=self.bd))
        self.assertEqual(respuesta.status_code, 302)
        matricula.refresh_from_db()
        self.assertEqual(matricula.curso, self.bd)
        self.assertEqual(self.client.get(reverse('matricula_eliminar', args=[matricula.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse('matricula_eliminar', args=[matricula.pk]), {}).status_code, 302)
        self.assertFalse(Matricula.objects.exists())

    def test_matricula_duplicada_es_rechazada(self):
        Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('matricula_crear'), self.datos_matricula())
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.context['form'].non_field_errors())
        self.assertEqual(Matricula.objects.count(), 1)

    def test_matricula_incompleta_muestra_errores(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('matricula_crear'), {})
        self.assertEqual(respuesta.status_code, 200)
        for campo in ('estudiante', 'curso', 'periodo'):
            self.assertIn(campo, respuesta.context['form'].errors)
        self.assertFalse(Matricula.objects.exists())

    def test_busqueda_de_matriculas(self):
        Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        self.client.force_login(self.admin)
        for termino in ('T001', 'Desarrollo', 'III 2026'):
            with self.subTest(termino=termino):
                self.assertContains(self.client.get(reverse('matricula_lista'), {'q': termino}), 'T001')
        self.assertNotContains(self.client.get(reverse('matricula_lista'), {'q': 'ausente'}), 'T001')

    def test_lista_muestra_nota_o_sin_nota(self):
        con_nota = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        Matricula.objects.create(estudiante=self.ana, curso=self.bd, periodo=self.periodo)
        Calificacion.objects.create(matricula=con_nota, nota=Decimal('88.50'))
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse('matricula_lista'))
        self.assertContains(respuesta, '88.50')
        self.assertContains(respuesta, 'Sin nota')

    # --- Calificaciones -----------------------------------------------

    def test_crud_calificacion(self):
        matricula = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        self.client.force_login(self.admin)
        datos = {'matricula': matricula.pk, 'nota': '85.50', 'observacion': 'Buen trabajo'}
        self.assertRedirects(self.client.post(reverse('calificacion_crear'), datos), reverse('calificacion_lista'))
        calificacion = Calificacion.objects.get()
        self.assertEqual(calificacion.nota, Decimal('85.50'))
        self.assertContains(self.client.get(reverse('calificacion_lista')), '85.50')
        datos['nota'] = '90'
        self.assertEqual(self.client.post(reverse('calificacion_editar', args=[calificacion.pk]), datos).status_code, 302)
        calificacion.refresh_from_db()
        self.assertEqual(calificacion.nota, Decimal('90'))
        self.assertEqual(self.client.post(reverse('calificacion_eliminar', args=[calificacion.pk]), {}).status_code, 302)
        self.assertFalse(Calificacion.objects.exists())

    def test_notas_fuera_de_rango_son_rechazadas(self):
        matricula = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        self.client.force_login(self.admin)
        for nota in ('-1', '101', '100.01', 'abc', '85.555'):
            with self.subTest(nota=nota):
                respuesta = self.client.post(reverse('calificacion_crear'), {'matricula': matricula.pk, 'nota': nota})
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn('nota', respuesta.context['form'].errors)
                self.assertFalse(Calificacion.objects.exists())

    def test_notas_limite_son_aceptadas(self):
        self.client.force_login(self.admin)
        for indice, nota in enumerate(('0', '100')):
            curso = (self.web, self.bd)[indice]
            matricula = Matricula.objects.create(estudiante=self.ana, curso=curso, periodo=self.periodo)
            respuesta = self.client.post(reverse('calificacion_crear'), {'matricula': matricula.pk, 'nota': nota})
            self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Calificacion.objects.count(), 2)

    def test_una_sola_calificacion_por_matricula(self):
        matricula = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        Calificacion.objects.create(matricula=matricula, nota=70)
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('calificacion_crear'), {'matricula': matricula.pk, 'nota': '95'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('matricula', respuesta.context['form'].errors)
        self.assertEqual(Calificacion.objects.get().nota, 70)

    def test_editar_no_permite_cambiar_la_matricula(self):
        propia = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        ajena = Matricula.objects.create(estudiante=self.luis, curso=self.web, periodo=self.periodo)
        calificacion = Calificacion.objects.create(matricula=propia, nota=70)
        self.client.force_login(self.admin)
        self.client.post(reverse('calificacion_editar', args=[calificacion.pk]), {'matricula': ajena.pk, 'nota': '80'})
        calificacion.refresh_from_db()
        self.assertEqual(calificacion.matricula, propia)
        self.assertEqual(calificacion.nota, Decimal('80'))

    def test_crear_solo_ofrece_matriculas_sin_nota(self):
        con_nota = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        sin_nota = Matricula.objects.create(estudiante=self.ana, curso=self.bd, periodo=self.periodo)
        Calificacion.objects.create(matricula=con_nota, nota=60)
        self.client.force_login(self.admin)
        opciones = self.client.get(reverse('calificacion_crear')).context['form'].fields['matricula'].queryset
        self.assertEqual(list(opciones), [sin_nota])

    def test_eliminar_matricula_con_nota_muestra_mensaje(self):
        matricula = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        Calificacion.objects.create(matricula=matricula, nota=75)
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('matricula_eliminar', args=[matricula.pk]), {}, follow=True)
        self.assertContains(respuesta, 'existen registros relacionados')
        self.assertTrue(Matricula.objects.filter(pk=matricula.pk).exists())

    # --- Seguridad ----------------------------------------------------

    def test_estudiante_recibe_403_en_todas_las_rutas(self):
        self.client.force_login(self.usuario_ana)
        for entidad, accion in RUTAS_GESTION:
            with self.subTest(ruta=f'{entidad}_{accion}'):
                url = reverse(f'{entidad}_{accion}', args=[999] if accion in ('editar', 'eliminar') else [])
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_anonimo_es_enviado_a_login(self):
        for entidad, accion in RUTAS_GESTION:
            with self.subTest(ruta=f'{entidad}_{accion}'):
                url = reverse(f'{entidad}_{accion}', args=[999] if accion in ('editar', 'eliminar') else [])
                respuesta = self.client.get(url)
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn(reverse('login'), respuesta.url)

    def test_csrf_exigido(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        respuesta = cliente.post(reverse('matricula_crear'), self.datos_matricula())
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(Matricula.objects.exists())

    # --- Panel principal ----------------------------------------------

    def test_dashboard_administrador_incluye_totales(self):
        con_nota = Matricula.objects.create(estudiante=self.ana, curso=self.web, periodo=self.periodo)
        Matricula.objects.create(estudiante=self.ana, curso=self.bd, periodo=self.periodo)
        Calificacion.objects.create(matricula=con_nota, nota=90)
        ahora = timezone.now()
        Aviso.objects.create(autor=self.admin, titulo='Vigente', contenido='x', publicado=True, fecha_publicacion=ahora)
        Aviso.objects.create(autor=self.admin, titulo='Borrador', contenido='x', publicado=False, fecha_publicacion=ahora)
        Aviso.objects.create(autor=self.admin, titulo='Vencido', contenido='x', publicado=True,
                             fecha_publicacion=ahora - timedelta(days=5), fecha_fin=ahora - timedelta(days=1))
        self.client.force_login(self.admin)
        contexto = self.client.get(reverse('dashboard')).context
        self.assertEqual(contexto['total_matriculas'], 2)
        self.assertEqual(contexto['total_calificaciones'], 1)
        self.assertEqual(contexto['matriculas_sin_nota'], 1)
        self.assertEqual(contexto['avisos_vigentes'], 1)

    def test_dashboard_estudiante_calcula_promedio_propio(self):
        for curso, nota in ((self.web, 80), (self.bd, 100)):
            matricula = Matricula.objects.create(estudiante=self.ana, curso=curso, periodo=self.periodo)
            Calificacion.objects.create(matricula=matricula, nota=nota)
        ajena = Matricula.objects.create(estudiante=self.luis, curso=self.web, periodo=self.periodo)
        Calificacion.objects.create(matricula=ajena, nota=10)
        self.client.force_login(self.usuario_ana)
        contexto = self.client.get(reverse('dashboard')).context
        self.assertEqual(contexto['total_materias'], 2)
        self.assertEqual(contexto['total_notas'], 2)
        self.assertEqual(contexto['promedio'], Decimal('90'))

    def test_dashboard_estudiante_sin_notas_no_tiene_promedio(self):
        self.client.force_login(self.usuario_luis)
        contexto = self.client.get(reverse('dashboard')).context
        self.assertEqual(contexto['total_notas'], 0)
        self.assertIsNone(contexto['promedio'])
