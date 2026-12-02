# Mapa de variables · Gemelo Digital ↔ TIA Portal (PLCSIM) ↔ WinCC

> Generado por `puente/generar_mapa.py` desde `puente/mapa_variables.py`. No editar a mano.

CPU: **PLC_Estacion_Giro** (S7-1200, CPU 1214C DC/DC/DC). Bloque de intercambio: **DB10 "DB_Sim"** con **acceso optimizado desactivado** (offsets absolutos). La web nunca accede al PLC directamente: lo hace el servidor puente (python-snap7, rack 0 / slot 1) y la web habla con el puente por WebSocket (`ws://localhost:8765/ws`).

WinCC (KTP700 Basic) usa las mismas variables por acceso simbólico (`DB_Sim.*`, `X0…`, `Y1_MAS…`), de modo que web, WinCC y PLCSIM ven y modifican el mismo estado.

## 1. Web → PLC (órdenes y sensor del gemelo)

| Variable TIA | Dirección absoluta | Tipo | Modo de escritura | Elemento de la interfaz web | Efecto en el programa |
|---|---|---|---|---|---|
| `DB_Sim.HMI_MARCHA` | `DB10.DBX0.4` | Bool | pulso | Boton MARCHA / tecla Espacio | Pulsador de marcha (NA) -> %I0.0 MARCHA |
| `DB_Sim.HMI_PARADA` | `DB10.DBX0.5` | Bool | pulso | Boton PARADA / tecla Esc | Pulsador de parada (anula %I0.1 PARADA, NC) |
| `DB_Sim.HMI_REPOS` | `DB10.DBX0.6` | Bool | pulso | Boton REPOS | Pulsador de reposicion -> %I0.5 REPOS |
| `DB_Sim.HMI_PULSO` | `DB10.DBX0.7` | Bool | pulso | Boton PULSO_MAN | Ciclo a ciclo -> %I0.3 PULSO_MAN |
| `DB_Sim.HMI_SEL_AUTO` | `DB10.DBX1.0` | Bool | selector | Selector Regimen (SEL_AUTO) | Automatico continuo -> %I0.2 SEL_AUTO |
| `DB_Sim.SETA` | `DB10.DBX0.2` | Bool | selector | Boton ESTOP / tecla E | Seta de emergencia -> %I1.6 ESTOP = 0 |
| `DB_Sim.RT_DISPARO` | `DB10.DBX0.3` | Bool | selector | Boton RT_LUB | Disparo termico -> %I1.7 RT_LUB = 0 |
| `DB_Sim.PIEZA_CINTA1` | `DB10.DBX0.1` | Bool | sensor | Pieza al final de la cinta 1 (planta 3D) | Sensor S_CINTA1 -> %I0.4 (lo calcula el gemelo) |
| `DB_Sim.SIM_ON` | `DB10.DBX0.0` | Bool | selector | (configuracion) | 1 = FC_Sim_Planta simula sensores (PLCSIM) |
| `DB_Sim.GEMELO_ON` | `DB10.DBX1.6` | Bool | vida | (puente) | Gemelo conectado (lo escribe el puente) |
| `DB_Sim.VIDA_WEB` | `DB10.DBW72` | Int | contador 1 s | (puente) | Vida del enlace |

*pulso*: el puente escribe 1 y lo devuelve a 0 a los 0.35 s (pulsador NA). *selector*: queda fijado. *sensor*: lo calcula la planta 3D (pieza al final de la cinta 1) y lo escribe cuando cambia.

## 2. PLC → Web: salidas (%Q)

| Tag TIA | Dirección | Tipo | Elemento de la interfaz web |
|---|---|---|---|
| `Y1_MAS` | `%Q0.0` (QB0) | Bool | LED qY1p |
| `Y1_MENOS` | `%Q0.1` (QB0) | Bool | LED qY1m |
| `Y2_MAS` | `%Q0.2` (QB0) | Bool | LED qY2p |
| `Y2_MENOS` | `%Q0.3` (QB0) | Bool | LED qY2m |
| `Y3_MAS` | `%Q0.4` (QB0) | Bool | LED qY3p (giro de la mesa) |
| `Y3_MENOS` | `%Q0.5` (QB0) | Bool | LED qY3m (bloqueo) |
| `Y4` | `%Q0.6` (QB0) | Bool | LED qY4 / giro de brocas |
| `Y_BARR` | `%Q0.7` (QB0) | Bool | LED qYB / virutas y tobera cian |
| `KM_LUB` | `%Q1.0` (QB1) | Bool | Motor M_LUB: anillo verde girando |
| `H_VENT` | `%Q1.1` (QB1) | Bool | Piloto ventosas |
| `H_MARCHA` | `%Q1.2` (QB1) | Bool | Piloto pMarcha / baliza verde |
| `H_PIEZA` | `%Q1.3` (QB1) | Bool | Piloto pPieza |
| `H_G` | `%Q1.4` (QB1) | Bool | Piloto herramienta G |
| `H_H` | `%Q1.5` (QB1) | Bool | Piloto herramienta H |
| `H_I` | `%Q1.6` (QB1) | Bool | Piloto herramienta I |
| `H_JK` | `%Q1.7` (QB1) | Bool | Pilotos herramientas J/K |

## 3. PLC → Web: etapas GRAFCET y marcas (%M)

| Tag TIA | Dirección | Tipo | Clave web (`planta.M`) |
|---|---|---|---|
| `X0` | `%M0.0` | Bool | `0` |
| `X1` | `%M0.1` | Bool | `1` |
| `X2` | `%M0.2` | Bool | `2` |
| `X3` | `%M0.3` | Bool | `3` |
| `X4` | `%M0.4` | Bool | `4` |
| `X5` | `%M0.5` | Bool | `5` |
| `X6` | `%M0.6` | Bool | `6` |
| `X7` | `%M0.7` | Bool | `7` |
| `X8` | `%M1.0` | Bool | `8` |
| `X9` | `%M1.1` | Bool | `9` |
| `X7W` | `%M1.2` | Bool | `7w` |
| `X8W` | `%M1.3` | Bool | `8w` |
| `X20` | `%M2.0` | Bool | `20` |
| `X21` | `%M2.1` | Bool | `21` |
| `X22` | `%M2.2` | Bool | `22` |
| `X23` | `%M2.3` | Bool | `23` |
| `X30` | `%M3.0` | Bool | `30` |
| `X31` | `%M3.1` | Bool | `31` |
| `X32` | `%M3.2` | Bool | `32` |
| `X33` | `%M3.3` | Bool | `33` |
| `X35` | `%M3.5` | Bool | `35` |
| `X36` | `%M3.6` | Bool | `36` |
| `X341` | `%M4.0` | Bool | `34b` |
| `X342` | `%M4.1` | Bool | `34r` |
| `X343` | `%M4.2` | Bool | `34s` |
| `LUB_OK` | `%M5.0` | Bool | `-` |
| `MARCHA_MEM` | `%M5.1` | Bool | `-` |
| `SEL_TEMP` | `%M5.4` | Bool | `-` |
| `FALLA` | `%M5.5` | Bool | `-` |

## 4. PLC → Web: entradas (%I) vía espejo en DB10

Las entradas se leen del espejo `DB_Sim.IMG_I0` / `IMG_I1` (copiado por `FC_Sim_Planta` al final del simulador), porque PLCSIM reescribe la imagen de entradas en cada ciclo.

| Tag TIA | Dirección | Espejo leído | Elemento de la interfaz web |
|---|---|---|---|
| `MARCHA` | `%I0.0` | `DB10.DBX2.0` | LED iMARCHA |
| `PARADA` | `%I0.1` | `DB10.DBX2.1` | LED iPARADA |
| `SEL_AUTO` | `%I0.2` | `DB10.DBX2.2` | LED iSEL_AUTO |
| `PULSO_MAN` | `%I0.3` | `DB10.DBX2.3` | LED iPULSO_MAN |
| `S_CINTA1` | `%I0.4` | `DB10.DBX2.4` | LED iS_CINTA1 / sc1 |
| `REPOS` | `%I0.5` | `DB10.DBX2.5` | LED iREPOS |
| `B1` | `%I0.6` | `DB10.DBX2.6` | LED B1, a0, c0 |
| `B2` | `%I0.7` | `DB10.DBX2.7` | LED B2, a1, c1 |
| `B3` | `%I1.0` | `DB10.DBX3.0` | LED B3, b0, d0 |
| `B4` | `%I1.1` | `DB10.DBX3.1` | LED B4, b1, d1 |
| `S1` | `%I1.2` | `DB10.DBX3.2` | LED S1, e0 |
| `S2` | `%I1.3` | `DB10.DBX3.3` | LED S2, e1 |
| `S3` | `%I1.4` | `DB10.DBX3.4` | LED S3, F0...K0 |
| `B5` | `%I1.5` | `DB10.DBX3.5` | LED B5, F1...K1 |
| `ESTOP` | `%I1.6` | `DB10.DBX3.6` | LED iESTOP / baliza roja |
| `RT_LUB` | `%I1.7` | `DB10.DBX3.7` | LED iRT_LUB |

## 5. PLC → Web: carreras, mesa y contadores

| Variable TIA | Dirección | Tipo | Unidad | Elemento de la interfaz web |
|---|---|---|---|---|
| `DB_Sim.POS_A` | `DB10.DBD4` | Real | % | Vastagos verticales de los transportes T1/T2 (A, C) |
| `DB_Sim.POS_B` | `DB10.DBD8` | Real | % | Carros horizontales T1/T2 (B, D) |
| `DB_Sim.POS_E` | `DB10.DBD12` | Real | % | Vastago del cilindro de giro E |
| `DB_Sim.POS_F` | `DB10.DBD16` | Real | % | Herramientas F...K (taladros y desbarbado) |
| `DB_Sim.ANGULO` | `DB10.DBD20` | Real | grados | Rotacion de la mesa revolver |
| `DB_Sim.POS_MESA` | `DB10.DBW24` | Int | — | Estacion indexada 0...5 |
| `DB_Sim.ETAPA_GP` | `DB10.DBW26` | Int | — | Etapa GP (78 = 7||8, 708 = 7w/8w) |
| `DB_Sim.ETAPA_GS` | `DB10.DBW28` | Int | — | Etapa GS |
| `DB_Sim.ETAPA_GL` | `DB10.DBW30` | Int | — | Etapa GL/GM |
| `DB_Sim.PIEZAS` | `DB10.DBD32` | DInt | — | Contador de piezas del PLC |
| `DB_Sim.VA` | `DB10.DBX1.1` | Bool | — | Valvula biestable Cil.1 (A/C) |
| `DB_Sim.VB` | `DB10.DBX1.2` | Bool | — | Valvula biestable Cil.2 (B/D) |
| `DB_Sim.VE` | `DB10.DBX1.3` | Bool | — | Valvula biestable Cil.3 (E) |
| `DB_Sim.V_SUCCION` | `DB10.DBX1.5` | Bool | — | Ventosas: brillo morado y LED pVent |

## 6. PLC → Web: temporizadores (tiempo transcurrido y restante)

| Temporizador | Instancia TIA | ET leído | PT | Elemento de la interfaz web |
|---|---|---|---|---|
| T_LUB | `DB_Timers.T_X21` | `DB10.DBD44` (Time, ms) | 3.0 s | Lubricacion central (GL 21) · panel «Temporizadores PLC (ET / resta)» |
| T_VAC | `DB_Timers.T_X2` | `DB10.DBD48` (Time, ms) | 0.3 s | Vacio estabilizado (GP 2) · panel «Temporizadores PLC (ET / resta)» |
| T_LIB | `DB_Timers.T_X6` | `DB10.DBD52` (Time, ms) | 0.2 s | Despresurizacion (GP 6) · panel «Temporizadores PLC (ET / resta)» |
| T_SINC | `DB_Timers.T_SYNC` | `DB10.DBD56` (Time, ms) | 0.4 s | Convergencia 7w . 8w · panel «Temporizadores PLC (ET / resta)» |
| T_REP1 | `DB_Timers.T_X31` | `DB10.DBD60` (Time, ms) | 1.0 s | Reposicion paso 1 (GS 31) · panel «Temporizadores PLC (ET / resta)» |
| T_REP2 | `DB_Timers.T_X32` | `DB10.DBD64` (Time, ms) | 1.0 s | Reposicion paso 2 (GS 32) · panel «Temporizadores PLC (ET / resta)» |
| T_REL34 | `DB_Timers.T_X342` | `DB10.DBD68` (Time, ms) | 0.2 s | Liberacion 34.2 · panel «Temporizadores PLC (ET / resta)» |

## 7. Copias para WinCC Basic

`DB_Sim.POS_A_I … ANGULO_I` (`DB10.DBW74…82`, Int): copias enteras de las carreras para las animaciones de la HMI KTP700 Basic.

