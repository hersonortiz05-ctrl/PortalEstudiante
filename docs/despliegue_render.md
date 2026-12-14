# Despliegue en Render

Guía para publicar el Portal de Estudiantes en Render con la base de datos en Supabase. Complementa la sección «Despliegue en Render» del `README.md`.

> Los nombres exactos de los menús de Render pueden cambiar con el tiempo. Si algo no coincide con esta guía, seguir la documentación oficial de Render; los comandos y las variables sí son los del proyecto.

## 1. Requisitos previos

- El código que se va a publicar está integrado en la rama que usará Render (normalmente `main`) y `python manage.py check` no muestra errores.
- `requirements.txt` incluye, como mínimo: Django, `gunicorn`, `whitenoise`, `dj-database-url`, `python-dotenv` y un controlador de PostgreSQL (`psycopg[binary]`). Se verifica con `type requirements.txt`.
- La cadena de conexión de Supabase del tipo *Session pooler*. **No se escribe en ningún archivo del repositorio.**
- `.env` fuera de Git.

## 2. Archivos del repositorio que usa Render

| Archivo | Función |
|---|---|
| `build.sh` | Instala dependencias, recoge los estáticos, aplica migraciones y crea los grupos. Opcionalmente crea la cuenta de administración y carga los datos de demostración. |
| `render.yaml` | Blueprint opcional: servicio web, comandos y variables sin secretos. |
| `config/settings.py` | Lee todo de variables de entorno, activa la seguridad de producción y agrega el host de Render automáticamente. |

## 3. Configuración del servicio

### Opción A: manual, desde el panel

1. Crear un **Web Service** y conectar el repositorio de GitHub.
2. **Branch:** `main`. **Runtime:** Python.
3. **Build Command:** `bash build.sh`
4. **Start Command:** `gunicorn config.wsgi:application`
5. **Health Check Path:** `/salud/` (ver la nota de la sección 8 si falla).
6. Cargar las variables de entorno de la sección 4.
7. Crear el servicio y esperar a que termine la construcción.

### Opción B: Blueprint

Con `render.yaml` en la raíz, crear un **Blueprint** apuntando al repositorio. Render pedirá los valores marcados como secretos (`SECRET_KEY`, `DATABASE_URL`, `ADMIN_USERNAME` y `ADMIN_PASSWORD`). El archivo usa el plan gratuito; revisar el plan antes de confirmar.

## 4. Variables de entorno

| Variable | Valor | Obligatoria |
|---|---|---|
| `SECRET_KEY` | Clave aleatoria de **50 o más caracteres** (secreta). Generar con `python -c "import secrets; print(secrets.token_urlsafe(50))"`. No usar la clave que genera Render: es más corta. | Sí |
| `DEBUG` | `False` | Sí |
| `DATABASE_URL` | Cadena del *Session pooler* de Supabase (`postgresql://...`, secreta) | Sí |
| `DATABASE_SSL_REQUIRE` | `True` | Sí |
| `ADMIN_USERNAME` | Usuario de la cuenta de administración inicial | Recomendada |
| `ADMIN_PASSWORD` | Contraseña de esa cuenta (secreta; debe cumplir las reglas de contraseña de Django) | Si hay `ADMIN_USERNAME` |
| `ADMIN_EMAIL` | Correo de la cuenta de administración | No |
| `CARGAR_DATOS_DEMO` | `True` para cargar los datos de demostración al desplegar | No |
| `DEMO_PASSWORD` | Contraseña de las cuentas de demostración | Si `CARGAR_DATOS_DEMO=True` |
| `ALLOWED_HOSTS` | Dominios propios, separados por comas | No |
| `CSRF_TRUSTED_ORIGINS` | Orígenes `https://...` de dominios propios | No |
| `SECURE_HSTS_SECONDS` | Segundos de HSTS; `3600` por defecto | No |
| `LOG_LEVEL` | `INFO` por defecto | No |
| `PYTHON_VERSION` | Solo si Render usa una versión incompatible con Django 6.1 (el proyecto usa Python 3.13) | No |

`RENDER_EXTERNAL_HOSTNAME` la define Render por su cuenta; `settings.py` la agrega a los hosts y orígenes permitidos.

## 5. Qué hace `build.sh`

En orden, deteniéndose ante el primer error:

1. `pip install -r requirements.txt`
2. `python manage.py collectstatic --no-input`
3. `python manage.py migrate --no-input`
4. `python manage.py crear_grupos`
5. Solo si existe `ADMIN_USERNAME`: `python manage.py crear_administrador`
6. Solo si `CARGAR_DATOS_DEMO=True`: `python manage.py cargar_datos_demo`

## 6. Cuentas iniciales

- **Administración real:** con `ADMIN_USERNAME` y `ADMIN_PASSWORD`, `crear_administrador` crea la cuenta con el rol Administrador. Es idempotente y **nunca modifica una cuenta existente**, por lo que después del primer despliegue se puede eliminar `ADMIN_PASSWORD` del panel.
- **Demostración:** con `CARGAR_DATOS_DEMO=True` y `DEMO_PASSWORD` se crean `demo.admin`, `demo.ana`, `demo.luis` y `demo.sofia` con datos ficticios. Los avisos vigentes de la demostración vencen a los 30 días. Usar estas cuentas solo para demostrar, con una contraseña que no se use en ningún otro sitio.

## 7. Comprobar el despliegue

1. Abrir `https://<servicio>.onrender.com/salud/`: debe mostrar `{"estado": "ok"}`.
2. Abrir `/login/` y comprobar que la página tiene estilos.
3. Iniciar sesión como administrador y como estudiante, y revisar que cada uno ve su menú.
4. Como estudiante, abrir `/gestion/cursos/`: debe responder 403 con la página de acceso denegado.
5. Crear un dato ficticio (por ejemplo, un curso), **reiniciar el servicio desde Render** y comprobar que el dato sigue ahí (los datos viven en Supabase, no en el servidor).
6. Guardar capturas sin mostrar variables ni contraseñas (códigos `E-REN-01` a `E-REN-03` del libro de evidencias).

### Probar antes de pasar a `main`

Para probar `develop` sin tocar `main`, cambiar temporalmente el **Branch** del servicio a `develop`, desplegar y verificar con la lista anterior. Después, volver a `main`.

## 8. Problemas frecuentes

| Síntoma | Causa probable | Qué revisar |
|---|---|---|
| El build falla en `pip install` | Dependencia faltante o versión de Python | `requirements.txt` y `PYTHON_VERSION` |
| `ImproperlyConfigured: Configurá SECRET_KEY...` | La variable falta o está vacía | `SECRET_KEY` en el panel |
| `ImproperlyConfigured: Configurá DATABASE_URL...` | Falta la variable o no empieza con `postgresql://` | `DATABASE_URL` en el panel |
| Error de conexión a la base | Cadena, contraseña o SSL incorrectos | `DATABASE_URL` y `DATABASE_SSL_REQUIRE=True`; usar el *Session pooler* |
| El build falla en `crear_administrador` | Hay `ADMIN_USERNAME` pero falta `ADMIN_PASSWORD`, la contraseña es débil o el usuario ya existe sin rol de Administrador | Leer el mensaje del registro de construcción y corregir la variable |
| `cargar_datos_demo` falla | Falta `DEMO_PASSWORD` o no cumple las reglas de contraseña | `DEMO_PASSWORD` |
| `DisallowedHost` | El host no está permitido | `ALLOWED_HOSTS`; comprobar que Render define `RENDER_EXTERNAL_HOSTNAME` |
| Error 403 al enviar formularios | Origen no confiable | `CSRF_TRUSTED_ORIGINS` y acceso siempre por HTTPS |
| Página sin estilos | `collectstatic` no corrió o falló | Registro de construcción y `build.sh` |
| Bucle de redirecciones | Cabecera HTTPS no reconocida | Configuración de proxy en `settings.py` |
| La comprobación de salud falla pero la aplicación abre | Render no logra consultar `/salud/` | Dejar vacío **Health Check Path** y verificar `/salud/` a mano; comprobar que la base responde |
| La primera respuesta es lenta | Servicio inactivo, según el plan de Render | Esperar y repetir |
| Faltan avisos en la demostración | Pasaron más de 30 días desde la carga | Crear avisos nuevos desde la gestión de avisos |

## 9. Actualizar el despliegue

Cada vez que se integra algo en la rama configurada, Render vuelve a construir y a desplegar si el despliegue automático está activo. Si no lo está, usar **Manual Deploy** en el panel. Cambiar una variable de entorno también provoca un nuevo despliegue.

## 10. Seguridad

- No pegar la cadena de conexión ni `SECRET_KEY` en chats, capturas ni repositorios.
- Si un secreto se expone, cambiarlo de inmediato en Supabase o en Render.
- Probar siempre con datos ficticios.

## 11. Registro del despliegue (completar con datos reales)

| Campo | Valor |
|---|---|
| Fecha y hora | |
| Responsable | |
| URL pública | |
| Commit desplegado | |
| Resultado de la verificación (sección 7) | |
| Capturas (códigos E-REN-xx) | |
| Incidencias | |
