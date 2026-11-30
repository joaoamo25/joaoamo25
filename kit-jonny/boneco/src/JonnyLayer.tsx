/**
 * Camada do Jonny (fundo transparente) com o rig original do Escala 1:1 (JoaoRig + peças).
 * Movimento igual ao EscalaJonnyRepos: poses com curva quíntica + batida da fala por palavra + física das juntas,
 * boca pelo volume real da voz (dB por quadro), rosto com expressão e olhar, piscadas.
 * Os tempos vêm de dados.json (gerado a partir do tempos.json do reel).
 */
import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { JoaoRig, simular, simularRosto, TORSO, type Alvo, type Fala, type AlvoRosto } from "./JoaoRig";
import D from "./dados.json";

const POSE: Record<string, Alvo> = {
  repouso: { sA: 7, eA: 8, sB: -7, eB: -8, head: 0, torso: 0 },
  apresenta: { sA: 28, eA: 48, sB: -28, eB: -48, head: -3, torso: 0 },
  apontaCimaEsq: { sA: 142, eA: 12, sB: -10, eB: -14, head: -7, torso: -2.5 },
  apontaEsq: { sA: 88, eA: 14, sB: -10, eB: -14, head: -5, torso: -2 },
  ombros: { sA: 32, eA: 64, sB: -32, eB: -64, head: 5, torso: 0 },
  corte: { sA: 12, eA: 10, sB: -40, eB: -8, head: -6, torso: -4 },
  celebra: { sA: 150, eA: 20, sB: -150, eB: -20, head: 0, torso: 0 },
};
type K = { t: number; pose: string };
const GESTOS = D.gestos as K[];
const mj = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * x * (10 - 15 * x + 6 * x * x));
const poseEm = (k: K, t: number): Alvo => {
  if (k.pose !== "aceno") return POSE[k.pose];
  const w = Math.sin(2 * Math.PI * 2.4 * t);
  return { sA: 7, eA: 8, sB: -132, eB: -30 + 22 * w, head: -4, torso: -2 };
};
const lerpA = (a: Alvo, b: Alvo, u: number): Alvo => ({ sA: a.sA + (b.sA - a.sA) * u, eA: a.eA + (b.eA - a.eA) * u, sB: a.sB + (b.sB - a.sB) * u, eB: a.eB + (b.eB - a.eB) * u, head: a.head + (b.head - a.head) * u, torso: a.torso + (b.torso - a.torso) * u });
const ONSETS = D.onsets as { t: number; peso: number }[];
const pulso = (x: number) => (x < 0 ? 0 : (x / 0.11) * Math.exp(1 - x / 0.11));
const trilha = (t: number): Alvo => {
  let i = 0;
  for (let k = 0; k < GESTOS.length; k++) if (t >= GESTOS[k].t) i = k;
  const cur = GESTOS[i], prev = GESTOS[Math.max(0, i - 1)];
  const dur = cur.pose === "corte" ? 0.12 : 0.42;
  const a = lerpA(poseEm(prev, t), poseEm(cur, t), mj((t - cur.t) / dur));
  let bat = 0;
  for (const o of ONSETS) { const x = t - o.t; if (x > -0.05 && x < 0.8) bat += o.peso * pulso(x); }
  const livreA = cur.pose === "apresenta" || cur.pose === "ombros" || cur.pose === "repouso";
  return { ...a, head: a.head - 2.4 * bat + 1.3 * Math.sin(2 * Math.PI * 0.33 * t + 1), torso: a.torso - 0.6 * bat + 0.8 * Math.sin(2 * Math.PI * 0.21 * t), eA: a.eA + (livreA ? 7 * bat : 0), eB: a.eB - 7 * bat };
};
const ROSTO = D.rosto as ({ t: number } & AlvoRosto)[];
const rostoAlvo = (t: number): AlvoRosto => { let k = ROSTO[0]; for (const r of ROSTO) if (t >= r.t) k = r; return k; };
const BOCA = D.boca as number[];
const N = D.n as number;
const bocaReal = (f: number): Fala => {
  const d = BOCA[f] ?? -90;
  if (f > N - 20) return "sorriso";
  if (d < -34) return "neutro";
  if (d > -20 && f % 5 < 2) return "o";
  return "fala";
};
const PISCAS = D.piscas as number[];
const piscaEm = (t: number): number => {
  for (const b of PISCAS) { const d = (t - b) * 30; if (d >= 0 && d < 5) return d < 1 ? 0.6 : 1; }
  return 0;
};
const CAM = D.cam as [number, number, number][]; // por quadro: x do quadril, y do quadril, escala
const bob = (f: number, seed: number, amp = 6) => Math.sin((f + seed * 37) / 17) * amp;

export const JonnyLayer: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const est = React.useMemo(() => simular(durationInFrames, fps, trilha), [durationInFrames, fps]);
  const rostos = React.useMemo(() => simularRosto(durationInFrames, fps, rostoAlvo), [durationInFrames, fps]);
  const t = frame / fps;
  const [hx, hy, esc] = CAM[Math.min(frame, CAM.length - 1)];
  return (
    <AbsoluteFill style={{ background: "transparent", overflow: "hidden" }}>
      <JoaoRig estado={est[Math.min(frame, est.length - 1)]} fala={bocaReal(frame)} pisca={piscaEm(t)} x={hx - TORSO.hip[0] * esc} y={hy - TORSO.hip[1] * esc + bob(frame, 7, 4)} escala={esc} rosto={rostos[Math.min(frame, rostos.length - 1)]} />
    </AbsoluteFill>
  );
};
