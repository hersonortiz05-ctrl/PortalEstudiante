# Evidencias de Git · Tarea 3.2

Guía para demostrar el trabajo en GitHub. Según el plan del equipo (v2), la Tarea 3.2 (30 de noviembre) pide un repositorio con **al menos 5 commits significativos, una rama de desarrollo y un merge**. Confirmar el enunciado oficial de la tarea: si pide algo más, esta guía se amplía.

## 1. Qué se debe poder demostrar

| Requisito | Cómo se demuestra |
|---|---|
| Repositorio organizado | Captura de la pantalla principal de GitHub (archivos, README y carpetas) |
| Rama de desarrollo | Lista de ramas (`develop` y `dev/<nombre>`) |
| Al menos 5 commits significativos | Historial con mensajes descriptivos y autores distintos |
| Un merge | Un Pull Request integrado o un commit de merge en el historial |
| Trabajo colaborativo | Commits de cada integrante con su propia cuenta |

## 2. Comandos para revisar el historial (CMD)

Ejecutar dentro del clon del repositorio:

```bat
git fetch --all
git branch -a
git log --oneline --graph --all --decorate
git log --format="%h | %an | %ad | %s" --date=short
git log --merges --oneline
git shortlog -sn --all
```

| Comando | Qué muestra |
|---|---|
| `git branch -a` | Ramas locales y remotas |
| `git log --oneline --graph --all --decorate` | Historial en forma de árbol, con ramas y merges |
| `git log --format=... --date=short` | Hash, autor, fecha y mensaje de cada commit |
| `git log --merges --oneline` | Solo los commits de merge |
| `git shortlog -sn --all` | Cantidad de commits por autor |

Si un comando abre un paginador, se sale con la tecla `q`.

## 3. Qué capturar

1. **E-GIT-01:** pantalla principal del repositorio en GitHub.
2. **E-GIT-02:** lista de ramas (`Branches`).
3. **E-GIT-03:** salida de `git log --oneline --graph --all --decorate`.
4. **E-GIT-04:** historial de commits en GitHub con autores visibles.
5. **E-GIT-05:** un Pull Request integrado (conversación y archivos cambiados).
6. **E-GIT-06:** salida de `git shortlog -sn --all`.

Antes de subir cada captura, revisar que **no muestre** contraseñas, tokens, `.env` ni cadenas de conexión. Se registran en `docs/robert/` junto con el resto de evidencias.

## 4. Criterios de un commit significativo

Un commit es significativo cuando representa un cambio completo y comprensible: una función, una corrección, un documento o un conjunto de pruebas.

| Bien | Mal |
|---|---|
| `S1B-H: matrículas y calificaciones con validación de nota` | `cambio` |
| `S1A-A: crud de catálogos con búsqueda y paginación` | `final` |
| `Corrige redirección tras eliminar un curso protegido` | `prueba` |

Reglas: mensaje en presente o forma clara, un tema por commit, hecho con la cuenta de GitHub del autor, sin archivos secretos ni innecesarios (`.env`, `venv/`, `__pycache__/`).

## 5. Registro de la evidencia (completar con datos reales)

| Campo | Valor |
|---|---|
| Fecha y hora de la revisión | |
| Persona que la realizó | |
| Cantidad de commits visibles | |
| Cantidad de autores distintos | |
| Rama de desarrollo | |
| Pull Request integrado (número o enlace) | |
| Capturas (códigos E-GIT-xx) | |
| Observaciones | |

No se completa con valores supuestos: solo con lo que se observó en el repositorio.
