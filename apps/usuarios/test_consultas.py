from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.academico.models import Calificacion, Carrera, Curso, Estudiante, Matricula, Periodo


def crear_usuario(username, grupo=None, nombre='', apellido=''):
    usuario = get_user_model().objects.create_user(username=username, first_name=nombre, last_name=apellido)
    if grupo:
        usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


def codigos(respuesta):
    return [matricula.curso.codigo for matricula in respuesta.context['matriculas']]


@override_settings(SECURE_SSL_REDIRECT=False)
class ConsultasEstudianteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        cls.sin_rol = crear_usuario('sinrol')
        cls.sin_perfil = crear_usuario('sinperfil', 'Estudiante')
        cls.usuario_ana = crear_usuario('ana', 'Estudiante', 'Ana', 'Prueba')
        cls.usuario_luis = crear_usuario('luis', 'Estudiante', 'Luis', 'Ejemplo')
        cls.carrera = Carrera.objects.create(codigo='INF', nombre='Informática')
        cls.otra_carrera = Carrera.objects.create(codigo='ADM', nombre='Administración')
        cls.ana = Estudiante.objects.create(user=cls.usuario_ana, carrera=cls.carrera, codigo='A001', telefono='9999-0000')
        cls.luis = Estudiante.objects.create(user=cls.usuario_luis, carrera=cls.otra_carrera, codigo='L002', telefono='8888-1111')
        cls.periodo1 = Periodo.objects.create(nombre='II 2026', fecha_inicio=date(2026, 5, 1), fecha_fin=date(2026, 8, 31))
        cls.periodo2 = Periodo.objects.create(nombre='III 2026', fecha_inicio=date(2026, 9, 1), fecha_fin=date(2026, 12, 20))
        cls.web = Curso.objects.create(codigo='WEB', nombre='Desarrollo Web', descripcion='Aplicaciones con Django.')
        cls.bd = Curso.objects.create(codigo='BD', nombre='Bases de Datos')
        cls.redes = Curso.objects.create(codigo='RED', nombre='Redes de Computadoras')
        cls.m_web = Matricula.objects.create(estudiante=cls.ana, curso=cls.web, periodo=cls.periodo1)
        cls.m_bd = Matricula.objects.create(estudiante=cls.ana, curso=cls.bd, periodo=cls.periodo2)
        cls.m_redes_luis = Matricula.objects.create(estudiante=cls.luis, curso=cls.redes, periodo=cls.periodo2)

    def rutas(self):
        return [
            reverse('perfil'), reverse('perfil_editar'), reverse('mis_materias'),
            reverse('materia_detalle', args=[self.m_web.pk]), reverse('mis_calificaciones'),
        ]

    # --- Acceso ---------------------------------------------------------

    def test_anonimo_es_enviado_a_login(self):
        for url in self.rutas():
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn(reverse('login'), respuesta.url)

    def test_administrador_y_cuenta_sin_rol_reciben_403(self):
        for usuario in (self.admin, self.sin_rol):
            self.client.force_login(usuario)
            for url in self.rutas():
                with self.subTest(usuario=usuario.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, 403)

    # --- Perfil ---------------------------------------------------------

    def test_perfil_muestra_solo_datos_propios(self):
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.get(reverse('perfil'))
        self.assertContains(respuesta, 'A001')
        self.assertContains(respuesta, 'Informática')
        self.assertNotContains(respuesta, 'L002')
        self.assertNotContains(respuesta, '8888-1111')

    def test_cuenta_sin_perfil_ve_aviso_y_no_puede_editar(self):
        self.client.force_login(self.sin_perfil)
        self.assertContains(self.client.get(reverse('perfil')), 'aún no tiene un perfil')
        self.assertEqual(self.client.get(reverse('perfil_editar')).status_code, 404)

    def test_editar_contacto_guarda_y_limpia_espacios(self):
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.post(reverse('perfil_editar'), {'telefono': ' 3333-4444 ', 'direccion': ' Col. Centro '})
        self.assertRedirects(respuesta, reverse('perfil'))
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.telefono, '3333-4444')
        self.assertEqual(self.ana.direccion, 'Col. Centro')

    def test_editar_ignora_carrera_y_codigo_enviados(self):
        self.client.force_login(self.usuario_ana)
        self.client.post(reverse('perfil_editar'), {
            'telefono': '12345678', 'direccion': 'X',
            'carrera': self.otra_carrera.pk, 'codigo': 'HACK', 'user': self.usuario_luis.pk,
        })
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.telefono, '12345678')
        self.assertEqual(self.ana.carrera, self.carrera)
        self.assertEqual(self.ana.codigo, 'A001')
        self.assertEqual(self.ana.user, self.usuario_ana)

    def test_editar_nunca_toca_el_perfil_de_otro(self):
        self.client.force_login(self.usuario_ana)
        self.client.post(reverse('perfil_editar'), {'telefono': '55555555', 'direccion': 'Ana'})
        self.luis.refresh_from_db()
        self.assertEqual(self.luis.telefono, '8888-1111')

    def test_telefono_invalido_es_rechazado(self):
        self.client.force_login(self.usuario_ana)
        for telefono in ('abc', '123', '99-99; DROP'):
            with self.subTest(telefono=telefono):
                respuesta = self.client.post(reverse('perfil_editar'), {'telefono': telefono, 'direccion': ''})
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn('telefono', respuesta.context['form'].errors)
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.telefono, '9999-0000')

    def test_csrf_exigido_al_editar_perfil(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario_ana)
        self.assertEqual(cliente.post(reverse('perfil_editar'), {'telefono': '77777777'}).status_code, 403)
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.telefono, '9999-0000')

    # --- Mis materias ---------------------------------------------------

    def test_mis_materias_solo_muestra_las_propias(self):
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.get(reverse('mis_materias'))
        self.assertCountEqual(codigos(respuesta), ['WEB', 'BD'])
        self.assertNotContains(respuesta, 'Redes de Computadoras')

    def test_filtro_por_periodo_y_busqueda(self):
        self.client.force_login(self.usuario_ana)
        url = reverse('mis_materias')
        self.assertEqual(codigos(self.client.get(url, {'periodo': self.periodo1.pk})), ['WEB'])
        self.assertEqual(codigos(self.client.get(url, {'periodo': self.periodo2.pk})), ['BD'])
        self.assertEqual(codigos(self.client.get(url, {'q': 'Bases'})), ['BD'])
        self.assertEqual(codigos(self.client.get(url, {'q': 'web', 'periodo': self.periodo2.pk})), [])

    def test_periodo_invalido_se_ignora_y_periodo_ajeno_no_filtra_datos(self):
        self.client.force_login(self.usuario_ana)
        url = reverse('mis_materias')
        self.assertCountEqual(codigos(self.client.get(url, {'periodo': 'abc'})), ['WEB', 'BD'])
        self.assertCountEqual(codigos(self.client.get(url, {'periodo': '²'})), ['WEB', 'BD'])
        # El período 2 también lo cursa Luis, pero solo aparecen las matrículas de Ana.
        self.assertNotIn('RED', codigos(self.client.get(url, {'periodo': self.periodo2.pk})))

    def test_paginacion_de_materias(self):
        for indice in range(10):
            curso = Curso.objects.create(codigo=f'X{indice:02}', nombre=f'Extra {indice}')
            Matricula.objects.create(estudiante=self.ana, curso=curso, periodo=self.periodo2)
        self.client.force_login(self.usuario_ana)
        self.assertEqual(len(self.client.get(reverse('mis_materias')).context['matriculas']), 10)
        self.assertEqual(len(self.client.get(reverse('mis_materias'), {'page': 2}).context['matriculas']), 2)

    def test_lista_sin_materias_muestra_estado_vacio(self):
        self.client.force_login(self.sin_perfil)
        respuesta = self.client.get(reverse('mis_materias'))
        self.assertContains(respuesta, 'Todavía no tenés materias matriculadas')

    # --- Detalle de materia (P03) ----------------------------------------

    def test_detalle_propio_responde_200(self):
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.get(reverse('materia_detalle', args=[self.m_web.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Desarrollo Web')
        self.assertContains(respuesta, 'Todavía no tenés calificación')

    def test_detalle_de_matricula_ajena_responde_404(self):
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.get(reverse('materia_detalle', args=[self.m_redes_luis.pk]))
        self.assertEqual(respuesta.status_code, 404)
        self.assertNotContains(respuesta, 'Redes de Computadoras', status_code=404)

    def test_detalle_inexistente_responde_404(self):
        self.client.force_login(self.usuario_ana)
        self.assertEqual(self.client.get(reverse('materia_detalle', args=[999999])).status_code, 404)

    def test_detalle_muestra_la_nota(self):
        Calificacion.objects.create(matricula=self.m_web, nota=Decimal('85.50'), observacion='Buen trabajo')
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.get(reverse('materia_detalle', args=[self.m_web.pk]))
        self.assertContains(respuesta, '85.50')
        self.assertContains(respuesta, 'Buen trabajo')

    # --- Mis calificaciones ------------------------------------------------

    def test_calificaciones_y_promedio_solo_propios(self):
        Calificacion.objects.create(matricula=self.m_web, nota=80)
        Calificacion.objects.create(matricula=self.m_bd, nota=100)
        Calificacion.objects.create(matricula=self.m_redes_luis, nota=10)
        self.client.force_login(self.usuario_ana)
        contexto = self.client.get(reverse('mis_calificaciones')).context
        self.assertEqual(contexto['total_notas'], 2)
        self.assertEqual(contexto['promedio'], Decimal('90'))

    def test_calificaciones_filtran_por_periodo(self):
        Calificacion.objects.create(matricula=self.m_web, nota=80)
        Calificacion.objects.create(matricula=self.m_bd, nota=100)
        self.client.force_login(self.usuario_ana)
        contexto = self.client.get(reverse('mis_calificaciones'), {'periodo': self.periodo1.pk}).context
        self.assertEqual(contexto['total_notas'], 1)
        self.assertEqual(contexto['promedio'], Decimal('80'))

    def test_materia_sin_nota_aparece_como_sin_nota(self):
        Calificacion.objects.create(matricula=self.m_web, nota=Decimal('75.25'))
        self.client.force_login(self.usuario_ana)
        respuesta = self.client.get(reverse('mis_calificaciones'))
        self.assertContains(respuesta, '75.25')
        self.assertContains(respuesta, 'Sin nota')

    def test_sin_notas_el_promedio_es_none(self):
        self.client.force_login(self.usuario_luis)
        contexto = self.client.get(reverse('mis_calificaciones')).context
        self.assertEqual(contexto['total_notas'], 0)
        self.assertIsNone(contexto['promedio'])
