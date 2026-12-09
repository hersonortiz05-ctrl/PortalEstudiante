"""Matriz de acceso: quién puede entrar a cada ruta del portal.

La primera prueba obliga a clasificar TODA ruta nueva: si alguien agrega una ruta y no decide
quién puede abrirla, la suite falla y el nombre aparece en el mensaje. Así ninguna queda abierta por olvido.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import NoReverseMatch, get_resolver, reverse

from apps.academico.models import Carrera, Estudiante

PK_INEXISTENTE = 999999

PUBLICAS = {'login', 'logout', 'salud'}
SOLO_AUTENTICADAS = {'dashboard', 'contrasena_cambiar'}
DE_ESTUDIANTE = {
    'perfil', 'perfil_editar', 'mis_materias', 'materia_detalle', 'mis_calificaciones', 'avisos_lista', 'aviso_detalle',
}
DE_DETALLE = {'materia_detalle', 'aviso_detalle'}
ENTIDADES_ADMIN = ['carrera', 'periodo', 'curso', 'estudiante', 'matricula', 'calificacion', 'aviso']
DE_ADMINISTRADOR = {f'{entidad}_{accion}' for entidad in ENTIDADES_ADMIN for accion in ('lista', 'crear', 'editar', 'eliminar')}
PRIVADAS = SOLO_AUTENTICADAS | DE_ESTUDIANTE | DE_ADMINISTRADOR


def nombres_de_ruta():
    return {nombre for nombre in get_resolver().reverse_dict.keys() if isinstance(nombre, str)}


def url_de(nombre):
    try:
        return reverse(nombre)
    except NoReverseMatch:
        return reverse(nombre, args=[PK_INEXISTENTE])


def privadas_existentes(*grupos):
    return sorted(set().union(*grupos) & nombres_de_ruta())


def abrir(usuario, nombre, metodo='get', **extra):
    cliente = Client(**extra)
    if usuario is not None:
        cliente.force_login(usuario)
    return getattr(cliente, metodo)(url_de(nombre), **({'data': {}} if metodo == 'post' else {}))


def crear_usuario(username, grupo=None):
    usuario = get_user_model().objects.create_user(username=username)
    if grupo:
        usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


@override_settings(SECURE_SSL_REDIRECT=False)
class MatrizDeAccesoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        cls.estudiante = crear_usuario('ana', 'Estudiante')
        cls.sin_rol = crear_usuario('sinrol')
        carrera = Carrera.objects.create(codigo='INF', nombre='Informática')
        Estudiante.objects.create(user=cls.estudiante, carrera=carrera, codigo='A001')

    def test_toda_ruta_esta_clasificada(self):
        sin_clasificar = nombres_de_ruta() - (PUBLICAS | PRIVADAS)
        self.assertFalse(
            sin_clasificar,
            f'Rutas sin clasificar: {sorted(sin_clasificar)}. Decidí quién puede abrirlas y agregalas a la matriz.',
        )

    def test_anonimo_es_enviado_a_login_en_toda_ruta_privada(self):
        for nombre in privadas_existentes(PRIVADAS):
            with self.subTest(ruta=nombre):
                respuesta = abrir(None, nombre)
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn(reverse('login'), respuesta.url)

    def test_estudiante(self):
        for nombre in privadas_existentes(SOLO_AUTENTICADAS, DE_ESTUDIANTE):
            with self.subTest(ruta=nombre):
                esperado = 404 if nombre in DE_DETALLE else 200
                self.assertEqual(abrir(self.estudiante, nombre).status_code, esperado)
        for nombre in privadas_existentes(DE_ADMINISTRADOR):
            with self.subTest(ruta=nombre):
                self.assertEqual(abrir(self.estudiante, nombre).status_code, 403)

    def test_administrador(self):
        for nombre in privadas_existentes(SOLO_AUTENTICADAS):
            with self.subTest(ruta=nombre):
                self.assertEqual(abrir(self.admin, nombre).status_code, 200)
        for nombre in privadas_existentes(DE_ESTUDIANTE):
            with self.subTest(ruta=nombre):
                self.assertEqual(abrir(self.admin, nombre).status_code, 403)
        for nombre in privadas_existentes(DE_ADMINISTRADOR):
            with self.subTest(ruta=nombre):
                esperado = 404 if nombre.endswith(('_editar', '_eliminar')) else 200
                self.assertEqual(abrir(self.admin, nombre).status_code, esperado)

    def test_cuenta_sin_rol_solo_puede_cambiar_su_contrasena(self):
        for nombre in privadas_existentes(PRIVADAS):
            with self.subTest(ruta=nombre):
                esperado = 200 if nombre == 'contrasena_cambiar' else 403
                self.assertEqual(abrir(self.sin_rol, nombre).status_code, esperado)

    def test_post_sin_permiso_no_ejecuta_nada(self):
        for nombre in privadas_existentes(DE_ADMINISTRADOR):
            with self.subTest(ruta=nombre):
                self.assertEqual(abrir(self.estudiante, nombre, 'post').status_code, 403)
                self.assertEqual(abrir(self.sin_rol, nombre, 'post').status_code, 403)
                self.assertEqual(abrir(None, nombre, 'post').status_code, 302)

    def test_csrf_exigido_en_toda_ruta_que_recibe_formularios(self):
        formularios_admin = [n for n in privadas_existentes(DE_ADMINISTRADOR) if not n.endswith('_lista')]
        formularios_estudiante = privadas_existentes({'perfil_editar', 'contrasena_cambiar'})
        for usuario, rutas in ((self.admin, formularios_admin), (self.estudiante, formularios_estudiante), (None, ['login', 'logout'])):
            for nombre in rutas:
                with self.subTest(ruta=nombre):
                    self.assertEqual(abrir(usuario, nombre, 'post', enforce_csrf_checks=True).status_code, 403)

    def test_get_a_logout_no_cierra_la_sesion(self):
        cliente = Client()
        cliente.force_login(self.estudiante)
        self.assertEqual(cliente.get(reverse('logout')).status_code, 405)
        self.assertEqual(cliente.get(reverse('perfil')).status_code, 200)


@override_settings(SECURE_SSL_REDIRECT=False)
class SesionYEncabezadosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario('gestor', 'Administrador')
        cls.admin.set_password('Cielo-Abierto!3729')
        cls.admin.save()
        cls.estudiante = crear_usuario('ana', 'Estudiante')
        cls.estudiante.set_password('Cielo-Abierto!3729')
        cls.estudiante.save()
        Estudiante.objects.create(user=cls.estudiante, carrera=Carrera.objects.create(codigo='INF', nombre='Informática'), codigo='A001')

    def iniciar_sesion(self, usuario):
        cliente = Client()
        respuesta = cliente.post(reverse('login'), {'username': usuario.username, 'password': 'Cielo-Abierto!3729'})
        self.assertEqual(respuesta.status_code, 302)
        return cliente, respuesta

    def test_cerrar_sesion_bloquea_las_paginas_privadas(self):
        casos = ((self.estudiante, ['perfil', 'mis_materias', 'mis_calificaciones', 'avisos_lista']),
                 (self.admin, ['curso_lista', 'estudiante_lista', 'aviso_lista']))
        for usuario, rutas in casos:
            cliente, _ = self.iniciar_sesion(usuario)
            for nombre in rutas:
                self.assertEqual(cliente.get(reverse(nombre)).status_code, 200)
            self.assertEqual(cliente.post(reverse('logout')).status_code, 302)
            for nombre in rutas:
                with self.subTest(usuario=usuario.username, ruta=nombre):
                    respuesta = cliente.get(reverse(nombre))
                    self.assertEqual(respuesta.status_code, 302)
                    self.assertIn(reverse('login'), respuesta.url)

    def test_la_cookie_de_sesion_no_es_legible_desde_javascript(self):
        _, respuesta = self.iniciar_sesion(self.estudiante)
        self.assertTrue(respuesta.cookies['sessionid']['httponly'])

    def test_encabezados_de_seguridad_basicos(self):
        respuesta = self.client.get(reverse('login'))
        self.assertEqual(respuesta['X-Frame-Options'], 'DENY')
        self.assertEqual(respuesta['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(respuesta['Referrer-Policy'], 'same-origin')

    def test_el_login_no_redirige_a_sitios_externos(self):
        for destino in ('https://sitio-externo.example/', '//sitio-externo.example/', 'javascript:alert(1)'):
            with self.subTest(destino=destino):
                respuesta = Client().post(
                    reverse('login') + f'?next={destino}',
                    {'username': 'ana', 'password': 'Cielo-Abierto!3729'},
                )
                self.assertEqual(respuesta.status_code, 302)
                self.assertTrue(respuesta.url.startswith('/'), respuesta.url)
                self.assertFalse(respuesta.url.startswith('//'), respuesta.url)

    def test_credenciales_incorrectas_no_inician_sesion(self):
        respuesta = Client().post(reverse('login'), {'username': 'ana', 'password': 'incorrecta'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn('sessionid', respuesta.cookies)
