import test from 'node:test'
import assert from 'node:assert/strict'
import {metrics} from './src/api.ts'
test('Totales por fecha y citas vigentes',()=>{
const data={ahora:'2026-12-01T08:00',pagos:[{valor:10,fecha:'2026-11-30'},{valor:23,fecha:'2026-12-01'}],servicios:[{id:1}],citas:['pendiente','cancelada','confirmada'].map(estado=>({estado,servicio:1,inicio:'2026-12-01T09:00'}))}
const x=metrics(data)
assert.deepEqual([x.count,x.pending,x.month,x.day,x.next.length,x.top[0].n,x.week[5].total],[2,1,23,23,2,2,10])
})
