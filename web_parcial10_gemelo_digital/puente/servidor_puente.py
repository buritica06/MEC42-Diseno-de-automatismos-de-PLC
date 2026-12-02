# -*- coding: utf-8 -*-
"""
Servidor puente del Gemelo Digital: PLC S7-1200 (PLCSIM + NetToPLCsim) <-> navegador.

  PLC  --(S7/ISO-on-TCP, python-snap7)-->  puente  --(WebSocket JSON, 20 Hz)-->  web
  web  --(WebSocket JSON: pulso / fijar)-->  puente  --(escritura de bits en DB10)-->  PLC

Uso:
    python servidor_puente.py --plc 127.0.0.1             (NetToPLCsim escuchando en esa IP)
    python servidor_puente.py --plc 192.168.0.1 --puerto 8765 --periodo 0.05
Endpoints:
    ws://localhost:8765/ws      flujo bidireccional
    GET /api/estado             ultimo estado leido
    GET /api/mapa               mapa de variables
    /                           sitio web compilado (carpeta ../dist), si existe
"""
import argparse
import asyncio
import json
import logging
import os
import queue
import struct
import threading
import time
from pathlib import Path

import snap7
from snap7.type import Area, WordLen
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

import mapa_variables as MV

log = logging.getLogger("puente")
CMD = {c[0]: c for c in MV.COMANDOS}
DURACION_PULSO = 0.35  # s que se mantiene a 1 un pulsador (el PLC lo ve en varios ciclos)

PISTAS = {
    "connection refused": "Nadie escucha en el puerto 102: inicie NetToPLCsim (como administrador) y pulse Start Server.",
    "timed out": "Sin respuesta: compruebe la IP de NetToPLCsim y que PLCSIM este en RUN.",
    "function not available": "Active PUT/GET: Propiedades CPU > Proteccion y seguridad > Mecanismos de conexion.",
    "address out of range": "DB10 no existe o es optimizado: descargue el proyecto (DB_Sim no optimizado, DB10).",
    "item not available": "DB10 no existe o es optimizado: descargue el proyecto (DB_Sim no optimizado, DB10).",
}


def pista(msg: str) -> str:
    m = msg.lower()
    for k, v in PISTAS.items():
        if k in m:
            return v
    return ""


def bit(buf, byte, b):
    return bool(buf[byte] >> b & 1)


def decodificar(db: bytearray, mk: bytearray, pa: bytearray) -> dict:
    """Convierte las areas leidas en el JSON que consume la web."""
    e = {
        "db": {c[0]: bit(db, c[1], c[2]) for c in MV.COMANDOS},
        "I": {n: bit(db, by, b) for (n, by, b, _d, _w) in MV.ENTRADAS},
        "Q": {n: bit(pa, by, b) for (n, by, b, _d, _w) in MV.SALIDAS},
        "M": {n: bit(mk, by, b) for (n, by, b, _d, _w) in MV.MARCAS},
    }
    e["db"].update({n: bit(db, by, b) for (n, by, b, _w) in MV.BITS_DB})
    e["pos"] = {n: round(struct.unpack_from(">f", db, off)[0], 3) for (n, off, _u, _w) in MV.REALES}
    ent = {}
    for (n, off, tipo, _w) in MV.ENTEROS:
        ent[n] = struct.unpack_from(">i" if tipo == "DInt" else ">h", db, off)[0]
    e["ent"] = ent
    e["T"] = {n: {"et": struct.unpack_from(">i", db, off)[0], "pt": pt} for (n, off, pt, _i, _w) in MV.TEMPORIZADORES}
    return e


class EnlacePLC(threading.Thread):
    """Hilo de comunicacion S7: sondeo periodico, escrituras de bits y reconexion automatica."""

    def __init__(self, ip, rack, slot, tcp, periodo, publicar):
        super().__init__(daemon=True)
        self.ip, self.rack, self.slot, self.tcp, self.periodo = ip, rack, slot, tcp, periodo
        self.publicar = publicar
        self.cola = queue.Queue()
        self.cli = snap7.client.Client()
        self.conexion = {"estado": "desconectado", "detalle": "Iniciando", "pista": "", "plc": ip}
        self.pulsos = {}  # nombre -> instante de liberacion
        self.vida = 0
        self.t_vida = 0.0
        self.clientes_web = 0
        self.lecturas = 0
        self.t0 = time.time()
        self.ultimo = None
        self.parar = False

    # ---------------- escritura de un bit de DB10 (no pisa los bits que escribe el PLC)
    def _escribir_bit(self, nombre, valor):
        _n, byte, b, _t, _w, _d = CMD[nombre]
        self.cli.write_area(Area.DB, MV.DB_GEMELO, byte * 8 + b, bytearray([1 if valor else 0]), WordLen.Bit)

    def ordenar(self, orden: dict):
        self.cola.put(orden)

    def _estado_conexion(self, estado, detalle="", p=""):
        cambio = self.conexion["estado"] != estado or self.conexion["detalle"] != detalle
        self.conexion = {"estado": estado, "detalle": detalle, "pista": p, "plc": self.ip}
        if cambio:
            log.info("PLC %s: %s %s", estado, detalle, p)
            self.publicar({"tipo": "conexion", **self.conexion})

    def run(self):
        while not self.parar:
            if not self.cli.get_connected():
                try:
                    self._estado_conexion("conectando", f"{self.ip}:{self.tcp} rack {self.rack} slot {self.slot}")
                    self.cli.connect(self.ip, self.rack, self.slot, self.tcp)
                    self._estado_conexion("conectado", f"PLC {self.ip} (DB{MV.DB_GEMELO})")
                except Exception as ex:  # noqa: BLE001
                    msg = str(ex)
                    self._estado_conexion("desconectado", msg, pista(msg) or PISTAS["connection refused"])
                    try:
                        self.cli.disconnect()
                    except Exception:  # noqa: BLE001
                        pass
                    time.sleep(2.0)
                    continue
            try:
                self._ciclo()
                time.sleep(self.periodo)
            except Exception as ex:  # noqa: BLE001
                msg = str(ex)
                self._estado_conexion("error", msg, pista(msg))
                try:
                    self.cli.disconnect()
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(2.0)

    def _ciclo(self):
        ahora = time.time()
        # 1) ordenes pendientes de la web
        while not self.cola.empty():
            o = self.cola.get_nowait()
            nombre = o.get("var")
            if nombre not in CMD or CMD[nombre][3] == "vida":
                continue
            if o.get("tipo") == "pulso":
                self._escribir_bit(nombre, True)
                self.pulsos[nombre] = ahora + DURACION_PULSO
            elif o.get("tipo") == "fijar":
                self._escribir_bit(nombre, bool(o.get("valor")))
        # 2) liberacion de pulsadores
        for nombre, t in list(self.pulsos.items()):
            if ahora >= t:
                self._escribir_bit(nombre, False)
                del self.pulsos[nombre]
        # 3) vida del gemelo (1 s)
        if ahora - self.t_vida >= 1.0:
            self.t_vida = ahora
            self.vida = (self.vida + 1) % 32768
            self.cli.write_area(Area.DB, MV.DB_GEMELO, MV.VIDA_WEB, bytearray(struct.pack(">h", self.vida)))
            self._escribir_bit("GEMELO_ON", self.clientes_web > 0)
        # 4) lectura del proceso
        db = self.cli.db_read(MV.DB_GEMELO, 0, MV.DB_TAM)
        mk = self.cli.read_area(Area.MK, 0, 0, MV.N_MARCAS)
        pa = self.cli.read_area(Area.PA, 0, 0, MV.N_SALIDAS)
        est = decodificar(db, mk, pa)
        self.lecturas += 1
        est["t"] = round(ahora, 3)
        est["n"] = self.lecturas
        self.ultimo = est
        self.publicar({"tipo": "estado", **est})


def crear_app(args):
    app = FastAPI(title="Puente Gemelo Digital - Estacion de giro temporizado")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    clientes: set[WebSocket] = set()
    ultimo = {"estado": None}
    bucle = {"loop": None}
    salida: asyncio.Queue | None = None

    def publicar(msg):  # llamado desde el hilo S7
        if msg.get("tipo") == "estado":
            ultimo["estado"] = msg
        if bucle["loop"] and salida is not None:
            bucle["loop"].call_soon_threadsafe(salida.put_nowait, msg)

    enlace = EnlacePLC(args.plc, args.rack, args.slot, args.tcp, args.periodo, publicar)

    async def difusor():
        while True:
            msg = await salida.get()
            # Se descartan estados intermedios si la web va mas lenta (solo el ultimo importa)
            if msg.get("tipo") == "estado" and not salida.empty():
                continue
            texto = json.dumps(msg, separators=(",", ":"))
            for ws in list(clientes):
                try:
                    await ws.send_text(texto)
                except Exception:  # noqa: BLE001
                    clientes.discard(ws)

    @app.on_event("startup")
    async def inicio():
        nonlocal salida
        salida = asyncio.Queue()
        bucle["loop"] = asyncio.get_running_loop()
        asyncio.create_task(difusor())
        enlace.start()

    @app.on_event("shutdown")
    async def fin():
        enlace.parar = True

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await ws.accept()
        clientes.add(ws)
        enlace.clientes_web = len(clientes)
        await ws.send_text(json.dumps({"tipo": "conexion", **enlace.conexion}))
        if ultimo["estado"]:
            await ws.send_text(json.dumps(ultimo["estado"]))
        try:
            while True:
                datos = json.loads(await ws.receive_text())
                if datos.get("tipo") in ("pulso", "fijar"):
                    enlace.ordenar(datos)
                elif datos.get("tipo") == "ping":
                    await ws.send_text(json.dumps({"tipo": "pong", "t": time.time()}))
        except (WebSocketDisconnect, RuntimeError, json.JSONDecodeError):
            pass
        finally:
            clientes.discard(ws)
            enlace.clientes_web = len(clientes)

    @app.get("/api/estado")
    async def api_estado():
        return JSONResponse({"conexion": enlace.conexion, "estado": ultimo["estado"]})

    @app.get("/api/mapa")
    async def api_mapa():
        return JSONResponse({k: getattr(MV, k) for k in ("DB_GEMELO", "COMANDOS", "ENTRADAS", "SALIDAS", "MARCAS",
                                                          "REALES", "ENTEROS", "TEMPORIZADORES")})

    dist = Path(__file__).resolve().parent.parent / "dist"
    if dist.is_dir() and not args.sin_web:
        # Windows: prefijo \\?\ para rutas > 260 caracteres (carpetas profundas de OneDrive);
        # follow_symlink: en OneDrive las carpetas son puntos de reanalisis.
        raiz = "\\\\?\\" + str(dist) if os.name == "nt" and not str(dist).startswith("\\\\?\\") else str(dist)
        app.mount("/", StaticFiles(directory=raiz, html=True, follow_symlink=True), name="web")
    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plc", default="127.0.0.1", help="IP donde escucha NetToPLCsim (o el PLC real)")
    ap.add_argument("--rack", type=int, default=0)
    ap.add_argument("--slot", type=int, default=1, help="S7-1200: rack 0, slot 1")
    ap.add_argument("--tcp", type=int, default=102, help="Puerto ISO-on-TCP del PLC")
    ap.add_argument("--puerto", type=int, default=8765, help="Puerto HTTP/WebSocket del puente")
    ap.add_argument("--host", default="127.0.0.1", help="Interfaz de escucha (0.0.0.0 = toda la red: solo en aula controlada)")
    ap.add_argument("--periodo", type=float, default=0.05, help="Periodo de sondeo S7 (s)")
    ap.add_argument("--sin-web", action="store_true", help="No servir la carpeta dist")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log.info("Puente Gemelo Digital: PLC %s (rack %d slot %d) -> ws://localhost:%d/ws", args.plc, args.rack, args.slot, args.puerto)
    uvicorn.run(crear_app(args), host=args.host, port=args.puerto, log_level="warning")


if __name__ == "__main__":
    main()
