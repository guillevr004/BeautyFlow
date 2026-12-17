from datetime import timedelta
from sqlalchemy.orm import Session
from models import initialize, now, engine, Agenda, Booking, Client, Service, Payment

def seed(db):
    agenda = db.get(Agenda, 1, with_for_update=True)
    if agenda.demo:
        return
    if any(db.query(model).first() for model in (Booking, Client, Service, Payment)):
        raise RuntimeError("La demo requiere tablas vacías. Desactiva SEED_DEMO para conservar datos previos.")
    agenda.demo = True
    names = ["Luna Sol","Mía Prado","Sara Mar","Lucía Río","Emma Luz","Mateo Rey","Ana Flor","David Valle","Eva Paz","Nora Vega","Juan Alba","Iris Luna"]
    clients = [Client(nombre=n+" (Demo)", telefono=f"00000000{i:02}") for i,n in enumerate(names)]
    services = [Service(nombre=n, precio=p*1000, minutos=m, descripcion="Servicio de demostración")
        for n,p,m in [("Corte de cabello",45,45),("Manicure",38,40),("Coloración",150,90),("Cepillado",40,40),("Diseño de cejas",25,20)]]
    db.add_all(clients+services)
    db.flush()
    current = now()
    for day in range(-30,5):
        for j in range(3+(day*7)%4):
            i = day*5+j
            s = services[[0,1,0,2,3,1,4,0][i%8]]
            start = (current+timedelta(days=day)).replace(hour=8+2*j, minute=0, second=0)
            end = start+timedelta(minutes=s.minutos)
            done = end <= current
            b = Booking(cliente=clients[i%12].id, servicio=s.id, inicio=start, fin=end,
                precio=s.precio, estado="completada" if done else ("pendiente" if i%3==0 else "confirmada"))
            db.add(b)
            db.flush()
            if done:
                db.add(Payment(cita=b.id, fecha=end, valor=b.precio, metodo=["efectivo","tarjeta","transferencia"][i%3]))
    db.commit()

if __name__ == "__main__":
    initialize()
    with Session(engine) as db:
        seed(db)

