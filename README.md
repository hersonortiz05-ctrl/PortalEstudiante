# Portal de Estudiantes

Proyecto integrador de **IIT4013 Desarrollo de Aplicaciones Web** · Universidad José Cecilio del Valle · III período 2026 · Docente: Ing. Josué Octavio Rodríguez Sánchez · **Grupo 1**.

Aplicación web que reúne en un solo lugar la información académica de cada estudiante (perfil, materias, calificaciones y avisos) y permite a la administración mantenerla. Cada estudiante consulta únicamente sus propios datos. Todos los datos del proyecto son **ficticios**.

- Repositorio: https://github.com/hersonortiz05-ctrl/PortalEstudiante
- Aplicación publicada: https://portalestudiante.onrender.com

## Problema y objetivo

La información académica dispersa dificulta que el estudiante dé seguimiento a sus materias, notas y avisos, y que la administración la mantenga ordenada. El portal la centraliza con acceso por roles, validaciones en el servidor y una base de datos con restricciones de integridad.

## Funcionalidades

**Estudiante**

- Inicio con sus materias y el promedio de sus calificaciones.
- Mi perfil: consulta de sus datos y edición de teléfono y dirección (la carrera y el número de cuenta solo los modifica administración).
- Mis materias: búsqueda por código o nombre, filtro por período y detalle de cada materia.
- Mis calificaciones: nota de cada materia, promedio y filtro por período.
- Avisos: avisos vigentes generales y de sus cursos, con búsqueda.
- Cambio de su propia contraseña.

**Administrador**

- Inicio con totales, avisos recientes y últimas matrículas.
- Gestión con listado, búsqueda, paginación, creación, edición y eliminación protegida de: estudiantes, carreras, períodos, cursos, matrículas, calificaciones y avisos.
- Al crear un estudiante se genera su cuenta con una contraseña inicial y el rol Estudiante.
- Los avisos tienen estado (Vigente, Programado, Vencido o Borrador) y se pueden filtrar por él.
- Cambio de su propia contraseña.

**Reglas de negocio**

- Una matrícula es única por estudiante, curso y período.
- Una calificación va de 0 a 100 con hasta dos decimales, y cada matrícula tiene a lo sumo una. Al crear una calificación solo se ofrecen matrículas sin nota.
- El cierre de un período no puede ser anterior a su inicio; lo mismo aplica a las fechas de un aviso.
- Un aviso está **vigente** cuando está publicado, su fecha de inicio ya llegó y no ha vencido. Sin curso, es un aviso general.
- No se elimina un registro con dependencias: las claves foráneas usan `PROTECT` y la interfaz muestra un mensaje.

## Tecnologías

| Capa | Tecnología |
|---|---|
| Backend | Python 3.13 y Django 6.1 |
| Base de datos | PostgreSQL en Supabase (obligatorio; no hay SQLite) |
| Frontend | HTML5, CSS3 y JavaScript mínimo (menú para pantallas pequeñas) |
| Archivos estáticos | WhiteNoise |
| Servidor de producción | Gunicorn en Render |
| Control de versiones | Git y GitHub |

## Estructura del proyecto

```
PortalEstudiante/
├── manage.py
├── requirements.txt
├── build.sh                 # comandos de construcción para Render
├── render.yaml              # blueprint opcional de Render (sin secretos)
├── .env.example             # variables de entorno, sin valores
├── config/                  # settings, urls, wsgi y asgi
├── apps/
│   ├── usuarios/            # login, logout, roles, perfil, vistas del estudiante, cambio de contraseña
│   ├── academico/           # carreras, períodos, cursos, estudiantes, matrículas y calificaciones
│   ├── avisos/              # avisos con vigencia
│   └── principal/           # panel, comprobación de salud y comando crear_administrador
├── templates/               # base.html, partials/, gestion/, usuarios/, avisos/, principal/, 403, 404 y 500
├── static/                  # css/ y js/
├── tests/
└── docs/                    # análisis, modelo de datos, arquitectura y guías
```

Las pruebas automáticas de cada módulo están junto a su código (`test_*.py` y `tests.py`).

## Modelo de datos

| Tabla | Contenido y restricciones principales |
|---|---|
| `auth_user` | Cuentas de acceso (usuario de Django) |
| `academico_carrera` | Código único y nombre |
| `academico_periodo` | Nombre único, fecha de inicio y de fin (fin ≥ inicio) |
| `academico_curso` | Código único, nombre y descripción |
| `academico_estudiante` | Cuenta 1:1, carrera, número de cuenta único, teléfono y dirección |
| `academico_matricula` | Estudiante, curso y período; única por el trío |
| `academico_calificacion` | Matrícula 1:1, nota de 0 a 100, observación |
| `avisos_aviso` | Autor, curso opcional, título, contenido, fechas de publicación y cierre, publicado |

```mermaid
erDiagram
    AUTH_USER ||--o| ESTUDIANTE : "tiene perfil"
    CARRERA ||--o{ ESTUDIANTE : "agrupa"
    ESTUDIANTE ||--o{ MATRICULA : "se matricula"
    CURSO ||--o{ MATRICULA : "recibe"
    PERIODO ||--o{ MATRICULA : "ocurre en"
    MATRICULA ||--o| CALIFICACION : "tiene"
    AUTH_USER ||--o{ AVISO : "publica"
    CURSO |o--o{ AVISO : "dirigido a"

    AUTH_USER {
        int id PK
        string username UK
    }
    CARRERA {
        int id PK
        string codigo UK
        string nombre
    }
    PERIODO {
        int id PK
        string nombre UK
        date fecha_inicio
        date fecha_fin
    }
    CURSO {
        int id PK
        string codigo UK
        string nombre
        text descripcion
    }
    ESTUDIANTE {
        int id PK
        int user_id FK
        int carrera_id FK
        string codigo UK
        string telefono
        string direccion
    }
    MATRICULA {
        int id PK
        int estudiante_id FK
        int curso_id FK
        int periodo_id FK
        datetime fecha_registro
    }
    CALIFICACION {
        int id PK
        int matricula_id FK
        decimal nota
        string observacion
        datetime actualizada_en
    }
    AVISO {
        int id PK
        int autor_id FK
        int curso_id FK
        string titulo
        text contenido
        datetime fecha_publicacion
        datetime fecha_fin
        boolean publicado
    }
```

El diccionario de datos completo está en `docs/entrega_1/modelo_diccionario.md`.

## Requisitos previos

- Python 3.13 y Git.
- Una base PostgreSQL (la de Supabase o una local) y su cadena de conexión.

## Instalación local (Windows, CMD)

```bat
git clone https://github.com/hersonortiz05-ctrl/PortalEstudiante.git
cd PortalEstudiante
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Abrir `.env` en un editor y completar los valores (ver la siguiente sección). El archivo `.env` no se sube a GitHub. Cada ventana nueva de CMD requiere volver a ejecutar `venv\Scripts\activate`.

Preparar la base y ejecutar:

```bat
python manage.py migrate
python manage.py crear_grupos
python manage.py cargar_datos_demo
python manage.py runserver
```

Abrir http://127.0.0.1:8000 e iniciar sesión con una de las cuentas de demostración.

## Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `SECRET_KEY` | Sí | Clave secreta de Django, mínimo 50 caracteres. Generar con `python -c "import secrets; print(secrets.token_urlsafe(50))"`. |
| `DATABASE_URL` | Sí | Cadena de conexión `postgresql://...`. Para Supabase, usar el *Session pooler*. Sin ella el proyecto no arranca. |
| `DATABASE_SSL_REQUIRE` | No | `True` para Supabase; `False` solo con PostgreSQL local. |
| `DEBUG` | No | `True` solo en desarrollo. |
| `ALLOWED_HOSTS` | No | Hosts permitidos, separados por comas. |
| `CSRF_TRUSTED_ORIGINS` | No | Orígenes de confianza (`https://...`), separados por comas. |
| `DEMO_PASSWORD` | Para datos demo | Contraseña de las cuentas de demostración. Debe cumplir las reglas de contraseña de Django. |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ADMIN_EMAIL` | No | Cuenta de administración inicial (`ADMIN_EMAIL` es opcional). Las usa `crear_administrador`. |
| `CARGAR_DATOS_DEMO` | No | `True` carga los datos de demostración durante el despliegue. |
| `LOG_LEVEL` | No | Nivel de registros; `INFO` por defecto. |
| `SECURE_HSTS_SECONDS` | No | Segundos de HSTS en producción; `3600` por defecto. |
| `RENDER_EXTERNAL_HOSTNAME` | No | La define Render; se agrega sola a los hosts y orígenes permitidos. |

Nunca escribir valores reales en el repositorio, en capturas ni en el chat del equipo.

## Comandos de gestión

| Comando | Qué hace |
|---|---|
| `python manage.py crear_grupos` | Crea los grupos Administrador y Estudiante. |
| `python manage.py cargar_datos_demo` | Carga los datos de demostración. Puede repetirse sin duplicar. Requiere `DEMO_PASSWORD`. |
| `python manage.py crear_administrador` | Crea la cuenta de administración con `ADMIN_USERNAME` y `ADMIN_PASSWORD`. Es idempotente y nunca modifica una cuenta existente. Requiere haber ejecutado `crear_grupos`. |

## Cuentas de demostración

`cargar_datos_demo` crea, con la contraseña de `DEMO_PASSWORD`:

| Usuario | Rol |
|---|---|
| `demo.admin` | Administrador |
| `demo.ana`, `demo.luis`, `demo.sofia` | Estudiante |

Los datos incluyen 2 carreras (`INF`, `ADM`), 2 períodos, 4 cursos (`WEB01`, `BD01`, `RED01`, `MAT01`), 6 matrículas, 4 calificaciones y 4 avisos. Los avisos vigentes de la demostración vencen a los 30 días de cargarlos.

## Rutas y permisos

| Ruta | Acceso |
|---|---|
| `/login/` | Público |
| `/logout/` | Cierra la sesión; solo acepta POST |
| `/salud/` | Público; devuelve el estado de la base de datos |
| `/` | Autenticado con rol (panel) |
| `/cuenta/contrasena/` | Autenticado |
| `/perfil/`, `/perfil/editar/` | Estudiante |
| `/materias/`, `/materias/<id>/` | Estudiante (el `id` es de la matrícula; una matrícula ajena responde 404) |
| `/calificaciones/` | Estudiante |
| `/avisos/`, `/avisos/<id>/` | Estudiante (un aviso no vigente o de otro curso responde 404) |
| `/gestion/estudiantes/`, `/gestion/carreras/`, `/gestion/periodos/`, `/gestion/cursos/`, `/gestion/matriculas/`, `/gestion/calificaciones/`, `/gestion/avisos/` | Administrador; cada una con `crear/`, `<id>/editar/` y `<id>/eliminar/` |
| `/admin/` | Personal autorizado de Django |

Un visitante anónimo es enviado a `/login/`. Un estudiante recibe 403 en `/gestion/` y un administrador recibe 403 en las vistas del estudiante.

## Pruebas

```bat
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --keepdb --noinput
```

- La suite crea una base temporal `test_...`, por lo que la cuenta de PostgreSQL necesita el permiso `CREATEDB`. **No ejecutarla contra la base de producción.**
- Contra Supabase es lenta (varios minutos) por la latencia de red; una base PostgreSQL local la reduce a segundos.
- Durante la corrida aparecen líneas `WARNING` con trazas de `Forbidden` y `Not Found`: son esperadas, porque las pruebas verifican justamente los accesos denegados, las rutas inexistentes y el rechazo de formularios sin token CSRF. El resultado válido es el final: `OK`.
- Para ejecutar solo un módulo: `python manage.py test apps.avisos --keepdb --noinput`.

## Seguridad

- Contraseñas cifradas; validadores de contraseña de Django.
- Protección CSRF en todos los formularios; el cierre de sesión solo acepta POST.
- Control de roles en el servidor mediante grupos de Django.
- Cada estudiante solo ve sus datos: el servidor usa la sesión y nunca un identificador enviado por el navegador.
- El inicio de sesión no redirige a sitios externos.
- Secretos únicamente en variables de entorno; `.env` fuera del repositorio.
- Con `DEBUG=False`: redirección a HTTPS, cookies de sesión y CSRF seguras y HSTS.
- Páginas de error 403, 404 y 500 propias, sin detalles internos.

## Despliegue en Render

1. Crear un **Web Service** conectado al repositorio (rama `main`).
2. **Build Command:** `bash build.sh`. **Start Command:** `gunicorn config.wsgi:application`. **Health Check Path:** `/salud/`.
3. Configurar las variables de entorno de la tabla anterior (como mínimo `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL` y `DATABASE_SSL_REQUIRE=True`).
4. Desplegar y verificar: abrir `/salud/` (debe mostrar `{"estado": "ok"}`), iniciar sesión con cada rol y comprobar que un dato creado persiste tras reiniciar el servicio.

`build.sh` instala las dependencias, ejecuta `collectstatic`, `migrate` y `crear_grupos`; ejecuta `crear_administrador` solo si existe `ADMIN_USERNAME`, y `cargar_datos_demo` solo si `CARGAR_DATOS_DEMO=True`. Después del primer despliegue se puede eliminar `ADMIN_PASSWORD` del panel, porque el comando no modifica cuentas existentes. `render.yaml` es un blueprint opcional que no contiene secretos.

La guía paso a paso y los problemas frecuentes están en `docs/despliegue_render.md`.

## Flujo de trabajo

Cada integrante trabaja en su propia rama (`dev/<nombre>`), abre un Pull Request hacia `develop` y otro integrante lo revisa. `main` recibe `develop` cuando está estable. Los commits son descriptivos y se hacen con la cuenta de GitHub de cada autor. La evidencia de commits, ramas y merges se explica en `docs/tarea_3_2/evidencias_git.md`.

## Documentación

| Documento | Contenido |
|---|---|
| `docs/entrega_1/analisis_requisitos.md` | Problema, objetivos, alcance y requisitos |
| `docs/entrega_1/modelo_diccionario.md` | Modelo entidad-relación y diccionario de datos |
| `docs/entrega_1/navegacion.md` | Mapa de navegación |
| `docs/entrega_1/arquitectura.md` | Arquitectura técnica y estrategia de desarrollo |
| `docs/tarea_3_1/consultas_y_restricciones.sql` | Consultas SQL y pruebas de restricciones |
| `docs/tarea_3_2/evidencias_git.md` | Cómo demostrar commits, ramas y merges |
| `docs/despliegue_render.md` | Guía de despliegue |
| `docs/amaris/sprint2/manual_de_usuario.docx` | Manual de usuario |

## Limitaciones conocidas

- No hay recuperación de contraseña por correo: un estudiante que la olvida depende de administración.
- No hay límite de intentos de inicio de sesión.
- Las pruebas automáticas contra Supabase son lentas por la latencia de red.
- Según el plan de Render, el servicio puede tardar en responder después de un período de inactividad.

## Equipo

| Integrante | Responsabilidad principal |
|---|---|
| Herson | Scrum Master: repositorio, configuración, Supabase, modelos y despliegue en Render |
| Amaris | Product Owner: catálogos, avisos y documentación |
| Antonid | Acceso, roles, perfil, gestión de estudiantes y pruebas |
| Paola | Diseño visual: HTML y CSS |
| Robert | Datos de prueba, pruebas manuales y evidencias |
