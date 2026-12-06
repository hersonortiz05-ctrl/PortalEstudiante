# Portal de Estudiantes

Proyecto integrador de **IIT4013 Desarrollo de Aplicaciones Web** (Universidad José Cecilio del Valle, III período 2026). Grupo 1.

Aplicación web que reúne en un solo lugar la información académica de un estudiante (perfil, materias matriculadas, calificaciones y avisos) y permite a la administración mantener esos registros. Funciona con **datos ficticios**: no se conecta con sistemas institucionales.

## Problema y objetivo

La información académica dispersa dificulta que el estudiante dé seguimiento a sus materias, notas y avisos. El portal la centraliza con acceso por roles (**Administrador** y **Estudiante**), de modo que cada estudiante consulta únicamente sus propios datos.

## Tecnologías

| Capa | Tecnología |
|---|---|
| Backend | Python 3.13 y Django 6.1 |
| Base de datos | PostgreSQL en Supabase (obligatorio; no hay SQLite) |
| Frontend | HTML5, CSS3 y JavaScript mínimo |
| Archivos estáticos | WhiteNoise |
| Servidor de producción | Gunicorn en Render |
| Control de versiones | Git y GitHub |

## Estado actual

| Funcionalidad | Estado |
|---|---|
| Modelos, restricciones y datos de prueba | Implementado |
| Login, logout, roles y permisos | Implementado |
| Panel principal (dashboard) | Implementado |
| Gestión de carreras, períodos y cursos | Implementado |
| Gestión de matrículas y calificaciones | Implementado |
| Perfil, "mis materias" y "mis calificaciones" | En desarrollo (Sprint 1b) |
| Gestión de estudiantes | En desarrollo (Sprint 1b) |
| Avisos académicos | En desarrollo (Sprint 1b) |
| Despliegue en Render | En preparación (ver `docs/despliegue_render.md`) |

Esta tabla se actualiza al integrar cada paquete.

## Estructura del proyecto

```
PortalEstudiante/
├── manage.py
├── requirements.txt
├── build.sh                 # comandos de construcción para Render
├── render.yaml              # blueprint opcional de Render
├── .env.example             # variables de entorno (sin valores secretos)
├── config/                  # settings, urls, wsgi y asgi
├── apps/
│   ├── usuarios/            # login, logout, grupos y permisos
│   ├── academico/           # carreras, períodos, cursos, estudiantes, matrículas y calificaciones
│   ├── avisos/              # avisos académicos
│   └── principal/           # dashboard
├── templates/               # plantillas compartidas (base.html)
├── static/                  # estilos y scripts
├── media/
└── docs/                    # análisis, arquitectura, modelo de datos y evidencias
```

## Instalación (Windows, CMD)

Requisitos: Python 3.13, Git y una base PostgreSQL (Supabase o local).

```bat
git clone https://github.com/hersonortiz05-ctrl/PortalEstudiante.git
cd PortalEstudiante
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Abre `.env` en un editor y completa los valores (ver tabla siguiente). El archivo `.env` debe figurar en `.gitignore`: **nunca se sube a GitHub** ni se comparte por capturas.

### Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `SECRET_KEY` | Sí | Clave secreta de Django. Genera una con `python -c "import secrets; print(secrets.token_urlsafe(50))"`. |
| `DATABASE_URL` | Sí | Cadena de conexión PostgreSQL (`postgresql://...`). Para Supabase usa el *Session pooler*. Sin ella el proyecto no arranca. |
| `DATABASE_SSL_REQUIRE` | No | `True` para Supabase (por defecto). `False` solo con PostgreSQL local. |
| `DEBUG` | No | `True` solo en desarrollo. Por defecto `False`. |
| `ALLOWED_HOSTS` | No | Hosts permitidos, separados por comas (ej. `127.0.0.1,localhost`). |
| `CSRF_TRUSTED_ORIGINS` | No | Orígenes de confianza, separados por comas (ej. `https://mi-sitio.onrender.com`). |
| `DEMO_PASSWORD` | Para datos demo | Contraseña de las cuentas ficticias. Debe cumplir los validadores de Django. |
| `RENDER_EXTERNAL_HOSTNAME` | No | La define Render automáticamente; se añade a los hosts y orígenes permitidos. |

### Preparar la base y ejecutar

```bat
python manage.py migrate
python manage.py crear_grupos
python manage.py cargar_datos_demo
python manage.py runserver
```

Abre http://127.0.0.1:8000 e inicia sesión. `cargar_datos_demo` crea las cuentas ficticias `demo.admin` (Administrador) y `demo.ana`, `demo.luis`, `demo.sofia` (Estudiante), todas con la contraseña de `DEMO_PASSWORD`. El comando puede repetirse sin duplicar datos.

## Rutas principales

| Ruta | Acceso | Descripción |
|---|---|---|
| `/login/` | Público | Inicio de sesión |
| `/` | Autenticado | Panel principal |
| `/gestion/carreras/`, `/gestion/periodos/`, `/gestion/cursos/` | Administrador | Catálogos académicos |
| `/gestion/matriculas/`, `/gestion/calificaciones/` | Administrador | Matrículas y notas |
| `/admin/` | Personal autorizado | Administración de Django |

## Pruebas

```bat
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

La suite crea y elimina una base `test_...`, por lo que la cuenta de PostgreSQL necesita permiso `CREATEDB`. **No la ejecutes contra la base de producción.**

## Reglas de integridad

- Una matrícula es única por estudiante, curso y período.
- La calificación es de 0 a 100 (máximo dos decimales) y cada matrícula tiene a lo sumo una.
- El cierre de un período no puede ser anterior a su inicio.
- No se elimina un registro con dependencias (claves foráneas con `PROTECT`); la interfaz muestra un mensaje en lugar de fallar.

## Documentación

- `docs/entrega_1/` — análisis de requisitos, modelo y diccionario de datos, navegación y arquitectura.
- `docs/tarea_3_1/` — consultas SQL y pruebas de restricciones.
- `docs/tarea_3_2/` — guía de evidencias de Git.
- `docs/despliegue_render.md` — publicación en Render.

## Flujo de trabajo

Cada integrante trabaja en su rama `dev/<nombre>`, abre un Pull Request hacia `develop` y otro integrante lo revisa. `main` recibe `develop` solo cuando está estable. Los commits tienen mensajes descriptivos y se hacen con la cuenta de GitHub de cada autor.

## Equipo

Herson · Amaris · Antonid · Paola · Robert

## Enlaces

- Repositorio: https://github.com/hersonortiz05-ctrl/PortalEstudiante
- Aplicación publicada: pendiente de despliegue
