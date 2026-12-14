import os
from datetime import date, timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.academico.models import Carrera, Curso, Estudiante, Matricula, Periodo

from .models import Aviso
from .visibilidad import avisos_vigentes, estado_aviso

RUTAS_ESTUDIANTE = ['avisos_lista']
RUTAS_GESTION = [('lista', []), ('crear', []), ('editar', [999]), ('eliminar', [999])]


def crear_usuario(username, grupo=None):
    usuario = get_user_model().objects.create_user(username=username)
    if grupo:
        usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


def titulos(respuesta):
    return [aviso.titulo for aviso in respuesta.context['avisos']]


class AvisosBase(TestCase):
    """Datos comunes: Ana cursa Web y Redes, Luis solo Web y Sofía ninguno."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        cls.sin_rol = crear_usuario('sinrol')
        carrera = Carrera.objects.create(codigo='INF', nombre='Informática')
        cls.u_ana = crear_usuario('ana', 'Estudiante')
        cls.u_luis = crear_usuario('luis', 'Estudiante')
        cls.u_sofia = crear_usuario('sofia', 'Estudiante')
        cls.ana = Estudiante.objects.create(user=cls.u_ana, carrera=carrera, codigo='A001')
        cls.luis = Estudiante.objects.create(user=cls.u_luis, carrera=carrera, codigo='L002')
        Estudiante.objects.create(user=cls.u_sofia, carrera=carrera, codigo='S003')
        periodo = Periodo.objects.create(nombre='III 2026', fecha_inicio=date(2026, 9, 1), fecha_fin=date(2026, 12, 20))
        cls.web = Curso.objects.create(codigo='WEB', nombre='Desarrollo Web')
        cls.redes = Curso.objects.create(codigo='RED', nombre='Redes')
        Matricula.objects.create(estudiante=cls.ana, curso=cls.web, periodo=periodo)
        Matricula.objects.create(estudiante=cls.ana, curso=cls.redes, periodo=periodo)
        Matricula.objects.create(estudiante=cls.luis, curso=cls.web, periodo=periodo)
        ahora = timezone.now()
        cls.ahora = ahora
        cls.general = cls.aviso('General vigente', None, True, ahora - timedelta(days=1), None)
        cls.de_redes = cls.aviso('Solo Redes', cls.redes, True, ahora - timedelta(days=1), ahora + timedelta(days=5))
        cls.vencido = cls.aviso('Vencido', None, True, ahora - timedelta(days=10), ahora - timedelta(days=1))
        cls.borrador = cls.aviso('Borrador', None, False, ahora - timedelta(days=1), None)
        cls.programado = cls.aviso('Programado', None, True, ahora + timedelta(days=3), None)

    @classmethod
    def aviso(cls, titulo, curso, publicado, inicio, fin):
        return Aviso.objects.create(
            autor=cls.admin, curso=curso, titulo=titulo, contenido=f'Contenido de {titulo}',
            publicado=publicado, fecha_publicacion=inicio, fecha_fin=fin,
        )


@override_settings(SECURE_SSL_REDIRECT=False)
class VistasEstudianteTests(AvisosBase):
    def test_ana_ve_el_general_y_el_de_su_curso(self):
        self.client.force_login(self.u_ana)
        self.assertCountEqual(titulos(self.client.get(reverse('avisos_lista'))), ['General vigente', 'Solo Redes'])

    def test_luis_y_sofia_no_ven_el_aviso_de_un_curso_ajeno(self):
        for usuario in (self.u_luis, self.u_sofia):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                respuesta = self.client.get(reverse('avisos_lista'))
                self.assertEqual(titulos(respuesta), ['General vigente'])
                self.assertNotContains(respuesta, 'Solo Redes')

    def test_borrador_vencido_y_programado_nunca_se_listan(self):
        for usuario in (self.u_ana, self.u_luis, self.u_sofia):
            self.client.force_login(usuario)
            lista = titulos(self.client.get(reverse('avisos_lista')))
            for oculto in ('Borrador', 'Vencido', 'Programado'):
                self.assertNotIn(oculto, lista)

    def test_detalle_de_aviso_visible(self):
        self.client.force_login(self.u_ana)
        respuesta = self.client.get(reverse('aviso_detalle', args=[self.de_redes.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Contenido de Solo Redes')

    def test_detalle_no_visible_responde_404(self):
        self.client.force_login(self.u_luis)
        for aviso in (self.de_redes, self.borrador, self.vencido, self.programado):
            with self.subTest(aviso=aviso.titulo):
                respuesta = self.client.get(reverse('aviso_detalle', args=[aviso.pk]))
                self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(self.client.get(reverse('aviso_detalle', args=[999999])).status_code, 404)

    def test_detalle_de_un_aviso_vigente_sin_curso_lo_ve_cualquier_estudiante(self):
        self.client.force_login(self.u_sofia)
        self.assertEqual(self.client.get(reverse('aviso_detalle', args=[self.general.pk])).status_code, 200)

    def test_busqueda_en_titulo_y_contenido(self):
        self.client.force_login(self.u_ana)
        self.assertEqual(titulos(self.client.get(reverse('avisos_lista'), {'q': 'redes'})), ['Solo Redes'])
        self.assertEqual(titulos(self.client.get(reverse('avisos_lista'), {'q': 'Contenido de General'})), ['General vigente'])
        respuesta = self.client.get(reverse('avisos_lista'), {'q': 'ausente'})
        self.assertEqual(titulos(respuesta), [])
        self.assertContains(respuesta, 'No hay avisos que coincidan')

    def test_paginacion(self):
        for indice in range(10):
            self.aviso(f'Extra {indice:02}', None, True, self.ahora - timedelta(hours=indice + 1), None)
        self.client.force_login(self.u_sofia)
        self.assertEqual(len(self.client.get(reverse('avisos_lista')).context['avisos']), 10)
        self.assertEqual(len(self.client.get(reverse('avisos_lista'), {'page': 2}).context['avisos']), 1)

    def test_administrador_y_cuenta_sin_rol_reciben_403(self):
        for usuario in (self.admin, self.sin_rol):
            self.client.force_login(usuario)
            for url in (reverse('avisos_lista'), reverse('aviso_detalle', args=[self.general.pk])):
                with self.subTest(usuario=usuario.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, 403)

    def test_anonimo_es_enviado_a_login(self):
        for url in (reverse('avisos_lista'), reverse('aviso_detalle', args=[self.general.pk])):
            respuesta = self.client.get(url)
            self.assertEqual(respuesta.status_code, 302)
            self.assertIn(reverse('login'), respuesta.url)

    def test_el_limite_exacto_de_vigencia(self):
        self.assertIn(self.general, avisos_vigentes(self.ahora))
        self.assertNotIn(self.vencido, avisos_vigentes(self.ahora))
        hasta = self.de_redes.fecha_fin
        self.assertIn(self.de_redes, avisos_vigentes(hasta))
        self.assertNotIn(self.de_redes, avisos_vigentes(hasta + timedelta(seconds=1)))
        self.assertIn(self.programado, avisos_vigentes(self.programado.fecha_publicacion))


@override_settings(SECURE_SSL_REDIRECT=False)
class GestionAvisosTests(AvisosBase):
    def datos(self, **cambios):
        datos = {
            'curso': '', 'titulo': 'Nuevo aviso', 'contenido': 'Texto del aviso',
            'fecha_publicacion': '2026-12-01T08:00', 'fecha_fin': '', 'publicado': 'on',
        }
        datos.update(cambios)
        return datos

    def test_crud_completo_asigna_autor(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('aviso_crear')).status_code, 200)
        respuesta = self.client.post(reverse('aviso_crear'), self.datos(curso=self.web.pk))
        self.assertRedirects(respuesta, reverse('aviso_lista'))
        aviso = Aviso.objects.get(titulo='Nuevo aviso')
        self.assertEqual(aviso.autor, self.admin)
        self.assertEqual(aviso.curso, self.web)
        self.assertTrue(aviso.publicado)
        self.assertEqual(self.client.get(reverse('aviso_editar', args=[aviso.pk])).status_code, 200)
        respuesta = self.client.post(reverse('aviso_editar', args=[aviso.pk]), self.datos(titulo='Editado', curso=''))
        self.assertEqual(respuesta.status_code, 302)
        aviso.refresh_from_db()
        self.assertEqual(aviso.titulo, 'Editado')
        self.assertIsNone(aviso.curso)
        self.assertEqual(aviso.autor, self.admin)
        self.assertEqual(self.client.get(reverse('aviso_eliminar', args=[aviso.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse('aviso_eliminar', args=[aviso.pk]), {}).status_code, 302)
        self.assertFalse(Aviso.objects.filter(pk=aviso.pk).exists())

    def test_sin_marcar_publicado_queda_como_borrador(self):
        self.client.force_login(self.admin)
        datos = self.datos()
        del datos['publicado']
        self.client.post(reverse('aviso_crear'), datos)
        self.assertFalse(Aviso.objects.get(titulo='Nuevo aviso').publicado)

    def test_validaciones(self):
        self.client.force_login(self.admin)
        antes = Aviso.objects.count()
        casos = {
            'cierre anterior al inicio': (self.datos(fecha_fin='2026-11-01T08:00'), 'fecha_fin'),
            'título vacío': (self.datos(titulo=''), 'titulo'),
            'contenido vacío': (self.datos(contenido='   '), 'contenido'),
            'fecha inválida': (self.datos(fecha_publicacion='no-es-fecha'), 'fecha_publicacion'),
            'título demasiado largo': (self.datos(titulo='x' * 151), 'titulo'),
        }
        for descripcion, (datos, campo) in casos.items():
            with self.subTest(descripcion):
                respuesta = self.client.post(reverse('aviso_crear'), datos)
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn(campo, respuesta.context['form'].errors)
        self.assertEqual(Aviso.objects.count(), antes)

    def test_cierre_igual_al_inicio_es_valido(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(reverse('aviso_crear'), self.datos(fecha_fin='2026-12-01T08:00'))
        self.assertEqual(respuesta.status_code, 302)

    def test_lista_muestra_estado_de_cada_aviso(self):
        self.client.force_login(self.admin)
        filas = self.client.get(reverse('aviso_lista')).context['filas']
        estados = {fila['valores'][0]: fila['valores'][4] for fila in filas}
        self.assertEqual(estados['General vigente'], 'Vigente')
        self.assertEqual(estados['Solo Redes'], 'Vigente')
        self.assertEqual(estados['Vencido'], 'Vencido')
        self.assertEqual(estados['Borrador'], 'Borrador')
        self.assertEqual(estados['Programado'], 'Programado')

    def test_filtro_por_estado(self):
        self.client.force_login(self.admin)
        esperado = {
            'vigente': {'General vigente', 'Solo Redes'},
            'vencido': {'Vencido'},
            'borrador': {'Borrador'},
            'programado': {'Programado'},
        }
        for estado, titulos_esperados in esperado.items():
            with self.subTest(estado=estado):
                filas = self.client.get(reverse('aviso_lista'), {'estado': estado}).context['filas']
                self.assertEqual({fila['valores'][0] for fila in filas}, titulos_esperados)
        todos = self.client.get(reverse('aviso_lista'), {'estado': 'inventado'}).context['filas']
        self.assertEqual(len(todos), 5)

    def test_busqueda_por_titulo_y_por_curso(self):
        self.client.force_login(self.admin)
        for termino in ('Solo Redes', 'RED'):
            with self.subTest(termino=termino):
                filas = self.client.get(reverse('aviso_lista'), {'q': termino}).context['filas']
                self.assertEqual([fila['valores'][0] for fila in filas], ['Solo Redes'])
        self.assertEqual(self.client.get(reverse('aviso_lista'), {'q': 'ausente'}).context['filas'], [])

    def test_busqueda_y_estado_se_combinan(self):
        self.client.force_login(self.admin)
        filas = self.client.get(reverse('aviso_lista'), {'q': 'vencido', 'estado': 'borrador'}).context['filas']
        self.assertEqual(filas, [])

    def test_estado_aviso_por_funcion(self):
        self.assertEqual(estado_aviso(self.general, self.ahora), 'Vigente')
        self.assertEqual(estado_aviso(self.borrador, self.ahora), 'Borrador')
        self.assertEqual(estado_aviso(self.vencido, self.ahora), 'Vencido')
        self.assertEqual(estado_aviso(self.programado, self.ahora), 'Programado')

    def test_estudiante_recibe_403_en_la_gestion(self):
        self.client.force_login(self.u_ana)
        for accion, argumentos in RUTAS_GESTION:
            with self.subTest(accion=accion):
                url = reverse(f'aviso_{accion}', args=argumentos)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_anonimo_es_enviado_a_login_en_la_gestion(self):
        for accion, argumentos in RUTAS_GESTION:
            with self.subTest(accion=accion):
                respuesta = self.client.get(reverse(f'aviso_{accion}', args=argumentos))
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn(reverse('login'), respuesta.url)

    def test_csrf_exigido_al_crear(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        self.assertEqual(cliente.post(reverse('aviso_crear'), self.datos()).status_code, 403)
        self.assertFalse(Aviso.objects.filter(titulo='Nuevo aviso').exists())


@override_settings(SECURE_SSL_REDIRECT=False)
class CasoP10DatosDemoTests(TestCase):
    """P10: con los datos demo, general visible; Redes solo para Ana; vencido y borrador ocultos."""

    def test_visibilidad_de_ana_luis_y_sofia(self):
        with patch.dict(os.environ, {'DEMO_PASSWORD': 'Clave-solo-test!854'}):
            call_command('cargar_datos_demo', stdout=StringIO())
        esperado = {
            'demo.ana': {'Bienvenida al período', 'Actividad del curso de Redes'},
            'demo.luis': {'Bienvenida al período'},
            'demo.sofia': {'Bienvenida al período'},
        }
        for username, titulos_esperados in esperado.items():
            with self.subTest(username=username):
                self.client.force_login(get_user_model().objects.get(username=username))
                respuesta = self.client.get(reverse('avisos_lista'))
                self.assertEqual(set(titulos(respuesta)), titulos_esperados)
                self.assertNotContains(respuesta, 'Aviso vencido de demostración')
                self.assertNotContains(respuesta, 'Borrador de demostración')
