# Despliegue en Render

Guía para publicar el Portal de Estudiantes. El primer despliegue está planificado para el **1 de diciembre de 2026** y debe verificarse antes de la Entrega 1.

> Este procedimiento está redactado a partir de la configuración del proyecto y de la documentación general de Render. Los nombres exactos de los menús pueden variar; si algo no coincide, seguir la documentación oficial de Render.

## 1. Requisitos previos

- `develop` integrado en `main` y sin errores en `python manage.py check`.
- `requirements.txt` con, como mínimo: Django, `gunicorn`, `whitenoise`, `dj-database-url`, `python-dotenv` y un controlador PostgreSQL (`psycopg[binary]`). Verificar con `type requirements.txt` en CMD.
- Cadena de conexión de Supabase (*Session pooler*). **No se escribe en ningún archivo del repositorio.**
- `.env` fuera de Git.

## 2. Archivos del repositorio que usa Render

| Archivo | Función |
|---|---|
| `build.sh` | Instala dependencias, recoge estáticos, aplica migraciones y crea los grupos |
| `render.yaml` | Blueprint opcional (servicio web de plan gratuito y variables sin secretos) |
| `config/settings.py` | Lee todo del entorno y agrega el host de Render automáticamente |

## 3. Opción A: configuración manual en el panel

1. En Render, crear un **Web Service** y conectar el repositorio de GitHub.
2. Rama: `main`. Runtime: **Python**.
3. **Build Command:** `bash build.sh`
4. **Start Command:** `gunicorn config.wsgi:application`
5. Cargar las variables de entorno de la sección 5.
6. Crear el servicio y esperar a que termine la construcción.

## 4. Opción B: Blueprint

Con `render.yaml` en la raíz, crear un **Blueprint** en Render apuntando al repositorio. Render pedirá el valor de `DATABASE_URL`. `SECRET_KEY` se genera automáticamente. Revisar el plan antes de confirmar.

## 5. Variables de entorno

| Variable | Valor |
|---|---|
| `SECRET_KEY` | Clave larga y aleatoria (Render puede generarla) |
| `DEBUG` | `False` |
| `DATABASE_URL` | Cadena del *Session pooler* de Supabase (secreta) |
| `DATABASE_SSL_REQUIRE` | `True` |
| `ALLOWED_HOSTS` | Opcional: dominios propios, separados por comas |
| `CSRF_TRUSTED_ORIGINS` | Opcional: `https://...` de dominios propios |
| `DEMO_PASSWORD` | Solo si se cargarán datos demo (ver sección 7) |
| `PYTHON_VERSION` | Solo si Render usa una versión incompatible con Django 6.1 |

`RENDER_EXTERNAL_HOSTNAME` la define Render sola; `settings.py` la añade a los hosts y orígenes permitidos.

## 6. Comprobar el despliegue

1. Abrir la URL pública `https://<nombre>.onrender.com/login/`.
2. Verificar que la hoja de estilos cargó (la página no se ve sin formato).
3. Iniciar sesión con una cuenta ficticia.
4. Navegar al panel y a una lista de gestión.
5. Crear un dato ficticio, reiniciar el servicio desde Render y comprobar que persiste (caso P12).
6. Capturar la URL y el resultado, sin mostrar variables ni secretos.

## 7. Cuentas iniciales

`build.sh` ejecuta `crear_grupos`, pero no crea usuarios. Para tener cuentas hay dos caminos:

- **Datos demo:** definir `DEMO_PASSWORD` y ejecutar `python manage.py cargar_datos_demo`. Requiere un shell sobre el servicio, que depende del plan de Render.
- **Desde la computadora local:** con un `.env` privado que apunte a la base de Supabase, ejecutar `python manage.py cargar_datos_demo`. Hacerlo con cuidado: escribe en la base real.

Las cuentas demo son ficticias; no se reutilizan contraseñas personales.

## 8. Problemas frecuentes

| Síntoma | Causa probable | Qué revisar |
|---|---|---|
| `DisallowedHost` | El host no está permitido | `ALLOWED_HOSTS` y que Render defina `RENDER_EXTERNAL_HOSTNAME` |
| Error 403 al enviar formularios | Origen no confiable | `CSRF_TRUSTED_ORIGINS` y acceso por HTTPS |
| Página sin estilos | `collectstatic` no corrió o falló | Registro de construcción de Render y `build.sh` |
| `ImproperlyConfigured: Configurá DATABASE_URL` | Variable ausente o sin esquema `postgresql://` | Variable `DATABASE_URL` en Render |
| Error de conexión a la base | Cadena, contraseña o SSL incorrectos | `DATABASE_URL` y `DATABASE_SSL_REQUIRE` |
| Construcción falla en `pip install` | Dependencia faltante o versión de Python | `requirements.txt` y `PYTHON_VERSION` |
| Bucle de redirecciones | Cabecera HTTPS no reconocida | Configuración de proxy en `settings.py` |
| Primera respuesta lenta | Servicio inactivo según el plan | Esperar y repetir |

## 9. Seguridad

- No pegar la cadena de conexión ni `SECRET_KEY` en chats, capturas o repositorios.
- Si un secreto se expone, cambiarlo en Supabase o Render de inmediato.
- Probar con datos ficticios únicamente.

## 10. Registro del despliegue (completar con datos reales)

| Campo | Valor |
|---|---|
| Fecha y hora | |
| Responsable | |
| URL pública | |
| Commit desplegado | |
| Resultado de la verificación (sección 6) | |
| Capturas (códigos E-REN-xx) | |
| Incidencias | |
