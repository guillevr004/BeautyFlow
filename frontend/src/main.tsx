import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  CalendarDays,
  Users,
  Scissors,
  Wallet,
  LogOut,
  ArrowRight,
  Plus,
  Clock3,
  Download,
  Flower2,
  CalendarCheck,
  PenLine,
  History,
  Sparkles,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import {
  metrics,
  endpoint,
  forgetKey,
  remote,
  request,
  money,
  stamp,
  states,
  type Store,
  type Booking,
  type Client,
} from "./api";
import { Editor, type Edit } from "./Editor";
import "./style.css";
const nav = ["Resumen", "Agenda", "Clientes", "Servicios", "Ingresos"];
const icons = [LayoutDashboard, CalendarDays, Users, Scissors, Wallet];
const actions = [
  "Nueva cita",
  "Nueva cita",
  "Nuevo cliente",
  "Nuevo servicio",
  "Registrar pago",
];
const kinds = ["citas", "citas", "clientes", "servicios", "pagos"] as const;
const brand = (
  <div className="brand">
    <Flower2 />
    Beauty<span>Flow</span>
  </div>
);
function App() {
  const [page, go] = useState(-1),
    [data, set] = useState<Store>(),
    [loading, load] = useState(false),
    [error, warn] = useState(""),
    [success, notify] = useState(false);
  async function refresh() {
    load(true);
    warn("");
    try {
      set(await request());
    } catch {
      warn("No se pudo cargar la información. Comprueba la API y MySQL.");
    } finally {
      load(false);
    }
  }
  useEffect(() => {
    if (page < 0) return;
    refresh();
    const id = setInterval(refresh, 60000);
    return () => clearInterval(id);
  }, [page]);
  if (page < 0)
    return (
      <div className="welcome">
        <div>
          {brand}
          <h1>
            Digitaliza tu negocio,
            <br />
            <em>potencia tu belleza.</em>
          </h1>
          <p>
            Tu agenda, tus clientes y los ingresos de tu salón en un solo lugar.
          </p>
          <button className="primary" onClick={() => go(0)}>
            Entrar al modo demostración <ArrowRight />
          </button>
        </div>
        <div className="art">
          <Scissors />
          <Sparkles />
        </div>
      </div>
    );
  return (
    <>
      <aside>
        {brand}
        <nav>
          {nav.map((n, i) => {
            const Icon = icons[i];
            return (
              <button
                key={n}
                className={i === page ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon />
                {n}
              </button>
            );
          })}
        </nav>
        <button
          onClick={() => {
            forgetKey();
            go(-1);
            set(undefined);
          }}
        >
          <LogOut />
          Salir
        </button>
      </aside>
      <main>
        <header className="line">
          <span>
            Salón de belleza <b> / </b> {nav[page]}
          </span>
          <span className="flex items-center gap-3">
            <i />
            {remote
              ? "Demo pública · Solo datos ficticios"
              : "Modo demostración"}
          </span>
        </header>
        {error && (
          <p role="alert">
            {error} <button onClick={refresh}>Reintentar</button>
          </p>
        )}
        {loading && !data && <p>Cargando información…</p>}
        {success && <div role="status">Cambios guardados</div>}
        {data && (
          <Page
            key={page}
            d={data}
            page={page}
            go={go}
            saved={() => {
              refresh();
              notify(true);
              setTimeout(() => notify(false), 2600);
            }}
          />
        )}
      </main>
    </>
  );
}
function Page({
  d,
  page,
  go,
  saved,
}: {
  d: Store;
  page: number;
  go: (i: number) => void;
  saved: () => void;
}) {
  const m = metrics(d);
  const [edit, open] = useState<Edit>(),
    [date, day] = useState(""),
    [state, status] = useState(""),
    [q, search] = useState(""),
    [history, show] = useState<Client>();
  const name = (id: number) => d.clientes.find((c) => c.id === id)?.nombre;
  const service = (id: number) => d.servicios.find((c) => c.id === id)?.nombre;
  const list = d.citas.filter(
    (x) => x.inicio.startsWith(date) && (!state || x.estado === state),
  );
  const clients = d.clientes.filter((x) =>
    (x.nombre + " " + x.telefono).toLowerCase().includes(q.toLowerCase()),
  );
  function agenda(rows: Booking[], compact = false) {
    return rows.length ? (
      rows.map((x) => {
        const paid = d.pagos.some((p) => p.cita === x.id);
        return (
          <div className="row" key={x.id}>
            <strong>
              {stamp(x.inicio)}
              <small>Hasta las {x.fin.slice(11, 16)}</small>
            </strong>
            <div className="grow">
              <strong>{name(x.cliente)}</strong>
              <small>
                {service(x.servicio)} · {money(x.precio)}
              </small>
            </div>
            <span className={"badge " + x.estado}>{x.estado}</span>
            {!compact &&
              (paid ? (
                <small>Pagada</small>
              ) : (
                <>
                  {x.estado === "completada" && (
                    <button onClick={() => open({ kind: "pagos", row: x })}>
                      Cobrar
                    </button>
                  )}
                  <button
                    aria-label="Editar cita"
                    onClick={() => open({ kind: "citas", row: x })}
                  >
                    <PenLine />
                  </button>
                </>
              ))}
          </div>
        );
      })
    ) : (
      <p>No hay citas para mostrar.</p>
    );
  }
  const stats = [
    ["Citas de hoy", m.count],
    ["Citas pendientes", m.pending],
    ["Clientes registrados", d.clientes.length],
    ["Ingresos del mes", money(m.month)],
  ];
  return (
    <article>
      <div className="line mb-7">
        <div>
          <h1>{page ? nav[page] : "Resumen general"}</h1>
          <p className="first-letter:uppercase">
            {new Date(d.ahora).toLocaleDateString("es-CO", {
              dateStyle: "full",
            })}
          </p>
        </div>
        <button className="primary" onClick={() => open({ kind: kinds[page] })}>
          <Plus />
          {actions[page]}
        </button>
      </div>
      {page === 0 && (
        <>
          <div className="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
            {stats.map(([label, value], i) => {
              const Icon = [CalendarCheck, Clock3, Users, Wallet][i];
              return (
                <section key={i} className="stat">
                  <div className="flex items-center gap-2">
                    <Icon />
                    {label}
                  </div>
                  <h1>{value}</h1>
                </section>
              );
            })}
          </div>
          <div className="grid lg:grid-cols-[1.55fr_1fr] gap-5 mb-5">
            <section className="min-w-0">
              <div className="line mb-6">
                <h2>Ingresos</h2>
                <small>Últimos 7 días · COP</small>
              </div>
              <ResponsiveContainer width="100%" height={208}>
                <AreaChart data={m.week} margin={{ right: 14, top: 10 }}>
                  <defs>
                    <linearGradient id="blue" x2="0" y2="1">
                      <stop stopColor="#3B82F6" stopOpacity=".32" />
                      <stop
                        offset="100%"
                        stopColor="#3B82F6"
                        stopOpacity=".02"
                      />
                    </linearGradient>
                  </defs>
                  <CartesianGrid vertical={false} strokeDasharray="4 5" />
                  <XAxis dataKey="dia" axisLine={false} tickLine={false} />
                  <YAxis
                    width={55}
                    tickFormatter={(v) => v / 1000 + " mil"}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip formatter={(v) => [money(Number(v)), "Ingresos"]} />
                  <Area
                    type="monotone"
                    dataKey="total"
                    stroke="#3B82F6"
                    fill="url(#blue)"
                    strokeWidth={3}
                    dot={{ r: 4, fill: "white" }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </section>
            <section>
              <h2>Servicios más solicitados</h2>
              {!m.top.length && <p>Sin reservas.</p>}
              {m.top.map((x) => (
                <div className="mt-4" key={x.id}>
                  <div className="line text-sm">
                    {x.nombre}
                    <strong>{x.n}</strong>
                  </div>
                  <div className="bar">
                    <div style={{ width: (100 * x.n) / m.top[0].n + "%" }} />
                  </div>
                </div>
              ))}
            </section>
          </div>
          <section>
            <div className="line">
              <h2>Próximas citas</h2>
              <button onClick={() => go(1)}>
                Ver agenda <ArrowRight />
              </button>
            </div>
            {agenda(m.next, true)}
          </section>
        </>
      )}
      {page === 1 && (
        <section>
          <div className="filters">
            <input
              aria-label="Fecha"
              type="date"
              value={date}
              onChange={(e) => day(e.target.value)}
            />
            <button onClick={() => day(m.today)}>Hoy</button>
            <select
              aria-label="Estado"
              value={state}
              onChange={(e) => status(e.target.value)}
            >
              <option value="">Todos los estados</option>
              {states.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <button
              onClick={() => {
                day("");
                status("");
              }}
            >
              Limpiar
            </button>
          </div>
          {agenda(
            date
              ? list
              : [
                  ...list.filter((x) => x.inicio >= m.today),
                  ...list.filter((x) => x.inicio < m.today).reverse(),
                ],
          )}
        </section>
      )}
      {page === 2 && (
        <section>
          <input
            placeholder="Buscar por nombre o teléfono"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
          {!clients.length && <p>Sin resultados.</p>}
          {clients.map((x) => (
            <div className="row" key={x.id}>
              <div className="grow">
                <strong>{x.nombre}</strong>
                <small>
                  {x.telefono} {!x.activo && "· Inactivo"}
                </small>
              </div>
              <button onClick={() => show(x)}>
                <History />
                Historial
              </button>
              <button onClick={() => open({ kind: "clientes", row: x })}>
                <PenLine />
                Editar
              </button>
            </div>
          ))}
        </section>
      )}
      {history && (
        <div className="shade">
          <section>
            <div className="line">
              <h2>{history.nombre}</h2>
              <button onClick={() => show(undefined)}>Cerrar</button>
            </div>
            {agenda(
              d.citas.filter((x) => x.cliente === history.id).reverse(),
              true,
            )}
          </section>
        </div>
      )}
      {page === 3 && (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {d.servicios.map((s) => (
            <section key={s.id}>
              <div className="line">
                <Scissors color="#3B82F6" />
                <button onClick={() => open({ kind: "servicios", row: s })}>
                  Editar <PenLine />
                </button>
              </div>
              <h2 className="mt-4">
                {s.nombre} {!s.activo && "· Inactivo"}
              </h2>
              <p className="my-3">{s.descripcion}</p>
              <strong>
                {money(s.precio)} · {s.minutos} min
              </strong>
            </section>
          ))}
          {!d.servicios.length && <p>Agrega tu primer servicio.</p>}
        </div>
      )}
      {page === 4 && (
        <>
          <div className="grid sm:grid-cols-2 gap-4 mb-5">
            <section>
              Ingresos de hoy<h1>{money(m.day)}</h1>
            </section>
            <section>
              Ingresos del mes<h1>{money(m.month)}</h1>
            </section>
          </div>
          <section>
            <div className="line">
              <h2>Historial de pagos</h2>
              <a href={endpoint + "/pagos.csv"} download>
                <Download />
                Exportar CSV
              </a>
            </div>
            {!d.pagos.length && <p>Sin pagos registrados.</p>}
            {d.pagos.map((p) => {
              const b = d.citas.find((x) => x.id === p.cita)!;
              return (
                <div key={p.id} className="row">
                  <div className="grow">
                    <strong>{name(b.cliente)}</strong>
                    <small>
                      {service(b.servicio)} · Cita #{b.id}
                    </small>
                  </div>
                  <div>
                    {stamp(p.fecha)}
                    <small>{p.metodo}</small>
                  </div>
                  <strong>{money(p.valor)}</strong>
                </div>
              );
            })}
          </section>
        </>
      )}
      {edit && (
        <Editor
          d={d}
          edit={edit}
          date={date}
          close={() => open(undefined)}
          done={() => {
            open(undefined);
            day("");
            status("");
            search("");
            saved();
          }}
        />
      )}
    </article>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
