# -*- coding: utf-8 -*-
"""
Prueba automatica del puente (requiere el puente en marcha contra PLCSIM o contra plc_virtual.py).
Envia ordenes por WebSocket como lo hace la web y comprueba la respuesta del PLC:
REPOS -> servicio normal, MARCHA -> lubricacion y marcha, AUTO -> ciclos, SETA -> emergencia.

    python prueba_puente.py [--url ws://127.0.0.1:8765/ws]
"""
import argparse
import asyncio
import json
import time

import websockets


async def main(url):
    ok = fallos = 0
    async with websockets.connect(url) as ws:
        ult = {"estado": None, "conexion": None}

        async def lector():
            async for txt in ws:
                msg = json.loads(txt)
                ult[msg["tipo"]] = msg

        tarea = asyncio.create_task(lector())

        async def esperar(cond, seg, desc):
            nonlocal ok, fallos
            t0 = time.time()
            while time.time() - t0 < seg:
                e = ult["estado"]
                if e and cond(e):
                    ok += 1
                    print(f"  [OK]    {desc}  ({time.time() - t0:.1f} s)")
                    return True
                await asyncio.sleep(0.05)
            fallos += 1
            e = ult["estado"] or {}
            print(f"  [FALLA] {desc}  ent={e.get('ent')} conexion={ult['conexion']}")
            return False

        orden = lambda **o: ws.send(json.dumps(o))  # noqa: E731
        await esperar(lambda e: True, 5, "Llega estado del PLC por WebSocket")
        print("  conexion:", ult["conexion"])
        await orden(tipo="fijar", var="SETA", valor=False)
        await orden(tipo="fijar", var="RT_DISPARO", valor=False)
        await orden(tipo="fijar", var="PIEZA_CINTA1", valor=True)
        await orden(tipo="pulso", var="HMI_REPOS")
        await esperar(lambda e: e["ent"]["ETAPA_GS"] == 36 and e["M"]["X0"], 6, "REPOS -> GS 36 y GP 0 (servicio normal)")
        await orden(tipo="pulso", var="HMI_MARCHA")
        await esperar(lambda e: e["M"]["X21"] and e["Q"]["KM_LUB"], 3, "MARCHA -> GL 21 con KM_LUB (%Q1.0)")
        await esperar(lambda e: e["T"]["T_LUB"]["et"] > 1000, 3, "Temporizador T_LUB en curso (ET leido del PLC)")
        await esperar(lambda e: e["M"]["X22"] and e["Q"]["H_MARCHA"], 4, "GL 22 marcha memorizada (H_MARCHA %Q1.2)")
        await orden(tipo="fijar", var="HMI_SEL_AUTO", valor=True)
        await esperar(lambda e: e["M"]["X1"] and e["Q"]["Y1_MAS"], 3, "AUTO -> GP 1 con Y1+ (%Q0.0)")
        await esperar(lambda e: 0 < e["pos"]["POS_A"] < 100, 2, "Cilindro A/C en movimiento (POS_A real)")
        await esperar(lambda e: e["M"]["X4"] and e["Q"]["Y3_MAS"], 6, "GP 4: giro de mesa Y3+ (%Q0.4)")
        await esperar(lambda e: e["ent"]["POS_MESA"] >= 1 or e["pos"]["ANGULO"] > 0, 3, "Mesa indexa (ANGULO / POS_MESA)")
        p0 = None
        await esperar(lambda e: e["M"]["X9"], 10, "GP 9 retorno a reposo")
        await orden(tipo="fijar", var="SETA", valor=True)
        await esperar(lambda e: e["M"]["X30"] and e["M"]["FALLA"] and not e["I"]["ESTOP"], 2, "SETA -> GS 30, FALLA, ESTOP=0")
        await orden(tipo="fijar", var="SETA", valor=False)
        await orden(tipo="fijar", var="HMI_SEL_AUTO", valor=False)
        await orden(tipo="pulso", var="HMI_REPOS")
        await esperar(lambda e: e["ent"]["ETAPA_GS"] in (33, 36), 8, "Liberar SETA + REPOS -> reposicion (GS 33/36)")
        tarea.cancel()
    print(f"\nResultado: {ok} OK, {fallos} fallos")
    return fallos


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:8765/ws")
    raise SystemExit(asyncio.run(main(ap.parse_args().url)))
