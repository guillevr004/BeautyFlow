# Arquitectura y reglas

## Interfaz

React y TypeScript en frontend/src. main.tsx contiene la navegación, el resumen y las listas. Editor.tsx gestiona altas, edición y pagos. api.ts centraliza las peticiones y los cálculos. Tailwind CSS y style.css definen la presentación. En desarrollo Vite dirige /api al puerto 8001. En producción VITE_API_URL determina el origen de FastAPI, incluido el CSV. Consulta [despliegue](despliegue.md) para los límites y permisos.

GET /api/resumen devuelve la hora de Bogotá y las cuatro colecciones. La interfaz actualiza los datos al navegar, al guardar y cada minuto. Los ingresos se suman por fecha de pago, en COP enteros. El gráfico incluye hoy y los seis días anteriores. El ranking histórico y las citas del día excluyen cancelaciones. Pendientes incluye todas las fechas. Clientes incluye inactivos.

## API y persistencia

En backend, main.py define las rutas FastAPI, schemas.py valida con Pydantic y models.py configura SQLAlchemy con MySQL local o TiDB Cloud Starter en producción. Las fechas se almacenan en hora local de Bogotá.

| Recurso | Operaciones |
| --- | --- |
| /api/clientes y /api/servicios | GET y POST en la colección, PUT por identificador |
| /api/citas | GET y POST en la colección, PUT por identificador |
| /api/pagos | GET y POST |
| /api/pagos.csv | GET del historial completo en UTF-8 con separador de punto y coma |

Un cliente y un servicio pueden tener muchas citas. Desactivarlos impide nuevas asignaciones y preserva el historial. Una cita conserva precio y duración hasta que se le asigne otro servicio. Los nombres se consultan desde el catálogo actual.

La tabla agenda mantiene una fila de coordinación. Las reservas y los pagos la bloquean dentro de la transacción. Dos citas no canceladas pueden ser consecutivas, pero no ocupar el mismo intervalo. El modelo representa una única agenda. El estado se selecciona manualmente, sin comprobar si el servicio ya ocurrió.

Cada cita completada admite un pago por su importe total. La clave única pagos.cita evita duplicados. El pago bloquea cambios posteriores sobre la cita. El campo agenda.demo controla la carga opcional de seed.py.

