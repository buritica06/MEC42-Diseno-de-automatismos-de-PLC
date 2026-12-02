import { describe, it, expect } from 'vitest';
import { createPlanta, ESTACIONES } from '../src/viz/three/giroLogica.js';
import { resumenConexion } from '../src/gemelo/cliente.js';

/** Imagen del PLC como la publica el puente (todos los bits a 0 salvo los indicados). */
function imagen({ M = {}, Q = {}, I = {}, db = {}, pos = {}, ent = {} } = {}) {
  const base = (nombres) => Object.fromEntries(nombres.map((n) => [n, false]));
  return {
    M: { ...base(['X0', 'X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7', 'X8', 'X9', 'X7W', 'X8W', 'X20', 'X21', 'X22', 'X23',
      'X30', 'X31', 'X32', 'X33', 'X341', 'X342', 'X343', 'X35', 'X36']), ...M },
    Q: { ...base(['Y1_MAS', 'Y1_MENOS', 'Y2_MAS', 'Y2_MENOS', 'Y3_MAS', 'Y3_MENOS', 'Y4', 'Y_BARR', 'KM_LUB', 'H_MARCHA']), ...Q },
    I: { ESTOP: true, RT_LUB: true, PARADA: true, B1: true, B3: true, S1: true, S3: true, S_CINTA1: true, ...I },
    db: { V_SUCCION: false, SETA: false, RT_DISPARO: false, PIEZA_CINTA1: true, ...db },
    pos: { POS_A: 0, POS_B: 0, POS_E: 0, POS_F: 0, ANGULO: 0, ...pos },
    ent: { POS_MESA: 0, ETAPA_GP: -1, ETAPA_GS: 30, ETAPA_GL: 20, PIEZAS: 0, ...ent },
    T: {},
  };
}

describe('Gemelo digital: la web refleja la imagen del PLC', () => {
  it('mapea las marcas %M a las etapas de la web (34.x → 34b/34r/34s)', () => {
    const p = createPlanta();
    p.setGemelo(true);
    p.pasoGemelo(imagen({ M: { X36: true, X22: true, X7W: true, X8W: true, X341: true } }));
    expect(p.etapaGL()).toBe(22);
    expect(p.etapasGP()).toEqual(['7w', '8w']);
    expect(p.M['34b']).toBe(true);
  });

  it('los sensores que muestra la web son los del PLC y no los de su planta', () => {
    const p = createPlanta();
    p.setGemelo(true);
    p.pasoGemelo(imagen({ I: { B1: false, B2: true } }));
    expect(p.sensores().B2).toBe(true);
    expect(p.sensores().B1).toBe(false);
  });

  it('las carreras siguen al PLC sin saltos y con la cinemática nominal', () => {
    const p = createPlanta();
    p.setGemelo(true);
    const img = imagen({ pos: { POS_A: 30 } });
    p.pasoGemelo(img);
    expect(p.AC.u).toBeCloseTo(0.005 / 0.8, 6); // un paso a la velocidad nominal de A/C (0.8 s)
    for (let i = 0; i < 100; i++) p.pasoGemelo(img);
    expect(p.AC.u).toBeCloseTo(0.3, 6); // alcanza la carrera publicada y se detiene en ella
    img.pos.POS_A = 90; // salto grande (reconexión): alineación inmediata
    p.pasoGemelo(img);
    expect(p.AC.u).toBeCloseTo(0.9, 6);
  });

  it('el flanco de V_SUCCION del PLC toma la pieza de la cinta 1 y la deja en la cuna de carga', () => {
    const p = createPlanta({ precarga: false });
    p.setGemelo(true);
    expect(p.piezaEnTomaCinta1()).toBe(true);
    p.pasoGemelo(imagen({ M: { X2: true }, db: { V_SUCCION: true }, pos: { POS_A: 100, POS_B: 0 } }));
    expect(p.piezas.some((x) => x.estado === 'A')).toBe(true);
    expect(p.piezaEnTomaCinta1()).toBe(false); // el gemelo escribirá S_CINTA1 = 0 en el PLC
    p.pasoGemelo(imagen({ M: { X6: true }, db: { V_SUCCION: false }, pos: { POS_A: 100, POS_B: 100 } }));
    const enCuna = p.piezas.find((x) => x.estado === 'cuna');
    expect(enCuna).toBeTruthy();
    expect(p.cunas[p.cunaEn(ESTACIONES.carga)]).toBe(enCuna.id);
  });

  it('la mesa gira hacia el ángulo publicado por el PLC', () => {
    const p = createPlanta();
    p.setGemelo(true);
    const img = imagen({ pos: { ANGULO: 60 }, Q: { Y3_MAS: true } });
    for (let i = 0; i < 400; i++) p.pasoGemelo(img);
    expect(p.mesa.ang).toBeCloseTo(ESTACIONES.carga + 60, 1);
  });
});

describe('Indicador de conexión', () => {
  const st = (ws, plc, img = null, recibido = 0) => ({ ws, plc: { estado: plc, detalle: '', pista: '' }, img, recibido, url: 'ws://x' });
  it('distingue Conectado / Desconectado / Error', () => {
    const ahora = 10_000;
    expect(resumenConexion(st('cerrado', 'desconectado'), ahora).nivel).toBe('desconectado');
    expect(resumenConexion(st('abierto', 'conectado', {}, ahora - 100), ahora).nivel).toBe('conectado');
    expect(resumenConexion(st('abierto', 'conectado', {}, ahora - 5000), ahora).nivel).toBe('error');
    expect(resumenConexion(st('abierto', 'error'), ahora).nivel).toBe('error');
  });
});
