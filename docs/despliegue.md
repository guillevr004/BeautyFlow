# BeautyFlow | TiDB Cloud Starter, Render y Netlify

La base remota beautyflow ya existe en AWS N. Virginia. Conserva el límite de gasto de 0 USD. Si se agota la cuota, revisa el consumo antes de la presentación y conserva la demo local como respaldo. Nunca subas .env, .mysql, certificados, copias de datos ni secretos. Solo se admiten datos ficticios porque todas las consultas de la demo son públicas.

## 1. TiDB Cloud Starter

1. Selecciona la instancia correcta en TiDB Cloud y abre Connect. Elige Public Endpoint, la base beautyflow y el cliente MySQL. Copia el Host DNS exacto que termina en .tidbcloud.com, sin protocolo, ruta ni puerto. Usa el puerto 4000. El prefijo de usuario es la parte anterior al punto en el usuario que muestra Connect. Respeta mayúsculas y minúsculas. Evita deducir el host por la región.
2. Genera dos valores independientes en una terminal privada ejecutando dos veces `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Guarda uno para DB_PASSWORD y el otro para DEMO_WRITE_KEY en un gestor de contraseñas. No los pongas en Git, Netlify, capturas ni chats.
3. En el editor SQL de la instancia remota, con permisos de gestión de usuarios, revisa primero `SHOW TABLES FROM beautyflow;`. Si hay tablas desconocidas detente y revisa su contenido antes de exponer el servicio. En una base vacía crea el usuario de aplicación. Reemplaza PREFIJO en las tres sentencias y el marcador de contraseña. Si el usuario ya existe, verifica sus permisos antes de continuar. No ejecutes esto en Windows contra MySQL local.

```sql
CREATE USER 'PREFIJO.beautyflow_app'@'%' IDENTIFIED BY 'REEMPLAZAR_CON_SECRETO_UNICO';
GRANT SELECT, INSERT, UPDATE, CREATE, INDEX, REFERENCES ON beautyflow.* TO 'PREFIJO.beautyflow_app'@'%';
SHOW GRANTS FOR 'PREFIJO.beautyflow_app'@'%';
```

4. Restringe el acceso público en las reglas de firewall de TiDB. En Render abre el servicio → Connect → Outbound. Autoriza **todos** los rangos de salida IPv4 que muestre Render para ese servicio. Si TiDB solicita inicio y fin, convierte cada CIDR a su rango con el comando de abajo. No habilites acceso mundial ni a toda AWS. Si el servicio aún no existe, restringe primero a tu IP, crea Render, copia sus rangos y repite el despliegue tras aplicar las reglas. Las IP de Netlify no intervienen en la conexión SQL.

```powershell
python -c "import ipaddress; n=ipaddress.ip_network(input('CIDR de Render > ').strip()); print(n.network_address, n.broadcast_address)"
```

### TLS y compatibilidad

PyMySQL usa TLS 1.2 o posterior, SNI, validación obligatoria de la cadena y del nombre DNS con la colección de raíces públicas de certifi. No se requiere archivo de certificado, clave privada ni variable de CA. Retira la variable heredada DB_SSL_CA_B64 de Render si existe. Si falla TLS revisa el host y el paquete certifi. Nunca desactives la verificación.

SQLAlchemy usa mysql+pymysql y URL.create para manejar contraseñas sin codificarlas manualmente. El arranque crea las tablas ausentes y no recrea las existentes. La primera ejecución debe hacerse con una sola instancia. Las reservas y los pagos bloquean la fila de agenda con SELECT FOR UPDATE en transacciones pesimistas. No se usan bloqueos con nombre, procedimientos ni suposiciones de IDs consecutivos. La columna pagos.cita es única. Se reutilizan conexiones con comprobación previa y reciclado a los 240 segundos. No importes tablas internas de MySQL.

## 2. Reservar los dominios

Elige un nombre disponible para Netlify. Si aún no tienes URL definitiva, usa temporalmente `https://pendiente.invalid` en CORS_ORIGINS. Actualiza esa variable con la URL de producción de Netlify y vuelve a desplegar Render al finalizar. No uses comodines. No es necesario exponer una clave al frontend.

## 3. Render · Web Service

Usa New → Blueprint con render.yaml en la raíz, o configura manualmente un único Web Service de Python con estos valores.

| Ajuste | Valor |
|---|---|
| Repositorio | https://github.com/guillevr004/BeautyFlow |
| Rama | main con los cambios de despliegue |
| Root Directory | backend |
| Tipo | Free, una instancia |
| Build Command | `python -m pip install -r requirements.lock` |
| Start Command | `python -m uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1 --no-proxy-headers --no-access-log` |
| Health Check Path | /health |
| Auto-Deploy | Off |

| Variable | Valor |
|---|---|
| PYTHON_VERSION | 3.12.12 |
| APP_ENV | production |
| DB_HOST | Host de Connect → Public Endpoint |
| DB_PORT | 4000 |
| DB_NAME | beautyflow |
| DB_USER | PREFIJO.beautyflow_app |
| DB_PASSWORD | Contraseña del usuario limitado |
| CORS_ORIGINS | https://TU-SITIO.netlify.app en minúsculas, sin barra final. Separa varios orígenes exactos por coma |
| SEED_DEMO | true inicialmente |
| DEMO_WRITE_KEY | Segundo secreto aleatorio, 32 a 128 caracteres alfanuméricos, guion o guion bajo. Omitirlo deshabilita toda escritura |
| PORT | Automático de Render. No definir manualmente |

El proceso arranca con Uvicorn. No ejecutes iniciar.py ni mysql.ps1 en Render. FastAPI crea las tablas ausentes al arrancar. La carga usa otra transacción, bloquea la fila de agenda, exige tablas vacías en la primera carga y guarda la marca agenda.demo. Los siguientes arranques respetan los datos. Tras verificar la carga pon SEED_DEMO=false y vuelve a desplegar. No existe ruta de inicialización pública. Si el esquema ya contiene registros sin la marca de demo, revisa su procedencia antes de continuar.

## 4. Netlify · Sitio Vite

Importa el repositorio de GitHub con la revisión autorizada. La configuración netlify.toml está en la raíz.

| Ajuste | Valor |
|---|---|
| Production branch | main |
| Base directory | frontend |
| Package directory | Dejar vacío |
| Build command | `pnpm build` |
| Publish directory | dist, relativo a frontend |
| NODE_VERSION | 24 |
| VITE_API_URL | https://TU-API.onrender.com sin /api ni barra final |
| Gestor | pnpm 10.12.4 definido en package.json |
| Arranque | Ninguno, archivos estáticos |

Netlify instala dependencias al compilar. VITE_API_URL es pública y se incorpora en el build. Al cambiarla hay que reconstruir. Nunca añadas DB_PASSWORD, DEMO_WRITE_KEY ni la CA a Netlify. Actualiza CORS_ORIGINS con el dominio exacto obtenido. El servidor Vite de desarrollo ignora VITE_API_URL y conserva su proxy local.

## 5. Prueba de aceptación

Sustituye los dominios por los reales. Desde PowerShell, con las URLs definitivas, comprueba el acceso sin escribir datos.

```powershell
$api = 'https://TU-API.onrender.com'
$web = 'https://TU-SITIO.netlify.app'
Invoke-RestMethod "$api/health"
$r = Invoke-WebRequest "$api/api/resumen" -Headers @{Origin=$web}
$r.Headers['Access-Control-Allow-Origin']
($r.Content | ConvertFrom-Json).clientes.Count
(Invoke-WebRequest "$api/api/pagos.csv").StatusCode
(Invoke-WebRequest $web).StatusCode
```

Espera status ok, el origen exacto, 12 clientes iniciales y dos códigos 200. Comprueba en una ventana privada y en un teléfono con datos móviles que el panel y el CSV funcionan. Guarda una cita ficticia con la clave de evaluador, regístrale un pago y verifica que persista tras recargar. No uses datos reales. Comprueba que la pantalla vuelva a pedir la clave tras salir. La primera consulta puede tardar si el servicio Free estaba inactivo.

## 6. Límites y operación

Las consultas son anónimas. POST y PUT requieren Authorization Bearer. La clave se pide al guardar y permanece en memoria hasta salir o recargar. Compártela solo por un canal privado con el evaluador. Rótala desde Render si se divulga. No hay permisos administrativos ni rutas DELETE, de borrado masivo o de restauración. Las escrituras aceptan hasta 8192 bytes JSON y los teléfonos de la demo empiezan por 000. Los datos editados se comparten entre visitantes.

Los límites por minuto y dirección de conexión son 120 lecturas, 15 escrituras y 120 comprobaciones de salud por separado. Se reinician con el proceso. Al ignorar cabeceras de proxy falsificables, varios visitantes pueden compartir el límite de un nodo de Render. Un 429 indica que hay que esperar un minuto. Esta protección básica no sustituye un cortafuegos ni una autenticación individual.

Para detener las ediciones quita DEMO_WRITE_KEY en Render y reinicia. Si falla la conexión, revisa el DNS, el puerto 4000, los rangos de Render, el prefijo, los permisos y TLS. No redirijas la demo a la base local. Para Windows conserva el .env original y ejecuta `.\.venv\Scripts\python.exe iniciar.py`.

### Referencias oficiales

[Conexión TLS](https://docs.pingcap.com/tidbcloud/secure-connections-to-serverless-clusters/) · [Usuarios de Starter](https://docs.pingcap.com/tidbcloud/select-cluster-tier/) · [Firewall](https://docs.pingcap.com/tidbcloud/configure-serverless-firewall-rules-for-public-endpoints/) · [TiDB y transacciones](https://docs.pingcap.com/tidbcloud/pessimistic-transaction/) · [IP de Render](https://render.com/docs/outbound-ip-addresses) · [Netlify](https://docs.netlify.com/build/configure-builds/file-based-configuration/)
