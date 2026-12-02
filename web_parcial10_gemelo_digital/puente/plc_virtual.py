# -*- coding: utf-8 -*-
"""
PLC VIRTUAL DE PRUEBAS (no sustituye a PLCSIM).

Servidor S7 (snap7.server) que publica el MISMO mapa de memoria que la CPU de TIA Portal
(DB10 "DB_Sim" no optimizado, marcas MB0..MB5, salidas QB0..QB1) y ejecuta en ciclo de scan
las MISMAS redes ladder del proyecto (importadas de generar_ladder.py) mas el simulador de
planta equivalente a FC_Sim_Planta. Sirve para probar el puente y la web sin NetToPLCsim.

    python plc_virtual.py --ladder "<carpeta que contiene generar_ladder.py>" --tcp 1102
    python servidor_puente.py --plc 127.0.0.1 --tcp 1102
"""
import argparse
import contextlib
import io
import struct
import sys
import time

import snap7
from snap7.type import SrvArea

import mapa_variables as MV

class ServidorS7(snap7.server.Server):
    """snap7.server descarta el numero de bit en escrituras WordLen.Bit (escribe el byte entero).
    Un S7-1200 real escribe el bit; aqui se emula con lectura-modificacion-escritura."""

    def _parse_address_specification(self, addr_spec):
        r = super()._parse_address_specification(addr_spec)
        if r and len(addr_spec) >= 12:
            r["bit"] = struct.unpack(">I", b"\x00" + bytes(addr_spec[9:12]))[0] % 8
        return r

    def _parse_write_address(self, request):
        r = super()._parse_write_address(request)
        spec = request.get("parameters", {}).get("address_spec", {})
        if r and spec.get("word_len") == 1:  # S7WordLen.BIT
            area, db, start, count, data = r
            mem = self.memory_areas.get((area, db))
            if mem is not None and start < len(mem):
                b = mem[start]
                b = (b | (1 << spec["bit"])) if (data[0] & 1) else (b & ~(1 << spec["bit"]))
                r = (area, db, start, count, bytearray([b & 0xFF]))
        return r


CARRERA = {"A": (0.8, 0.8), "B": (1.1, 1.0), "E": (1.0, 0.9), "F": (1.1, 0.8)}


def cargar_ladder(carpeta):
    sys.path.insert(0, carpeta)
    with contextlib.redirect_stdout(io.StringIO()):
        import generar_ladder as G  # noqa: PLC0415
    return G


class SoftPLC:
    def __init__(self, G):
        self.G = G
        self.m = {}
        self.tmr = {}
        self.dir = {t[0]: t[1] for t in G.TAGS}  # nombre -> %I0.0 / %Q / %M
        self.sim = dict(VA=0, VB=0, VE=0, E_ANT=0, POS_A=0.0, POS_B=0.0, POS_E=0.0, POS_F=0.0, MESA=0, ANG=0.0)
        self.run(G.ob100, 0.0)

    def g(self, op):
        return self.m.get(op, 0)

    def ev(self, e):
        if e[0] == "c":
            v = bool(self.g(e[1]))
            return (not v) if e[2] else v
        if e[0] == "and":
            return all(self.ev(i) for i in e[1])
        return any(self.ev(i) for i in e[1])

    def run(self, nets, dt):
        for (_t, _c, _x, cond, outs) in nets:
            rlo = True if cond is None else self.ev(cond)
            for o in outs:
                if o[0] == "=":
                    self.m[o[1]] = int(rlo)
                elif o[0] == "S" and rlo:
                    self.m[o[1]] = 1
                elif o[0] == "R" and rlo:
                    self.m[o[1]] = 0
                elif o[0] == "TON":
                    pt = o[2]
                    sec = float(pt[2:-2]) / 1000 if pt.endswith("ms") else float(pt[2:-1])
                    self.tmr[o[1]] = min(sec, self.tmr.get(o[1], 0.0) + dt) if rlo else 0.0
                    self.m[o[1] + ".Q"] = int(rlo and self.tmr[o[1]] >= sec - 1e-9)
                elif o[0] == "INC" and rlo:
                    self.m[o[1]] = self.g(o[1]) + 1

    # ---------------- equivalente a FC_Sim_Planta (SIM_ON = 1)
    def planta(self, db, dt):
        b = lambda by, bi: bool(db[by] >> bi & 1)  # noqa: E731
        s, m = self.sim, self.m
        seta, rt = b(0, 2), b(0, 3)
        pw = not seta
        for cil, mas, menos in (("VA", "Y1_MAS", "Y1_MENOS"), ("VB", "Y2_MAS", "Y2_MENOS"), ("VE", "Y3_MAS", "Y3_MENOS")):
            if m.get(mas) and pw and not m.get(menos):
                s[cil] = 1
            if m.get(menos) and not (m.get(mas) and pw):
                s[cil] = 0
        for pos, avance, (te, tr) in (("POS_A", s["VA"], CARRERA["A"]), ("POS_B", s["VB"], CARRERA["B"]),
                                      ("POS_E", s["VE"], CARRERA["E"]), ("POS_F", m.get("Y4") and pw, CARRERA["F"])):
            s[pos] = min(100.0, s[pos] + 100 * dt / te) if avance else max(0.0, s[pos] - 100 * dt / tr)
        if s["POS_E"] >= 100 and not s["E_ANT"]:
            s["MESA"] = (s["MESA"] + 1) % 6
        s["E_ANT"] = s["POS_E"] >= 100
        s["ANG"] = s["MESA"] * 60.0 + (s["POS_E"] * 0.6 if s["VE"] and not s["E_ANT"] else 0.0)
        m.update(B1=int(s["POS_A"] <= 0), B2=int(s["POS_A"] >= 100), B3=int(s["POS_B"] <= 0), B4=int(s["POS_B"] >= 100),
                 S1=int(s["POS_E"] <= 0), S2=int(s["POS_E"] >= 100), S3=int(s["POS_F"] <= 0), B5=int(s["POS_F"] >= 100),
                 S_CINTA1=int(b(0, 1)), MARCHA=int(b(0, 4)), REPOS=int(b(0, 6)), PULSO_MAN=int(b(0, 7)),
                 SEL_AUTO=int(b(1, 0)), PARADA=int(not b(0, 5)), ESTOP=int(not seta), RT_LUB=int(not rt))

    def scan(self, db, mk, pa, dt):
        G = self.G
        self.planta(db, dt)
        for fc in (G.fc_seg, G.fc_lub, G.fc_gp, G.fc_out):
            self.run(fc, dt)
        self.publicar(db, mk, pa)

    def _byte(self, area_pref, n):
        v = 0
        for name, addr, _t, _c in self.G.TAGS:
            if addr.startswith(area_pref):
                by, bi = addr[len(area_pref):].split(".")
                if int(by) == n and self.m.get(name):
                    v |= 1 << int(bi)
        return v

    def publicar(self, db, mk, pa):
        s, m = self.sim, self.m
        for i in range(MV.N_MARCAS):
            mk[i] = self._byte("%M", i)
        for i in range(MV.N_SALIDAS):
            pa[i] = self._byte("%Q", i)
        db[2], db[3] = self._byte("%I", 0), self._byte("%I", 1)
        b1 = db[1] & 0b11000001  # conserva HMI_SEL_AUTO (1.0), GEMELO_ON (1.6) y RESERVA
        b1 |= (s["VA"] << 1) | (s["VB"] << 2) | (s["VE"] << 3) | (int(s["E_ANT"]) << 4) | (int(bool(m.get("DB_Proceso.V_SUCCION"))) << 5)
        db[1] = b1
        for off, v in ((4, s["POS_A"]), (8, s["POS_B"]), (12, s["POS_E"]), (16, s["POS_F"]), (20, s["ANG"])):
            struct.pack_into(">f", db, off, v)
        etapa = lambda tab, d: next((v for k, v in tab if m.get(k)), d)  # noqa: E731
        gp = -1
        for k, v in (("X0", 0), ("X1", 1), ("X2", 2), ("X3", 3), ("X4", 4), ("X5", 5), ("X6", 6), ("X7", 78), ("X8", 78),
                     ("X7W", 708), ("X8W", 708), ("X9", 9)):
            if m.get(k):
                gp = v
        gs = etapa([("X30", 30), ("X31", 31), ("X32", 32), ("X33", 33), ("X341", 341), ("X342", 342), ("X343", 343), ("X36", 36)], -1)
        gl = etapa([("X20", 20), ("X21", 21), ("X22", 22), ("X23", 23)], -1)
        struct.pack_into(">hhhhi", db, 24, s["MESA"], gp, gs, gl, int(m.get("DB_Proceso.PIEZAS", 0)))
        for (_n, off, _pt, inst, _w) in MV.TEMPORIZADORES:
            struct.pack_into(">i", db, off, int(self.tmr.get(inst, 0.0) * 1000))
        for off, v in ((74, s["POS_A"]), (76, s["POS_B"]), (78, s["POS_E"]), (80, s["POS_F"]), (82, s["ANG"])):
            struct.pack_into(">h", db, off, int(round(v)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ladder", required=True, help="Carpeta con generar_ladder.py (redes LAD del proyecto TIA)")
    ap.add_argument("--tcp", type=int, default=1102)
    args = ap.parse_args()
    plc = SoftPLC(cargar_ladder(args.ladder))
    # bytearray: snap7.server comparte este buffer (un array ctypes se copiaria)
    db, mk, pa, pe = bytearray(MV.DB_TAM), bytearray(16), bytearray(4), bytearray(4)
    db[0] = 0b00000011  # SIM_ON = 1, PIEZA_CINTA1 = 1 (valores de arranque de DB_Sim)
    srv = ServidorS7()
    srv.register_area(SrvArea.DB, MV.DB_GEMELO, db)
    srv.register_area(SrvArea.MK, 0, mk)
    srv.register_area(SrvArea.PA, 0, pa)
    srv.register_area(SrvArea.PE, 0, pe)
    srv.start(tcp_port=args.tcp)
    print(f"PLC virtual en 127.0.0.1:{args.tcp}  (DB{MV.DB_GEMELO}, MB0..MB5, QB0..QB1)  Ctrl+C para salir")
    t = time.perf_counter()
    try:
        while True:
            ahora = time.perf_counter()
            dt, t = min(0.1, ahora - t), ahora
            plc.scan(db, mk, pa, dt)
            time.sleep(0.005)
    except KeyboardInterrupt:
        pass
    finally:
        srv.stop()
        srv.destroy()


if __name__ == "__main__":
    main()
