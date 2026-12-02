# -*- coding: utf-8 -*-
"""
Mapa de variables del Gemelo Digital (fuente unica).

Relaciona los tags del programa de TIA Portal (CPU 1214C, PLC_Estacion_Giro) con los
elementos de la interfaz web. Lo usan el servidor puente (lectura/escritura S7) y
generar_mapa.py (tabla MAPA_VARIABLES.md).

Areas S7: DB = bloque de datos DB10 "DB_Sim" (acceso NO optimizado, offsets fijos),
          M  = marcas (etapas GRAFCET y auxiliares), Q = salidas, I = entradas
          (se leen a traves del espejo DB10.IMG_I0/IMG_I1).
"""

DB_GEMELO = 10        # "DB_Sim"
DB_TAM = 84           # bytes leidos de DB10 en cada ciclo de sondeo

# ------------------------------------------------------------------ Web -> PLC (escritura)
# (nombre, byte, bit, tipo de mando, elemento web, descripcion)
COMANDOS = [
    ("HMI_MARCHA",   0, 4, "pulso",    "Boton MARCHA / tecla Espacio", "Pulsador de marcha (NA) -> %I0.0 MARCHA"),
    ("HMI_PARADA",   0, 5, "pulso",    "Boton PARADA / tecla Esc",     "Pulsador de parada (anula %I0.1 PARADA, NC)"),
    ("HMI_REPOS",    0, 6, "pulso",    "Boton REPOS",                  "Pulsador de reposicion -> %I0.5 REPOS"),
    ("HMI_PULSO",    0, 7, "pulso",    "Boton PULSO_MAN",              "Ciclo a ciclo -> %I0.3 PULSO_MAN"),
    ("HMI_SEL_AUTO", 1, 0, "selector", "Selector Regimen (SEL_AUTO)",  "Automatico continuo -> %I0.2 SEL_AUTO"),
    ("SETA",         0, 2, "selector", "Boton ESTOP / tecla E",        "Seta de emergencia -> %I1.6 ESTOP = 0"),
    ("RT_DISPARO",   0, 3, "selector", "Boton RT_LUB",                 "Disparo termico -> %I1.7 RT_LUB = 0"),
    ("PIEZA_CINTA1", 0, 1, "sensor",   "Pieza al final de la cinta 1 (planta 3D)", "Sensor S_CINTA1 -> %I0.4 (lo calcula el gemelo)"),
    ("SIM_ON",       0, 0, "selector", "(configuracion)",              "1 = FC_Sim_Planta simula sensores (PLCSIM)"),
    ("GEMELO_ON",    1, 6, "vida",     "(puente)",                     "Gemelo conectado (lo escribe el puente)"),
]
VIDA_WEB = 72          # Int: contador de vida del puente (DBW72)

# ------------------------------------------------------------------ PLC -> Web (lectura)
BITS_DB = [  # (nombre, byte, bit, elemento web)
    ("VA", 1, 1, "Valvula biestable Cil.1 (A/C)"),
    ("VB", 1, 2, "Valvula biestable Cil.2 (B/D)"),
    ("VE", 1, 3, "Valvula biestable Cil.3 (E)"),
    ("V_SUCCION", 1, 5, "Ventosas: brillo morado y LED pVent"),
]
REALES = [  # (nombre, offset, unidad, elemento web)
    ("POS_A", 4, "%", "Vastagos verticales de los transportes T1/T2 (A, C)"),
    ("POS_B", 8, "%", "Carros horizontales T1/T2 (B, D)"),
    ("POS_E", 12, "%", "Vastago del cilindro de giro E"),
    ("POS_F", 16, "%", "Herramientas F...K (taladros y desbarbado)"),
    ("ANGULO", 20, "grados", "Rotacion de la mesa revolver"),
]
ENTEROS = [  # (nombre, offset, tipo, elemento web)
    ("POS_MESA", 24, "Int", "Estacion indexada 0...5"),
    ("ETAPA_GP", 26, "Int", "Etapa GP (78 = 7||8, 708 = 7w/8w)"),
    ("ETAPA_GS", 28, "Int", "Etapa GS"),
    ("ETAPA_GL", 30, "Int", "Etapa GL/GM"),
    ("PIEZAS", 32, "DInt", "Contador de piezas del PLC"),
]
TEMPORIZADORES = [  # (nombre, offset ET, PT ms, instancia TIA, elemento web)
    ("T_LUB", 44, 3000, "DB_Timers.T_X21", "Lubricacion central (GL 21)"),
    ("T_VAC", 48, 300, "DB_Timers.T_X2", "Vacio estabilizado (GP 2)"),
    ("T_LIB", 52, 200, "DB_Timers.T_X6", "Despresurizacion (GP 6)"),
    ("T_SINC", 56, 400, "DB_Timers.T_SYNC", "Convergencia 7w . 8w"),
    ("T_REP1", 60, 1000, "DB_Timers.T_X31", "Reposicion paso 1 (GS 31)"),
    ("T_REP2", 64, 1000, "DB_Timers.T_X32", "Reposicion paso 2 (GS 32)"),
    ("T_REL34", 68, 200, "DB_Timers.T_X342", "Liberacion 34.2"),
]
# Entradas: espejo DB10.DBB2 (= %IB0) y DB10.DBB3 (= %IB1)
ENTRADAS = [  # (nombre, byte espejo, bit, direccion TIA, elemento web)
    ("MARCHA", 2, 0, "%I0.0", "LED iMARCHA"), ("PARADA", 2, 1, "%I0.1", "LED iPARADA"),
    ("SEL_AUTO", 2, 2, "%I0.2", "LED iSEL_AUTO"), ("PULSO_MAN", 2, 3, "%I0.3", "LED iPULSO_MAN"),
    ("S_CINTA1", 2, 4, "%I0.4", "LED iS_CINTA1 / sc1"), ("REPOS", 2, 5, "%I0.5", "LED iREPOS"),
    ("B1", 2, 6, "%I0.6", "LED B1, a0, c0"), ("B2", 2, 7, "%I0.7", "LED B2, a1, c1"),
    ("B3", 3, 0, "%I1.0", "LED B3, b0, d0"), ("B4", 3, 1, "%I1.1", "LED B4, b1, d1"),
    ("S1", 3, 2, "%I1.2", "LED S1, e0"), ("S2", 3, 3, "%I1.3", "LED S2, e1"),
    ("S3", 3, 4, "%I1.4", "LED S3, F0...K0"), ("B5", 3, 5, "%I1.5", "LED B5, F1...K1"),
    ("ESTOP", 3, 6, "%I1.6", "LED iESTOP / baliza roja"), ("RT_LUB", 3, 7, "%I1.7", "LED iRT_LUB"),
]
SALIDAS = [  # (nombre, byte, bit, direccion TIA, elemento web)
    ("Y1_MAS", 0, 0, "%Q0.0", "LED qY1p"), ("Y1_MENOS", 0, 1, "%Q0.1", "LED qY1m"),
    ("Y2_MAS", 0, 2, "%Q0.2", "LED qY2p"), ("Y2_MENOS", 0, 3, "%Q0.3", "LED qY2m"),
    ("Y3_MAS", 0, 4, "%Q0.4", "LED qY3p (giro de la mesa)"), ("Y3_MENOS", 0, 5, "%Q0.5", "LED qY3m (bloqueo)"),
    ("Y4", 0, 6, "%Q0.6", "LED qY4 / giro de brocas"), ("Y_BARR", 0, 7, "%Q0.7", "LED qYB / virutas y tobera cian"),
    ("KM_LUB", 1, 0, "%Q1.0", "Motor M_LUB: anillo verde girando"), ("H_VENT", 1, 1, "%Q1.1", "Piloto ventosas"),
    ("H_MARCHA", 1, 2, "%Q1.2", "Piloto pMarcha / baliza verde"), ("H_PIEZA", 1, 3, "%Q1.3", "Piloto pPieza"),
    ("H_G", 1, 4, "%Q1.4", "Piloto herramienta G"), ("H_H", 1, 5, "%Q1.5", "Piloto herramienta H"),
    ("H_I", 1, 6, "%Q1.6", "Piloto herramienta I"), ("H_JK", 1, 7, "%Q1.7", "Pilotos herramientas J/K"),
]
MARCAS = [  # (nombre, byte, bit, direccion TIA, clave web planta.M)
    ("X0", 0, 0, "%M0.0", "0"), ("X1", 0, 1, "%M0.1", "1"), ("X2", 0, 2, "%M0.2", "2"), ("X3", 0, 3, "%M0.3", "3"),
    ("X4", 0, 4, "%M0.4", "4"), ("X5", 0, 5, "%M0.5", "5"), ("X6", 0, 6, "%M0.6", "6"), ("X7", 0, 7, "%M0.7", "7"),
    ("X8", 1, 0, "%M1.0", "8"), ("X9", 1, 1, "%M1.1", "9"), ("X7W", 1, 2, "%M1.2", "7w"), ("X8W", 1, 3, "%M1.3", "8w"),
    ("X20", 2, 0, "%M2.0", "20"), ("X21", 2, 1, "%M2.1", "21"), ("X22", 2, 2, "%M2.2", "22"), ("X23", 2, 3, "%M2.3", "23"),
    ("X30", 3, 0, "%M3.0", "30"), ("X31", 3, 1, "%M3.1", "31"), ("X32", 3, 2, "%M3.2", "32"), ("X33", 3, 3, "%M3.3", "33"),
    ("X35", 3, 5, "%M3.5", "35"), ("X36", 3, 6, "%M3.6", "36"),
    ("X341", 4, 0, "%M4.0", "34b"), ("X342", 4, 1, "%M4.1", "34r"), ("X343", 4, 2, "%M4.2", "34s"),
    ("LUB_OK", 5, 0, "%M5.0", "-"), ("MARCHA_MEM", 5, 1, "%M5.1", "-"), ("SEL_TEMP", 5, 4, "%M5.4", "-"),
    ("FALLA", 5, 5, "%M5.5", "-"),
]
N_MARCAS = 6   # MB0...MB5
N_SALIDAS = 2  # QB0...QB1
