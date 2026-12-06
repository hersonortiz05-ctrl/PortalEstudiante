# Arquitectura técnica · Portal de Estudiantes

Documento de la Entrega 1 (criterio "Arquitectura técnica": definición de Django, Supabase, GitHub y estrategia de desarrollo).

## 1. Visión general

Aplicación web monolítica en **Django** que sigue el patrón MTV (modelo, plantilla, vista). La persistencia está en **PostgreSQL alojado en Supabase**, el código se administra en **GitHub** y la publicación se hace en **Render**.

```mermaid
flowchart LR
    U[Navegador<br/>computadora, tablet o móvil] -->|HTTPS| R[Render<br/>Gunicorn + Django]
    R -->|archivos estáticos| W[WhiteNoise]
    R -->|SQL por conexión TLS| S[(Supabase<br/>PostgreSQL)]
    G[GitHub<br/>repositorio] -->|despliegue desde main| R
    D[Equipo<br/>ramas dev/nombre] -->|Pull Request| G
```

## 2. Tecnologías y su función

| Tecnología | Función en el proyecto |
|---|---|
| Django 6.1 | Vistas, formularios, autenticación, permisos, ORM y plantillas |
| PostgreSQL (Supabase) | Datos, relaciones y restricciones (PK, FK, UNIQUE, NOT NULL, CHECK) |
| HTML, CSS, JavaScript | Interfaz responsive (360, 768 y 1366 px) |
| WhiteNoise | Sirve los archivos estáticos desde la propia aplicación |
| Gunicorn | Servidor de aplicación en producción |
| Git y GitHub | Historial, ramas, Pull Requests y revisión |
| Render | Publicación con URL pública |

## 3. Separación por capas

| Capa | Dónde vive | Responsabilidad |
|---|---|---|
| Presentación | `templates/`, `static/`, plantillas de cada app | Mostrar datos; no contiene lógica de negocio |
| Lógica de negocio | `views.py`, `forms.py`, `permisos.py` de cada app | Reglas, validaciones y control de acceso |
| Persistencia | `models.py` y migraciones | Estructura de datos y restricciones |

## 4. Estructura de aplicaciones

| App | Responsabilidad |
|---|---|
| `config/` | Configuración (variables de entorno), URLs raíz, WSGI y ASGI |
| `apps/usuarios` | Login, logout, grupos (Administrador y Estudiante), mixins y filtros de roles |
| `apps/academico` | Carreras, períodos, cursos, estudiantes, matrículas y calificaciones |
| `apps/avisos` | Avisos académicos con vigencia |
| `apps/principal` | Panel principal y navegación |

La gestión administrativa reutiliza una base común (`apps/academico/gestion.py`: listado con búsqueda y paginación, creación, edición y borrado protegido) y plantillas genéricas, para no duplicar código entre módulos.

## 5. Modelo de datos (resumen)

`auth_user` 1:1 `academico_estudiante`; `academico_estudiante` N:1 `academico_carrera`; `academico_matricula` relaciona estudiante, curso y período (única por el trío); `academico_calificacion` 1:1 `academico_matricula`; `avisos_aviso` pertenece a un autor y, opcionalmente, a un curso. El diagrama ER y el diccionario completo están en `docs/entrega_1/modelo_diccionario.md`.

## 6. Seguridad

- Secretos y cadena de conexión solo en variables de entorno; `.env` no se versiona.
- Roles por grupos de Django, verificados en el servidor (`SoloAdministradorMixin`, `SoloEstudianteMixin`).
- Un estudiante solo consulta datos propios: el dueño se obtiene de `request.user`, no de un identificador enviado por el navegador.
- Protección CSRF en todo formulario POST; cierre de sesión solo por POST.
- Con `DEBUG=False`: redirección a HTTPS y cookies de sesión y CSRF seguras.
- Validación en formularios y restricciones en la base de datos (doble barrera).

## 7. Configuración por entorno

Todo lo que cambia entre desarrollo y producción se lee del entorno (`SECRET_KEY`, `DEBUG`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`). `config/settings.py` rechaza arrancar sin una conexión PostgreSQL, para que nadie trabaje por error con una base distinta a la de producción. La lista completa está en el `README.md`.

## 8. Estrategia de desarrollo con Git

```
main        ← versión estable (se publica en Render)
 └─ develop ← integración del equipo
     ├─ dev/herson
     ├─ dev/amaris
     ├─ dev/antonid
     ├─ dev/paola
     └─ dev/robert
```

1. Cada integrante crea su rama `dev/<nombre>` a partir de `develop`.
2. Sube sus cambios con commits descriptivos y abre un Pull Request hacia `develop`.
3. Otro integrante lo revisa; se integra siguiendo el orden de dependencias del equipo.
4. Cuando `develop` está estable, se integra en `main` mediante Pull Request.
5. Nadie hace *push* directo a `main` ni a `develop`.

Los paquetes dependen entre sí (modelos → permisos → catálogos → plantillas), por lo que el orden de integración es Herson, Antonid, Amaris, Paola y Robert.

## 9. Despliegue

Render construye con `build.sh` (instalar dependencias, `collectstatic`, `migrate`, `crear_grupos`) y arranca con `gunicorn config.wsgi:application`. El procedimiento está en `docs/despliegue_render.md`.

## 10. Decisiones técnicas

| Decisión | Motivo |
|---|---|
| PostgreSQL obligatorio, sin SQLite | Evitar diferencias entre desarrollo y producción |
| Claves foráneas con `PROTECT` | Conservar el historial académico; impedir borrados en cascada |
| Roles con grupos de Django | Mecanismo estándar, sin tablas propias adicionales |
| Vistas basadas en clases con base común | Reutilizar listado, búsqueda y borrado protegido |
| Plantillas compartidas de la interfaz | Consistencia visual y menos duplicación |
