# Semana 10 - Estación de giro temporizado | Gemelo Digital

**En producción:** https://buritica06.github.io/MEC42-Diseno-de-automatismos-de-PLC/parcial10-gemelo/
(sitio independiente del original `web_parcial10_giro_temporizado` → `/parcial10/`, que no se modifica).

Sitio web de **MEC42 — Diseño de automatismos de PLC** (IUB) que acompaña la guía del Examen Parcial II (Semana 10),
convertido en **gemelo digital**: abre por defecto en modo *Gemelo digital* (use `?modo=web` para la simulación
independiente). En el sitio publicado el gemelo funciona con el puente corriendo en el PC del usuario
(`ws://127.0.0.1:8765/ws`); los navegadores pueden pedir permiso de acceso a la red local la primera vez.
Se construyó con la plantilla transversal de la IUB usada en `web_lab8_alimentos_del_valle` (Vite + Three.js + GSAP + KaTeX + lil-gui) y conserva su arquitectura: router por hash, capítulos modulares, anfitrión de visualizaciones con carga diferida y tema claro/oscuro.

> **Gemelo Digital.** La Figura 1 funciona en dos modos (selector *Modo de operación → Lógica de control*):
> **Simulación web** (independiente, como siempre) o **Gemelo digital**, sincronizado en tiempo real y de forma
> bidireccional con el programa de TIA Portal ejecutado en **PLCSIM** y con la HMI **WinCC**.
> Guía de despliegue: [Gemelo Digital: despliegue local](#gemelo-digital-despliegue-local) · Mapa de variables: [MAPA_VARIABLES.md](MAPA_VARIABLES.md)

## Contenido

| Capítulo             | Contenido                                                                                                           |
| -------------------- | ------------------------------------------------------------------------------------------------------------------- |
| 1. Introducción      | Contexto técnico breve, objetivo y subsistemas con su equivalencia en el banco de 4 cilindros                       |
| 2. Simulación 3D     | **Figura 1** animada: mesa revólver de 6 cunas, transportes 1 y 2, herramientas F–K, cintas, M_LUB, Y_BARRIDO y PLC |
| 3. Diagrama de fases | Diagrama espacio-fase interactivo (planta A–K / banco), reproducción del ciclo y tabla del GRAFCET GP               |

## Comandos

Requiere Node.js 20.19 o superior.

```bash
npm install
npm run dev
```

| Comando         | Qué hace                                                                                       |
| --------------- | ---------------------------------------------------------------------------------------------- |
| `npm test`      | Pruebas de la lógica del automatismo (secuencia, tiempos, emergencia, reposición)              |
| `npm run lint`  | ESLint                                                                                         |
| `npm run build` | Sitio optimizado en `dist/` (rutas relativas: funciona en cualquier subcarpeta o GitHub Pages) |

## Arquitectura

| Archivo                              | Responsabilidad                                                                                               |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------- |
| `src/content/secuencia.js`           | **Fuente única de datos**: carreras, temporizadores, etapas, fases y trazas del espacio-fase                  |
| `src/viz/three/giroLogica.js`        | Programa del S7-1200 sin Three.js: GP (M0–M9, 7w, 8w), GL/GM (M20–M23), GS (M30–M36), scan de 5 ms            |
| `src/viz/three/giroTemporizado3D.js` | Escena 3D: geometría fusionada por material, LED instanciados, interpolación entre scans, render bajo demanda |
| `src/diagrams/espacioFase.js`        | Diagrama SVG accesible y temático (tokens `--viz-*`)                                                          |
| `src/viz/host.js`                    | Carga diferida, panel de controles, lecturas y barra de fases sincronizada                                    |
| `tests/giro.test.js`                 | 12 pruebas de la secuencia y de los modos GEMMA                                                               |

### Decisiones de modelado

- La mesa tiene **seis cunas** (indexación de 60°): carga 210°, taladrado 270°, asiento 330°, desbarbado 30°, espera 90° y descarga 150°. Así la cuna que vacía el transporte 2 llega vacía a la posición de carga tras el giro.
- A/C, B/D, E y F…K comparten válvula (Y1, Y2, Y3, Y4), igual que en el banco de cuatro cilindros.
- El botón **MARCHA** del panel, tras energizar o tras una emergencia, ejecuta antes la reposición (REPOS) como lo haría el operario.
- Si una emergencia ocurre después del giro con las ventosas activas, la cuna de descarga ya trae otra pieza; la simulación lo señala como aviso y retira la pieza retenida (limitación útil para discutir junto con las preguntas de profundización).

## Rendimiento y accesibilidad

- Three.js, troika y lil-gui se cargan solo al acercarse la escena; los diagramas no dependen de WebGL.
- El bucle se detiene fuera de pantalla y sin movimiento; la calidad baja por escalones si el equipo no sostiene ~45 fps.
- Escena con teclado (Espacio, P, E, 0, flechas, + / −, R), diagramas navegables con Tab y flechas, `prefers-reduced-motion` respetado.

---

## Gemelo Digital: despliegue local

```
 ┌────────────── PC del estudiante (todo en local) ───────────────────────────────────────────┐
 │                                                                                             │
 │  TIA Portal V17 ──descarga──▶ S7-PLCSIM V17 (CPU 1214C)  ◀──simbólico──  WinCC RT (KTP700)   │
 │                                   ▲  S7online (PLCSIM.TCPIP.1)                              │
 │                              NetToPLCsim  ── ISO-on-TCP :102 ──▶  servidor_puente.py         │
 │                                                                   (python-snap7)            │
 │                                                                       ▲  WebSocket :8765     │
 │                                                     navegador ── Figura 1 (modo Gemelo)      │
 └─────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **La lógica (GRAFCET GP, GL/GM y GS) corre en el PLC.** En modo gemelo la web ya no evoluciona etapas: dibuja
  la planta con las etapas `%M`, salidas `%Q`, entradas y carreras que publica el PLC (≈ 20 Hz).
- **Web → PLC:** MARCHA, PARADA, REPOS, PULSO_MAN, régimen SEL_AUTO, seta ESTOP y disparo RT_LUB escriben bits de
  `DB10 "DB_Sim"`. La planta 3D también actúa como sensor: escribe `S_CINTA1` (pieza al final de la cinta 1).
- **PLC → Web:** salidas y pilotos, etapas, sentido de giro de la mesa (Y3+/Y3−) y su ángulo, motor M_LUB,
  temporizadores (tiempo transcurrido y restante) y contador de piezas. La HMI WinCC lee y escribe las mismas
  variables, por lo que web, WinCC y PLCSIM permanecen sincronizados.
- **Indicador de comunicación** (esquina superior izquierda de la escena): *Conectado* (verde), *Conectando* (ámbar),
  *Desconectado* (gris: no hay puente o NetToPLCsim) y *Error* (rojo: el PLC rechaza el acceso o deja de responder).
  Cliente y puente se **reconectan solos** (WebSocket con espera exponencial; S7 cada 2 s).

Tabla completa de correspondencia tag ↔ dirección ↔ elemento web: **[MAPA_VARIABLES.md](MAPA_VARIABLES.md)**.

### 1. Requisitos

| Software | Versión probada | Uso |
| --- | --- | --- |
| TIA Portal (STEP 7 + WinCC) | V17 | Programa ladder, HMI y PLCSIM |
| S7-PLCSIM | V17 | CPU 1214C simulada |
| NetToPLCsim | 1.2.5 ([SourceForge](https://sourceforge.net/projects/nettoplcsim/)) | Expone PLCSIM por TCP/IP (puerto 102) |
| Python | 3.10 o superior | Servidor puente |
| Node.js | 20.19 o superior | Solo para compilar o desarrollar la web |

```powershell
cd puente
python -m pip install -r requirements.txt
```

### 2. Configuración en TIA Portal

El proyecto `Estacion_Giro_Temporizado` ya trae los bloques del gemelo (`DB_Sim` = **DB10**, `FC_Sim_Planta` llamado
al inicio de OB1). Compruebe o ajuste:

1. **Acceso PUT/GET**: *PLC_Estacion_Giro → Propiedades → General → Protección y seguridad → Mecanismos de conexión →*
   ☑ **Permitir acceso vía comunicación PUT/GET del interlocutor remoto**.
2. **Nivel de acceso**: *Protección y seguridad → Nivel de acceso →* **Acceso completo (sin protección)** (en un PLC real
   use contraseñas; esto es solo para la simulación).
3. **DB sin acceso optimizado**: *DB_Sim (DB10) → Propiedades → Atributos →* ☐ **Acceso optimizado al bloque**
   (debe estar desmarcado; los offsets de `MAPA_VARIABLES.md` dependen de ello). Número de DB: **10**.
4. **Dirección IP** de la CPU: `192.168.0.1` (PROFINET X1). El gemelo no usa esta IP directamente; NetToPLCsim la
   enlaza con la IP local que elija.
5. Compile (*Software (compilar todo)*), **Online → Simulación → Iniciar** y descargue al PLCSIM (acción
   *Reinicializar* para DB10 si lo pide). Ponga la CPU en **RUN**.

> `DB_Sim.SIM_ON = TRUE` hace que `FC_Sim_Planta` simule los cilindros dentro del PLC (necesario con PLCSIM).
> Con la planta real ponga `SIM_ON = FALSE`.

### 3. Configuración de PLCSIM y NetToPLCsim

1. *Panel de control → Ajustar interface PG/PC* (o desde TIA: *Online → Ajustar interface PG/PC*):
   punto de acceso **S7ONLINE (STEP 7) → PLCSIM.TCPIP.1** (TIA V14 o posterior).
2. Ejecute **NetToPLCsim.exe como administrador**. A la pregunta de detener el servicio *SIMATIC IE PC Station*
   / *IEPG Help* que ocupa el puerto 102 responda **Sí**.
3. **Add** una estación:
   - *Network IP Address*: la IP local donde escuchará (p. ej. `127.0.0.1` o la IP del adaptador de red del PC).
   - *Plcsim IP Address*: `192.168.0.1` (botón `...` y elija la CPU simulada).
   - *Rack/Slot*: `0 / 1`.
4. Pulse **Start Server**: el estado debe pasar a *Running*.

> **Orden de arranque (verificado con TIA V17 / PLCSIM V17):**
> 1) NetToPLCsim como administrador (libera el puerto 102) → 2) en TIA *Online → Simulación → Iniciar* y descargar
> (PLCSIM en RUN) → 3) WinCC RT (*Online → Simulación → Iniciar* sobre el HMI) → 4) NetToPLCsim *Add* + *Start Server*
> → 5) puente → 6) navegador.
> Si PLCSIM y WinCC RT ya estaban en marcha cuando NetToPLCsim detuvo el servicio del puerto 102, su enlace S7online
> queda roto: NetToPLCsim acepta el TCP pero corta la sesión (`Connection closed by peer`) y WinCC muestra `####`.
> Solución: cerrar PLCSIM y WinCC RT, volver a iniciar la simulación desde TIA, descargar y arrancar WinCC RT.

### 4. Levantar el gemelo

```powershell
# 1) Servidor puente (desde la carpeta puente/) — usar la IP que se puso en NetToPLCsim
python servidor_puente.py --plc 127.0.0.1
```

```powershell
# 2a) Producción: el puente sirve la web ya compilada (npm run build) en el mismo puerto
start http://127.0.0.1:8765/?modo=gemelo#/capitulo/02-simulacion
```

```powershell
# 2b) Desarrollo: Vite con recarga en caliente; la web se conecta sola a ws://localhost:8765/ws
npm run dev
```

En la Figura 1 elija *Modo de operación → Lógica de control → Gemelo digital (TIA Portal / PLCSIM)* (o abra la URL con
`?modo=gemelo`). Use **MARCHA: iniciar**: si el PLC está en emergencia (GS 30) la web pulsa REPOS y, al llegar a
servicio normal, MARCHA, igual que el operario. **WinCC RT** (*Online → Simulación → Iniciar* sobre el HMI) puede
correr a la vez: los mandos de cualquiera de las dos interfaces actúan sobre el mismo PLC.

Opciones del puente: `--plc IP`, `--tcp 102`, `--rack 0`, `--slot 1`, `--puerto 8765`, `--periodo 0.05`,
`--host 127.0.0.1` (use `0.0.0.0` solo en una red de aula controlada: cualquiera en la red podría mandar órdenes al PLC),
`--sin-web`. Otra URL de puente para la web: `?puente=ws://host:puerto/ws`.

### 5. Comprobación rápida

```powershell
python prueba_puente.py
```

Envía REPOS, MARCHA, AUTO y SETA por WebSocket y verifica la respuesta del PLC (12 comprobaciones).
`GET http://127.0.0.1:8765/api/estado` devuelve el último estado leído y `GET /api/mapa` el mapa de variables.

**Sin NetToPLCsim (solo para probar la web y el puente):** `plc_virtual.py` publica el mismo mapa de memoria y ejecuta
las mismas redes ladder del proyecto (importadas de `generar_ladder.py`). *No sustituye a PLCSIM* ni a TIA Portal.

```powershell
python plc_virtual.py --ladder "<carpeta con generar_ladder.py>" --tcp 1102
```

```powershell
python servidor_puente.py --plc 127.0.0.1 --tcp 1102
```

### 6. Diagnóstico

| Indicador / mensaje | Causa probable | Solución |
| --- | --- | --- |
| *Desconectado · sin puente* | `servidor_puente.py` no está en marcha o usa otro puerto | Inicie el puente; o `?puente=ws://…` |
| *Desconectado · PLC no accesible* (`Connection refused`) | NetToPLCsim detenido o IP distinta | *Start Server* en NetToPLCsim; `--plc` = Network IP |
| *Error* `Function not available` | PUT/GET desactivado | Paso 2.1 y volver a descargar |
| *Error* `Address out of range` / `Item not available` | DB10 no existe u optimizado | Paso 2.3, compilar y descargar |
| *Error · el PLC no envía datos* | PLCSIM en STOP o NetToPLCsim colgado | CPU a RUN; reiniciar NetToPLCsim |
| *Error* / *Desconectado* con `Connection closed by peer` | PLCSIM arrancado antes de que NetToPLCsim liberara el puerto 102 | Reiniciar la simulación del PLC desde TIA y descargar (ver orden de arranque) |
| WinCC RT muestra `####` | Mismo caso: enlace S7online de WinCC RT roto | Cerrar el RT Simulator e iniciar de nuevo la simulación del HMI |
| NetToPLCsim no deja pulsar *Add* | Corre como administrador (otros programas no pueden controlarlo) | Configurarlo a mano en su ventana |
| La web se mueve pero WinCC no | WinCC RT no iniciado o con otro PLC | *Online → Simulación → Iniciar* sobre el HMI |

### 7. Archivos del gemelo

| Archivo | Responsabilidad |
| --- | --- |
| `puente/servidor_puente.py` | Puente S7 ↔ WebSocket (FastAPI + python-snap7): sondeo 20 Hz, escritura de bits, pulsos, vida, reconexión |
| `puente/mapa_variables.py` | **Fuente única** del mapa de variables (lo usan el puente y `generar_mapa.py`) |
| `puente/prueba_puente.py` | Prueba automática del enlace web ↔ PLC |
| `puente/plc_virtual.py` | PLC virtual de pruebas con el mismo mapa de memoria (no sustituye a PLCSIM) |
| `src/gemelo/cliente.js` | Cliente WebSocket con reconexión automática e indicador Conectado / Desconectado / Error |
| `src/viz/three/giroLogica.js` | `pasoGemelo()`: refleja la imagen del PLC en la planta 3D (etapas, salidas, carreras, mesa, piezas) |
| `src/viz/three/giroTemporizado3D.js` | Selector de modo, mandos hacia el PLC, insignia de conexión y lecturas del gemelo |
| `tests/gemelo.test.js` | Pruebas del modo gemelo y del indicador de conexión |
