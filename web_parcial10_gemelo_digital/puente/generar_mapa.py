# -*- coding: utf-8 -*-
"""Genera ../MAPA_VARIABLES.md a partir de mapa_variables.py (fuente unica)."""
from pathlib import Path

import mapa_variables as MV

L = []
w = L.append
w("# Mapa de variables · Gemelo Digital ↔ TIA Portal (PLCSIM) ↔ WinCC\n")
w("> Generado por `puente/generar_mapa.py` desde `puente/mapa_variables.py`. No editar a mano.\n")
w(f"CPU: **PLC_Estacion_Giro** (S7-1200, CPU 1214C DC/DC/DC). Bloque de intercambio: **DB{MV.DB_GEMELO} \"DB_Sim\"** "
  "con **acceso optimizado desactivado** (offsets absolutos). La web nunca accede al PLC directamente: lo hace el "
  "servidor puente (python-snap7, rack 0 / slot 1) y la web habla con el puente por WebSocket (`ws://localhost:8765/ws`).\n")
w("WinCC (KTP700 Basic) usa las mismas variables por acceso simbólico (`DB_Sim.*`, `X0…`, `Y1_MAS…`), de modo que web, "
  "WinCC y PLCSIM ven y modifican el mismo estado.\n")

w("## 1. Web → PLC (órdenes y sensor del gemelo)\n")
w("| Variable TIA | Dirección absoluta | Tipo | Modo de escritura | Elemento de la interfaz web | Efecto en el programa |")
w("|---|---|---|---|---|---|")
for n, by, bi, modo, web, desc in MV.COMANDOS:
    w(f"| `DB_Sim.{n}` | `DB{MV.DB_GEMELO}.DBX{by}.{bi}` | Bool | {modo} | {web} | {desc} |")
w(f"| `DB_Sim.VIDA_WEB` | `DB{MV.DB_GEMELO}.DBW{MV.VIDA_WEB}` | Int | contador 1 s | (puente) | Vida del enlace |\n")
w("*pulso*: el puente escribe 1 y lo devuelve a 0 a los 0.35 s (pulsador NA). *selector*: queda fijado. "
  "*sensor*: lo calcula la planta 3D (pieza al final de la cinta 1) y lo escribe cuando cambia.\n")

w("## 2. PLC → Web: salidas (%Q)\n")
w("| Tag TIA | Dirección | Tipo | Elemento de la interfaz web |")
w("|---|---|---|---|")
for n, by, bi, d, web in MV.SALIDAS:
    w(f"| `{n}` | `{d}` (QB{by}) | Bool | {web} |")
w("")
w("## 3. PLC → Web: etapas GRAFCET y marcas (%M)\n")
w("| Tag TIA | Dirección | Tipo | Clave web (`planta.M`) |")
w("|---|---|---|---|")
for n, by, bi, d, k in MV.MARCAS:
    w(f"| `{n}` | `{d}` | Bool | `{k}` |")
w("")
w("## 4. PLC → Web: entradas (%I) vía espejo en DB10\n")
w("Las entradas se leen del espejo `DB_Sim.IMG_I0` / `IMG_I1` (copiado por `FC_Sim_Planta` al final del simulador), "
  "porque PLCSIM reescribe la imagen de entradas en cada ciclo.\n")
w("| Tag TIA | Dirección | Espejo leído | Elemento de la interfaz web |")
w("|---|---|---|---|")
for n, by, bi, d, web in MV.ENTRADAS:
    w(f"| `{n}` | `{d}` | `DB{MV.DB_GEMELO}.DBX{by}.{bi}` | {web} |")
w("")
w("## 5. PLC → Web: carreras, mesa y contadores\n")
w("| Variable TIA | Dirección | Tipo | Unidad | Elemento de la interfaz web |")
w("|---|---|---|---|---|")
for n, off, u, web in MV.REALES:
    w(f"| `DB_Sim.{n}` | `DB{MV.DB_GEMELO}.DBD{off}` | Real | {u} | {web} |")
for n, off, t, web in MV.ENTEROS:
    pref = "DBD" if t == "DInt" else "DBW"
    w(f"| `DB_Sim.{n}` | `DB{MV.DB_GEMELO}.{pref}{off}` | {t} | — | {web} |")
for n, by, bi, web in MV.BITS_DB:
    w(f"| `DB_Sim.{n}` | `DB{MV.DB_GEMELO}.DBX{by}.{bi}` | Bool | — | {web} |")
w("")
w("## 6. PLC → Web: temporizadores (tiempo transcurrido y restante)\n")
w("| Temporizador | Instancia TIA | ET leído | PT | Elemento de la interfaz web |")
w("|---|---|---|---|---|")
for n, off, pt, inst, web in MV.TEMPORIZADORES:
    w(f"| {n} | `{inst}` | `DB{MV.DB_GEMELO}.DBD{off}` (Time, ms) | {pt / 1000:.1f} s | {web} · panel «Temporizadores PLC (ET / resta)» |")
w("")
w("## 7. Copias para WinCC Basic\n")
w(f"`DB_Sim.POS_A_I … ANGULO_I` (`DB{MV.DB_GEMELO}.DBW74…82`, Int): copias enteras de las carreras para las animaciones "
  "de la HMI KTP700 Basic.\n")
Path(__file__).resolve().parent.parent.joinpath("MAPA_VARIABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("MAPA_VARIABLES.md generado")
