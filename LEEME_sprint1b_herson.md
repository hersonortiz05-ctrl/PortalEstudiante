# Sprint 1b · Herson

Matrículas y calificaciones (gestión administrativa), indicadores del panel, preparación para Render y documentación técnica.

Base: repositorio hersonortiz05-ctrl/PortalEstudiante, rama `develop` con el Sprint 1a ya integrado. Django 6.1.3 y PostgreSQL de Supabase obligatorio. Fecha objetivo de integración: antes del 30/11/2026 (Tarea 3.2); despliegue en Render a más tardar el 01/12/2026; Entrega 1 el 03/12/2026.

El código y los documentos de este paquete fueron preparados con asistencia de IA. Cada integrante debe revisarlo, ejecutarlo y comprenderlo antes de presentarlo como trabajo propio; en la defensa se pregunta por lo que cada quien entregó.

Orden de integración: Herson → Antonid → Amaris → Paola → Robert. Este paquete va primero.

## Alcance

- CRUD administrativo de **matrículas** (`/gestion/matriculas/`) y **calificaciones** (`/gestion/calificaciones/`): listado con búsqueda y paginación, crear, editar y eliminar con protección.
- Validaciones con mensajes comprensibles: matrícula duplicada (estudiante + curso + período), nota fuera de 0–100 o con más de dos decimales, una sola calificación por matrícula. Al crear una calificación solo se ofrecen matrículas sin nota; al editarla, la matrícula queda fija.
- Reutiliza `apps/academico/gestion.py` y las plantillas genéricas `gestion/*` de Amaris; no se duplicó código ni se crearon plantillas nuevas.
- Panel principal: nuevas variables de contexto (ver "Peticiones y dependencias").
- Render: `build.sh`, `render.yaml` opcional y reconocimiento automático del host de Render en `settings.py`.
- Documentos: `README.md`, arquitectura, guía de evidencias de Git (Tarea 3.2) y guía de despliegue.

No se modificaron modelos ni se incluyen migraciones. No hay secretos en el paquete.

## Archivos

Nuevos:

- `apps/academico/matriculas_forms.py`: formularios de matrícula y calificación con sus validaciones.
- `apps/academico/matriculas_views.py`: vistas de lista, crear, editar y eliminar, basadas en `gestion.py`.
- `apps/academico/urls_matriculas.py`: rutas `matricula_*` y `calificacion_*`.
- `apps/academico/test_matriculas.py`: pruebas del módulo y de los indicadores del panel.
- `build.sh`: instala dependencias, `collectstatic`, `migrate` y `crear_grupos`.
- `render.yaml`: blueprint opcional de Render sin secretos.
- `docs/entrega_1/arquitectura.md`: arquitectura técnica (criterio de la Entrega 1).
- `docs/tarea_3_2/evidencias_git.md`: guía para demostrar commits, ramas y merge.
- `docs/despliegue_render.md`: pasos, variables y solución de problemas.

Modificados respecto del Sprint 1a:

- `config/urls.py`: añade `include('apps.academico.urls_matriculas')`.
- `config/settings.py`: añade el host de Render (`RENDER_EXTERNAL_HOSTNAME`) a `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS`.
- `apps/principal/views.py`: añade variables de contexto al panel; las anteriores se conservan.
- `README.md`: reemplaza el README inicial. Si el repositorio ya tiene uno con cambios propios, comparar con `git diff` antes de aceptar.

## Importante: cambio frente al reparto previo

Las rutas de matrículas se conectan desde `config/urls.py` (archivo de Herson), no desde `apps/academico/urls.py`. Así este paquete funciona y se prueba solo, sin esperar a que otra persona integre su parte. Por lo tanto **Amaris no necesita modificar `apps/academico/urls.py` para las matrículas**.

## Preparación

- Python 3.13, Git y entorno virtual activado. PostgreSQL de desarrollo con permiso CREATEDB para las pruebas; no ejecutarlas contra Supabase de producción.
- `.env` privado con `SECRET_KEY`, `DATABASE_URL`, `DEBUG` y `DEMO_PASSWORD` (ver `.env.example`).
- `git status` limpio antes de extraer. Si hay trabajo pendiente, guardarlo primero.
- Este paquete **no incluye `requirements.txt`** para no pisar el del repositorio. Verificar que contenga lo necesario para Render (`gunicorn`, `whitenoise`, `dj-database-url`, `python-dotenv`, `psycopg[binary]` y Django):

```bat
type requirements.txt
```

## Comandos en CMD

Cambiar `RUTA_DEL_REPO`. Guardar el ZIP en Descargas. Ejecutar por bloques y detenerse si algo falla.

```bat
cd "RUTA_DEL_REPO"
git fetch origin
git checkout develop
git pull origin develop
git status
git checkout -b dev/herson
powershell -Command "Expand-Archive -Path '%USERPROFILE%\Downloads\sprint1b_herson.zip' -DestinationPath . -Force"
git status
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.academico apps.usuarios
```

`makemigrations --check` no debe pedir migraciones nuevas. Si `git status` muestra archivos modificados que no figuran en la lista de arriba, no agregarlos.

Revisar cambios y preparar el commit con rutas explícitas:

```bat
git diff
git add "apps/academico/matriculas_forms.py"
git add "apps/academico/matriculas_views.py"
git add "apps/academico/urls_matriculas.py"
git add "apps/academico/test_matriculas.py"
git add "apps/principal/views.py"
git add "config/settings.py"
git add "config/urls.py"
git add "build.sh"
git add "render.yaml"
git add "README.md"
git add "docs/entrega_1/arquitectura.md"
git add "docs/tarea_3_2/evidencias_git.md"
git add "docs/despliegue_render.md"
git add "LEEME_sprint1b_herson.md"
git diff --cached
git commit -m "S1B-H: matrículas y calificaciones, preparación para Render y documentación técnica"
git push -u origin dev/herson
```

`git diff --cached` debe mostrar solo los archivos de la lista. No agregar `.env`.

## Cómo probar

1. `python manage.py runserver` e iniciar sesión como `demo.admin` (tras `cargar_datos_demo`).
2. Abrir `/gestion/matriculas/` y `/gestion/calificaciones/` escribiendo la ruta (el menú lo añade Paola).
3. Crear una matrícula repetida: debe rechazarse con mensaje claro.
4. Registrar notas `-1`, `101` y `85.50`: las dos primeras se rechazan; la tercera se acepta (caso P07).
5. Intentar eliminar una matrícula con nota: debe aparecer el mensaje de registros relacionados.
6. Iniciar sesión como `demo.ana` y abrir `/gestion/matriculas/`: debe responder 403.
7. En el panel, comprobar que `demo.admin` ve los totales y que `demo.ana` solo los suyos.

## Estado de verificación

- Verificado: todos los archivos Python compilan sin errores de sintaxis; `build.sh` y `render.yaml` son válidos en sintaxis.
- **No ejecutado:** `manage.py check`, las pruebas ni la aplicación completa, porque el entorno donde se preparó el paquete no tiene Django ni PostgreSQL. Las pruebas están escritas pero **pendientes de ejecutar** por Herson; ante cualquier fallo, anotarlo en el registro de defectos de Robert en lugar de ocultarlo.
- No probado contra Supabase real ni contra Render.

## Título y descripción del Pull Request

Base: `develop`. Compare: `dev/herson`. Revisor: Amaris.

Título: `S1B-H: matrículas y calificaciones, preparación para Render y documentación técnica`

Descripción (completar con datos reales):

1. Alcance y revisión personal del material asistido: ______
2. Archivos modificados respecto del paquete: ______
3. Pruebas ejecutadas y resultado (comando, fecha, salida real): ______
4. Evidencias y limitaciones: ______
5. Revisor solicitado: Amaris

## Preguntas para la defensa

1. ¿Por qué `CalificacionForm` solo ofrece matrículas sin nota al crear y bloquea la matrícula al editar?
2. ¿Qué garantiza que no existan dos matrículas iguales: el formulario, la base de datos o ambos? ¿Qué pasa si falla el formulario?
3. ¿Qué diferencia hay entre `UniqueConstraint`, `CheckConstraint` y las validaciones de campo? ¿Dónde se aplica cada una a la nota?
4. ¿Qué hace `on_delete=PROTECT` y cómo se ve en la interfaz?
5. ¿Para qué sirve `select_related` en las listas?
6. ¿Cómo reutilizan las vistas de matrículas el código de `gestion.py`?
7. ¿Por qué el promedio del estudiante se calcula con `request.user` y no con un identificador recibido?
8. ¿Qué hace `build.sh` y por qué se detiene ante el primer error?
9. ¿Qué variables de entorno necesita Render y por qué ninguna se sube a GitHub?
10. ¿Por qué se agrega `RENDER_EXTERNAL_HOSTNAME` a `ALLOWED_HOSTS` y a `CSRF_TRUSTED_ORIGINS`?

## Peticiones y dependencias

- **Paola:** añadir al menú de `templates/base.html` y a la barra de `templates/gestion/base.html` (si la sustituye) los enlaces a `matricula_lista` y `calificacion_lista`, solo visibles para administración. Variables nuevas del panel para su plantilla: administrador → `total_calificaciones`, `matriculas_sin_nota`, `avisos_vigentes`; estudiante → `total_materias`, `total_notas`, `promedio` (puede ser `None`: mostrar "Sin notas" en ese caso). Las variables existentes no cambian.
- **Amaris:** `gestion/base.html` no enlaza matrículas ni calificaciones; si no lo hace Paola, añadir los enlaces. No modifica `apps/academico/urls.py` por este paquete.
- **Antonid:** su CRUD de estudiantes también debe conectarse sin depender de otro paquete; ver su LEEME.
- **Robert:** casos P06 (matrícula duplicada) y P07 (notas -1, 101 y 85.50) ya pueden ejecutarse tras integrar este paquete. Ejecutarlos y anotar el resultado real.
- **Todos:** actualizar la rama con `develop` antes de abrir su Pull Request.
- **Petición a Herson (a sí mismo):** confirmar que `requirements.txt` y `.gitignore` del repositorio cumplen lo indicado en "Preparación" antes del despliegue.

## Registro individual (completar)

- Fecha y hora real de la sesión: ______
- Qué hice yo (con mis palabras): ______
- Qué parte del material revisé y modifiqué: ______
- Comandos que ejecuté y su resultado real: ______
- Dificultades y cómo las resolví: ______
- Enlace al Pull Request: ______
