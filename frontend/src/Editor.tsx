import { useState } from "react";
import { X } from "lucide-react";
import {
  type Store,
  type Client,
  type Service,
  type Booking,
  states,
  stamp,
  money,
  request,
  needsKey,
  remote,
} from "./api";
export type Edit = {
  kind: "clientes" | "servicios" | "citas" | "pagos";
  row?: Client | Service | Booking;
};
export function Editor({
  d,
  edit,
  close,
  done,
  date,
}: {
  d: Store;
  edit: Edit;
  close: () => void;
  done: () => void;
  date: string;
}) {
  const { kind, row } = edit;
  const b = row as Booking | undefined,
    s = row as Service | undefined,
    c = row as Client | undefined;
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const payable = d.citas.filter(
    (x) => x.estado === "completada" && !d.pagos.some((p) => p.cita === x.id),
  );
  const label = {
    clientes: "cliente",
    servicios: "servicio",
    citas: "cita",
    pagos: "pago",
  }[kind];
  return (
    <div className="shade">
      <form
        role="dialog"
        onSubmit={async (e) => {
          e.preventDefault();
          const fields = new FormData(e.currentTarget);
          const secret = String(fields.get("clave") || "").trim();
          fields.delete("clave");
          const data: Record<string, unknown> = Object.fromEntries(fields);
          if (kind === "clientes" || kind === "servicios")
            data.activo = fields.has("activo");
          setBusy(true);
          try {
            await request(
              kind,
              data,
              kind === "pagos" ? undefined : row?.id,
              secret,
            );
            done();
          } catch (e) {
            setBusy(false);
            setError(
              e instanceof TypeError
                ? "No hay conexión con la API."
                : (e as Error).message,
            );
          }
        }}
      >
        <div className="line">
          <h2>
            {kind === "pagos"
              ? "Registrar"
              : row
                ? "Editar"
                : kind === "citas"
                  ? "Nueva"
                  : "Nuevo"}{" "}
            {label}
          </h2>
          <button
            disabled={busy}
            type="button"
            aria-label="Cerrar"
            onClick={close}
          >
            <X />
          </button>
        </div>
        {(kind === "clientes" || kind === "servicios") && (
          <>
            <label>
              Nombre
              <input
                name="nombre"
                required
                minLength={2}
                maxLength={100}
                defaultValue={c?.nombre}
              />
            </label>
            {kind === "clientes" ? (
              <label>
                Teléfono
                <input
                  name="telefono"
                  required
                  inputMode="numeric"
                  pattern="[0-9]{7,15}"
                  placeholder="Entre 7 y 15 dígitos"
                  defaultValue={c?.telefono}
                />
              </label>
            ) : (
              <>
                <label>
                  Descripción
                  <textarea
                    name="descripcion"
                    maxLength={400}
                    defaultValue={s?.descripcion}
                  />
                </label>
                <label>
                  Precio (COP)
                  <input
                    type="number"
                    name="precio"
                    required
                    min="1"
                    max="999999999"
                    defaultValue={s?.precio}
                  />
                </label>
                <label>
                  Duración en minutos
                  <input
                    type="number"
                    name="minutos"
                    required
                    min="1"
                    max="720"
                    defaultValue={s?.minutos}
                  />
                </label>
              </>
            )}
            <label>
              <input
                name="activo"
                type="checkbox"
                defaultChecked={c?.activo ?? true}
              />{" "}
              Activo para nuevas citas
            </label>
          </>
        )}
        {kind === "citas" && (
          <>
            <label>
              Cliente
              <select name="cliente" defaultValue={b?.cliente ?? ""} required>
                <option value="">Selecciona un cliente</option>
                {d.clientes
                  .filter((x) => x.activo || x.id === b?.cliente)
                  .map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.nombre} · {x.telefono}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Servicio
              <select name="servicio" defaultValue={b?.servicio ?? ""} required>
                <option value="">Selecciona un servicio</option>
                {d.servicios
                  .filter((x) => x.activo || x.id === b?.servicio)
                  .map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.nombre} ·{" "}
                      {money(x.id === b?.servicio ? b.precio : x.precio)}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Fecha y hora de Bogotá
              <input
                type="datetime-local"
                name="inicio"
                required
                defaultValue={
                  b?.inicio.slice(0, 16) ||
                  (date || d.ahora.slice(0, 10)) + "T09:00"
                }
              />
            </label>
            <label>
              Estado
              <select name="estado" defaultValue={b?.estado}>
                {states.map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
          </>
        )}
        {kind === "pagos" && (
          <>
            {!payable.length && <p>No hay citas completadas por cobrar.</p>}
            <label>
              Cita completada
              <select name="cita" required defaultValue={b?.id ?? ""}>
                <option value="">Selecciona una cita</option>
                {payable.map((x) => (
                  <option key={x.id} value={x.id}>
                    {stamp(x.inicio)} ·{" "}
                    {d.clientes.find((y) => y.id === x.cliente)?.nombre} ·{" "}
                    {money(x.precio)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Método de pago
              <select name="metodo">
                {["efectivo", "transferencia", "tarjeta"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
          </>
        )}
        {remote && (
          <small>
            Todos los registros son públicos. Usa nombres ficticios y teléfonos
            que empiecen por 000.
          </small>
        )}
        {needsKey() && (
          <label>
            Clave de edición para evaluadores
            <input
              type="password"
              autoComplete="off"
              name="clave"
              required
              maxLength={128}
            />
          </label>
        )}
        {error && <p role="alert">{error}</p>}
        <button
          disabled={busy || (kind === "pagos" && !payable.length)}
          className="primary"
        >
          {busy
            ? "Guardando…"
            : kind === "pagos"
              ? "Registrar pago"
              : "Guardar"}
        </button>
      </form>
    </div>
  );
}
