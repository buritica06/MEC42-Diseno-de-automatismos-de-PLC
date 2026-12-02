/**
 * Cliente del Gemelo Digital: WebSocket con el servidor puente (puente/servidor_puente.py).
 *
 *   PLC (PLCSIM + NetToPLCsim) ⇄ puente (python-snap7) ⇄ WebSocket JSON ⇄ esta página
 *
 * Mensajes recibidos:
 *   { tipo: 'conexion', estado: 'conectando'|'conectado'|'desconectado'|'error', detalle, pista }
 *   { tipo: 'estado', db, I, Q, M, pos, ent, T, t, n }   (≈ 20 Hz)
 * Mensajes enviados:
 *   { tipo: 'pulso', var }          pulsador momentáneo (el puente lo suelta a los 0.35 s)
 *   { tipo: 'fijar', var, valor }   selector o sensor del gemelo
 *
 * La URL se toma de ?puente=ws://host:puerto/ws; si la página la sirve el propio puente
 * se usa el mismo origen; en cualquier otro caso (Vite local o GitHub Pages) ws://127.0.0.1:8765/ws.
 */
const PUERTO_PUENTE = 8765;
const DATOS_VIEJOS_MS = 1500; // sin estados nuevos durante este tiempo ⇒ error de comunicación

export function urlPuente() {
  const q = new URLSearchParams(globalThis.location?.search ?? '');
  if (q.get('puente')) return q.get('puente');
  const loc = globalThis.location;
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(loc?.hostname ?? '');
  // Página servida por el propio puente (http://127.0.0.1:8765): mismo origen
  if (local && Number(loc.port) === PUERTO_PUENTE) return `ws://${loc.host}/ws`;
  // Vite en local o sitio publicado (GitHub Pages): el puente corre en el PC del usuario.
  // Los navegadores permiten ws://127.0.0.1 desde páginas https (localhost es «origen seguro»).
  return `ws://127.0.0.1:${PUERTO_PUENTE}/ws`;
}

export function crearClienteGemelo({ url = urlPuente(), WS = globalThis.WebSocket } = {}) {
  const st = {
    url,
    ws: 'cerrado', // cerrado | conectando | abierto
    plc: { estado: 'desconectado', detalle: 'Sin puente', pista: '' },
    img: null,
    recibido: 0,
    reintentos: 0,
  };
  const oyentes = new Set();
  let ws = null;
  let temporizador = null;
  let vigia = null;
  let activo = false;

  const emitir = () => oyentes.forEach((f) => f(st));

  function programar() {
    if (!activo) return;
    clearTimeout(temporizador);
    const espera = Math.min(5000, 500 * 2 ** Math.min(st.reintentos, 4));
    st.reintentos += 1;
    temporizador = setTimeout(conectar, espera);
  }

  function conectar() {
    if (!activo) return;
    st.ws = 'conectando';
    emitir();
    try {
      ws = new WS(url);
    } catch {
      st.ws = 'cerrado';
      programar();
      return;
    }
    ws.onopen = () => {
      st.ws = 'abierto';
      st.reintentos = 0;
      emitir();
    };
    ws.onmessage = (ev) => {
      let m;
      try {
        m = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (m.tipo === 'estado') {
        st.img = m;
        st.recibido = Date.now();
      } else if (m.tipo === 'conexion') {
        st.plc = { estado: m.estado, detalle: m.detalle ?? '', pista: m.pista ?? '' };
        if (m.estado !== 'conectado') st.img = null;
      }
      emitir();
    };
    ws.onclose = () => {
      st.ws = 'cerrado';
      st.img = null;
      st.plc = {
        estado: 'desconectado',
        detalle: 'Sin servidor puente',
        pista: 'Inicie el puente: python puente/servidor_puente.py --plc <IP de NetToPLCsim>',
      };
      emitir();
      programar();
    };
    ws.onerror = () => {}; // onclose gestiona la reconexión
  }

  function enviar(obj) {
    if (ws && ws.readyState === 1) {
      ws.send(JSON.stringify(obj));
      return true;
    }
    return false;
  }

  return {
    estado: st,
    on(fn) {
      oyentes.add(fn);
      return () => oyentes.delete(fn);
    },
    iniciar() {
      if (activo) return;
      activo = true;
      st.reintentos = 0;
      conectar();
      // Vigía: datos que dejan de llegar con el PLC «conectado» ⇒ error
      vigia = setInterval(() => emitir(), 500);
    },
    detener() {
      activo = false;
      clearTimeout(temporizador);
      clearInterval(vigia);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
      ws = null;
      st.ws = 'cerrado';
      st.img = null;
      emitir();
    },
    reconectar() {
      if (ws) ws.close();
      else {
        st.reintentos = 0;
        conectar();
      }
    },
    pulsar: (variable) => enviar({ tipo: 'pulso', var: variable }),
    fijar: (variable, valor) => enviar({ tipo: 'fijar', var: variable, valor: Boolean(valor) }),
  };
}

/** Resumen para el indicador: nivel 'conectado' | 'conectando' | 'desconectado' | 'error'. */
export function resumenConexion(st, ahora = Date.now()) {
  if (st.ws !== 'abierto') {
    return st.ws === 'conectando'
      ? { nivel: 'conectando', texto: 'Conectando con el puente…', detalle: st.url }
      : { nivel: 'desconectado', texto: 'Desconectado · sin puente', detalle: st.plc.pista || st.url };
  }
  const p = st.plc;
  if (p.estado === 'conectado') {
    if (!st.img || ahora - st.recibido > DATOS_VIEJOS_MS)
      return { nivel: 'error', texto: 'Error · el PLC no envía datos', detalle: p.detalle };
    return { nivel: 'conectado', texto: 'Conectado · PLC en línea', detalle: p.detalle };
  }
  if (p.estado === 'error') return { nivel: 'error', texto: 'Error de comunicación S7', detalle: p.pista || p.detalle };
  if (p.estado === 'conectando') return { nivel: 'conectando', texto: 'Conectando con el PLC…', detalle: p.detalle };
  return { nivel: 'desconectado', texto: 'Desconectado · PLC no accesible', detalle: p.pista || p.detalle };
}
