export type Item = { id: number; nombre: string; activo: boolean };
export type Client = Item & { telefono: string };
export type Service = Item & {
  descripcion: string;
  precio: number;
  minutos: number;
};
export type Booking = {
  id: number;
  cliente: number;
  servicio: number;
  inicio: string;
  fin: string;
  precio: number;
  estado: string;
};
export type Store = {
  ahora: string;
  clientes: Client[];
  servicios: Service[];
  citas: Booking[];
  pagos: {
    id: number;
    cita: number;
    fecha: string;
    metodo: string;
    valor: number;
  }[];
};
const host = import.meta.env?.PROD
  ? (import.meta.env.VITE_API_URL || "").trim().replace(/\/$/, "")
  : "";
export const endpoint = host + "/api";
export const remote = Boolean(host);
let editKey = "";
export function forgetKey() {
  editKey = "";
}
export function needsKey() {
  return remote && !editKey;
}
export async function request(
  path = "resumen",
  body?: object,
  id?: number,
  secret = "",
) {
  const token = secret || editKey;
  const r = await fetch(
    endpoint + "/" + path + (id ? "/" + id : ""),
    body
      ? {
          method: id ? "PUT" : "POST",
          headers: {
            "Content-Type": "application/json",
            ...(remote && token ? { Authorization: "Bearer " + token } : {}),
          },
          redirect: "error",
          body: JSON.stringify(body),
        }
      : {},
  );
  if (r.status === 403) forgetKey();
  if (body && remote && r.ok) editKey = token;
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => ({}))).detail ||
        "No se pudo consultar el servidor.",
    );
  return r.json();
}
export const money = (v: number) => "$ " + v.toLocaleString("es-CO");
export const stamp = (s: string) =>
  new Date(s).toLocaleString("es-CO", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
export const states = ["pendiente", "confirmada", "completada", "cancelada"];
export function metrics(d: Store) {
  const today = d.ahora.slice(0, 10),
    live = d.citas.filter((b) => b.estado != "cancelada");
  const sum = (prefix: string) =>
    d.pagos.reduce((a, p) => a + (p.fecha.startsWith(prefix) ? p.valor : 0), 0);
  const week = Array.from({ length: 7 }, (_, i) => {
    const date = new Date(Date.parse(today) + (i - 6) * 86400000);
    return {
      dia: date.toLocaleDateString("es-CO", {
        weekday: "short",
        timeZone: "UTC",
      }),
      total: sum(date.toISOString().slice(0, 10)),
    };
  });
  return {
    today,
    week,
    day: sum(today),
    month: sum(today.slice(0, 7)),
    count: live.filter((b) => b.inicio.startsWith(today)).length,
    pending: live.filter((b) => b.estado === "pendiente").length,
    next: live
      .filter((b) => b.inicio >= d.ahora && b.estado != "completada")
      .slice(0, 5),
    top: d.servicios
      .map((s) => ({ ...s, n: live.filter((b) => b.servicio === s.id).length }))
      .filter((s) => s.n)
      .sort((a, b) => b.n - a.n)
      .slice(0, 5),
  };
}
