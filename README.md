# BeautyFlow

**Digitaliza tu negocio, potencia tu belleza.**

MVP académico local para peluquerías, barberías y salones. Permite gestionar una agenda, clientes, servicios e ingresos en pesos colombianos. El acceso de demostración conserva los cambios en MySQL.

## Demo pública

Consulta la [guía de despliegue](docs/despliegue.md) para conectar Netlify, Render y TiDB Cloud Starter. La instalación local y la pública usan bases independientes. Los cambios de la demo pública son visibles para todos.

## Abrir la instalación preparada en Windows

Desde la raíz de BeautyFlow en PowerShell, ejecuta

```powershell
.\.venv\Scripts\python.exe iniciar.py
```

Mantén la terminal abierta y visita [BeautyFlow](http://127.0.0.1:5173). El lanzador usa las dependencias locales, omite los puertos ocupados y comprueba el resumen a través del proxy. Si otro programa ocupa un puerto, comprueba qué servicio está escuchando antes de continuar. Usa Ctrl+C en la terminal de los procesos para detenerlos.

Esta copia tiene MySQL 8 en el puerto 33081, con datos en `.mysql/data` y contraseñas nuevas en `.env`. La variable MYSQL_LOCAL_ADMIN corresponde exclusivamente al administrador de esa instancia. La aplicación solo utiliza DB_USER y DB_PASSWORD. Conserva estos archivos en privado. No copies ni publiques la carpeta de datos.

## Instalación desde las fuentes

Utiliza Python 3.12, Node 24, pnpm 10.12.4 y MySQL 8. Para instalar desde cero en otro equipo, crea una base nueva desde una sesión administradora. Sustituye la contraseña de ejemplo por una propia. Si la base o el usuario ya existen, detente y comprueba a quién pertenecen.

```sql
CREATE DATABASE beautyflow CHARACTER SET utf8mb4;
CREATE USER 'beautyflow'@'localhost' IDENTIFIED BY 'REEMPLAZAR_POR_CLAVE_UNICA';
GRANT SELECT, INSERT, UPDATE, CREATE, REFERENCES, INDEX ON beautyflow.* TO 'beautyflow'@'localhost';
```

En la raíz del proyecto ejecuta

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.lock
if (!(Test-Path .env)) { Copy-Item .env.example .env }
Set-Location frontend
pnpm install --frozen-lockfile
Set-Location ..
```

Configura en `.env` el usuario, la contraseña y el puerto del servidor local. FastAPI crea las tablas al iniciar. Opcionalmente ejecuta `.\.venv\Scripts\python backend/seed.py` con la agenda vacía para crear clientes Demo, servicios, citas y pagos ficticios. Repetirlo conserva los datos. Las fechas se calculan al generar la muestra y no se desplazan después.

## Arranque por separado

En esta instalación puedes levantar la instancia privada con `.\mysql.ps1`. Si utilizas un servidor MySQL propio, inicia ese servidor. En otras dos terminales, desde la raíz, ejecuta respectivamente

```powershell
.\.venv\Scripts\python -m uvicorn main:app --app-dir backend --port 8001
```

```powershell
Set-Location frontend
pnpm dev
```

## Demostración y pruebas

1. Entra al modo demostración. Busca un cliente por nombre o teléfono y consulta su historial.
2. Crea una cita para un horario libre. Intenta reservar el mismo intervalo y comprueba el aviso.
3. En Agenda edita la cita, selecciona completada y pulsa Cobrar.
4. Elige efectivo, transferencia o tarjeta. Verifica el total de hoy y exporta el CSV desde Ingresos.

Para probar sin acceder a MySQL, ejecuta desde la raíz

```powershell
.\.venv\Scripts\python -m pytest backend -q
Set-Location frontend
node --test test.mjs
pnpm check
pnpm build
```

Las pruebas de API se ejecutan en SQLite en memoria. No requieren MySQL y no verifican bloqueos específicos de InnoDB. La prueba de indicadores usa datos controlados en memoria.

## Alcance

Consulta [arquitectura y reglas](docs/arquitectura.md) y la [API interactiva](http://127.0.0.1:8001/docs). Usa exclusivamente datos ficticios. La versión pública permite consultar y exige una clave para guardar. No hay cuentas individuales, empleados, cobros bancarios, devoluciones ni pagos parciales. Se carga el historial completo en memoria para volúmenes pequeños. Un build con VITE_API_URL usa directamente Render. Si se omite esa variable fuera de Netlify, el servidor debe proporcionar el proxy /api.


## Conservación de MySQL y comprobaciones de solo lectura

La raíz de `.mysql` conserva los archivos de la primera inicialización. La instancia activa utiliza `.mysql\data`, según el servidor y los parámetros de inicio de `mysql.ps1` e `iniciar.py`. Conserva ambos conjuntos intactos. Evita iniciar otra instancia sobre la raíz de `.mysql` o mezclar sus archivos con los de `data`.

Desde una conexión al puerto 33081 con beautyflow seleccionada, verifica la ubicación y los conteos sin modificar registros.

```sql
SELECT @@datadir AS directorio, @@port AS puerto, DATABASE() AS base_actual;
SELECT (SELECT COUNT(*) FROM clientes) AS clientes,
       (SELECT COUNT(*) FROM servicios) AS servicios,
       (SELECT COUNT(*) FROM citas) AS citas,
       (SELECT COUNT(*) FROM pagos) AS pagos;
```

Desde la raíz del proyecto, comprueba las exclusiones antes de publicar.

```powershell
git check-ignore -v .mysql/ibdata1 .mysql/data/beautyflow/citas.ibd .env
git ls-files -- .mysql .env
```

El primer comando debe mostrar las reglas de .gitignore y el segundo debe quedar sin resultados. La regla `.mysql/` cubre ambas ubicaciones, incluidos certificados y claves privadas. La plantilla `.env.example` sí se puede versionar. Git no guarda copias de seguridad de los archivos excluidos.

Para comprobar los indicadores sin modificar MySQL, ejecuta `node --test test.mjs` desde frontend. Las pruebas con pytest usan una base temporal en memoria.
