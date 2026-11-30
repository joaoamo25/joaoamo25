/**
 * ESCALA 1:1 · o bonequinho articulado (rig 2D com física).
 * Peças recortadas em ../personagem/pecas. Cada junta é uma mola amortecida com inércia: o antebraço
 * "chicoteia" atrás do ombro, a cabeça atrasa em relação ao tronco, o corpo reage ao movimento dos braços.
 * A simulação é determinística (mesma sequência em todo quadro), então o render é reproduzível.
 */
import React from "react";
import { staticFile, useCurrentFrame, useVideoConfig } from "remotion";

const IMG = (n: string) => staticFile(`joao/${n}.png`);

// ---------- geometria: vem de rig.json (gerado por ../personagem/ferramentas/montar_kit.py) ----------
import RIG from "./joao-rig.json";
type P2 = [number, number];
export const TORSO = { w: RIG.torso.w, h: RIG.torso.h, hip: RIG.torso.hip as P2 };
const HEAD = { w: RIG.cabeca.w, h: RIG.cabeca.h, neck: RIG.cabeca.neck as P2 };
const NECK_ON_TORSO = RIG.torso.neck as P2;
const ARM = { w: RIG.partes.braco_a.w, h: RIG.partes.braco_a.h, shoulder: RIG.braco.shoulder as P2, elbow: RIG.braco.elbow as P2 };
const FORE = { w: RIG.partes.antebraco_a.w, h: RIG.partes.antebraco_a.h, pivot: RIG.antebraco.pivot as P2 };
const SHOULDER_A = RIG.torso.ombro_a as P2;
const SHOULDER_B = RIG.torso.ombro_b as P2;
// braço estilo cartoon: do ombro à ponta dos dedos = 0,75 da altura do tronco, e mais grosso que o natural
const ARM_SY = RIG.arm_scale * (0.75 / 0.87);
const ARM_SX = ARM_SY * 1.35;
const MOUTH = {
  fala: { ...RIG.partes.boca_fala, ...RIG.bocas.boca_fala },
  sorriso: { ...RIG.partes.boca_sorriso, ...RIG.bocas.boca_sorriso },
  o: { ...RIG.partes.boca_o, ...RIG.bocas.boca_o },
} as const;
const EYES = RIG.cabeca.olhos as P2[];
const EYE_W = (RIG.cabeca.olho_w as number[])[0];
const PELE = `rgb(${RIG.cabeca.pele.join(",")})`;

// ---------- física ----------
export type Alvo = { sA: number; eA: number; sB: number; eB: number; head: number; torso: number };
type Junta = { th: number; w: number; k: number; c: number; a: number };
const J = (k: number, c: number): Junta => ({ th: 0, w: 0, k, c, a: 0 });

export type Estado = { sA: number; eA: number; sB: number; eB: number; head: number; torso: number; bob: number };

export function simular(frames: number, fps: number, track: (t: number) => Alvo): Estado[] {
  const sub = 5;
  const dt = 1 / (fps * sub);
  const j = { sA: J(70, 9), eA: J(95, 8), sB: J(70, 9), eB: J(95, 8), head: J(80, 8), torso: J(45, 7) };
  let bob = 0, vbob = 0;
  const out: Estado[] = [];
  for (let f = 0; f < frames; f++) {
    for (let s = 0; s < sub; s++) {
      const t = (f + s / sub) / fps;
      const g = track(t);
      const tg = { sA: g.sA, eA: g.eA, sB: g.sB, eB: g.eB, head: g.head, torso: g.torso };
      // inércia: o filho "sente" a aceleração do pai (usa a aceleração do passo anterior)
      const coup = {
        sA: -0.10 * j.torso.a, sB: -0.10 * j.torso.a,
        eA: -0.55 * j.sA.a, eB: -0.55 * j.sB.a,
        head: -0.65 * j.torso.a - 0.08 * (j.sA.a + j.sB.a),
        torso: -0.025 * (j.sA.a + j.sB.a),
      };
      (Object.keys(j) as (keyof typeof j)[]).forEach((n) => {
        const q = j[n];
        q.a = q.k * ((tg as any)[n] - q.th) - q.c * q.w + (coup as any)[n];
      });
      (Object.keys(j) as (keyof typeof j)[]).forEach((n) => {
        const q = j[n];
        q.w += q.a * dt;
        q.th += q.w * dt;
      });
      // respiração + o corpo "afunda" quando os braços aceleram
      const bobT = 3.5 * Math.sin(2 * Math.PI * 0.32 * t) - 0.012 * (Math.abs(j.sA.a) + Math.abs(j.sB.a));
      const ab = 55 * (bobT - bob) - 9 * vbob;
      vbob += ab * dt;
      bob += vbob * dt;
    }
    out.push({ sA: j.sA.th, eA: j.eA.th, sB: j.sB.th, eB: j.eB.th, head: j.head.th, torso: j.torso.th, bob });
  }
  return out;
}

// ---------- cinemática ----------
const rot = (v: [number, number], deg: number): [number, number] => {
  const a = (deg * Math.PI) / 180;
  return [v[0] * Math.cos(a) - v[1] * Math.sin(a), v[0] * Math.sin(a) + v[1] * Math.cos(a)];
};

type Parte = { src: string; w: number; h: number; piv: [number, number]; at: [number, number]; ang: number; sc: number; sy?: number; op?: number };
const Peca: React.FC<{ p: Parte }> = ({ p }) => (
  <img
    src={p.src}
    style={{
      position: "absolute", left: p.at[0] - p.piv[0] * p.sc, top: p.at[1] - p.piv[1] * (p.sy ?? p.sc),
      width: p.w * p.sc, height: p.h * (p.sy ?? p.sc), transformOrigin: `${p.piv[0] * p.sc}px ${p.piv[1] * (p.sy ?? p.sc)}px`,
      transform: `rotate(${p.ang}deg)`, opacity: p.op ?? 1, userSelect: "none",
    }}
  />
);

// ---------- rosto: olhos e sobrancelhas vetoriais, com física ----------
export type Rosto = {
  abre: number;     // 0 fechado · 0,55 sonolento (o normal dele) · 1 bem aberto
  inclina: number;  // pálpebra: + canto de fora mais baixo (triste), − canto de fora mais alto
  baixo: number;    // pálpebra de baixo subindo (sorriso de olho)
  px: number; py: number; // direção do olhar, −1..1
  pupila: number;   // tamanho da pupila (surpresa encolhe)
  sobY: number;     // sobrancelhas: + sobem
  sobInc: number;   // + ponta de dentro sobe (triste) · − ponta de dentro desce (bravo, desconfiado)
  sobArco: number;  // curvatura
  sobAsym: number;  // + sobrancelha da direita da tela sobe mais (desconfiado)
};
export const EXPR: Record<string, Omit<Rosto, "px" | "py">> = {
  neutro: { abre: 0.55, inclina: 0, baixo: 0, pupila: 1, sobY: 0, sobInc: 0, sobArco: 0.15, sobAsym: 0 },
  tedio: { abre: 0.34, inclina: -0.05, baixo: 0.06, pupila: 1, sobY: -0.3, sobInc: -0.05, sobArco: 0.02, sobAsym: 0 },
  surpresa: { abre: 1.08, inclina: 0, baixo: 0, pupila: 0.78, sobY: 1.1, sobInc: 0.1, sobArco: 0.5, sobAsym: 0 },
  triste: { abre: 0.62, inclina: 0.38, baixo: 0, pupila: 1.05, sobY: 0.35, sobInc: 0.8, sobArco: -0.05, sobAsym: 0 },
  feliz: { abre: 0.74, inclina: 0, baixo: 0.34, pupila: 1.05, sobY: 0.4, sobInc: 0, sobArco: 0.35, sobAsym: 0 },
  desconfiado: { abre: 0.4, inclina: -0.12, baixo: 0.14, pupila: 0.95, sobY: -0.1, sobInc: -0.45, sobArco: 0.1, sobAsym: 0.9 },
  focado: { abre: 0.66, inclina: -0.06, baixo: 0.04, pupila: 0.95, sobY: -0.12, sobInc: -0.25, sobArco: 0.1, sobAsym: 0 },
};
export type AlvoRosto = { expr: keyof typeof EXPR; olhar: [number, number] };
const MOLAS_ROSTO: Record<keyof Rosto, [number, number]> = {
  abre: [160, 17], inclina: [130, 15], baixo: [130, 15], px: [520, 38], py: [520, 38], pupila: [170, 18],
  sobY: [120, 10], sobInc: [120, 12], sobArco: [120, 12], sobAsym: [110, 12],
};
export function simularRosto(frames: number, fps: number, track: (t: number) => AlvoRosto): Rosto[] {
  const sub = 5, dt = 1 / (fps * sub);
  const ks = Object.keys(MOLAS_ROSTO) as (keyof Rosto)[];
  const ini = { ...EXPR.neutro, px: 0, py: 0 } as Rosto;
  const th: Record<string, number> = { ...ini }, w: Record<string, number> = Object.fromEntries(ks.map((k) => [k, 0]));
  const out: Rosto[] = [];
  for (let f = 0; f < frames; f++) {
    for (let s = 0; s < sub; s++) {
      const t = (f + s / sub) / fps;
      const g = track(t);
      // micro-movimento do olhar (sacadas pequenas, como olho de verdade)
      const jx = 0.07 * Math.sign(Math.sin(t * 2.3 + 0.4)) * (Math.sin(t * 0.7) > 0 ? 1 : -1);
      const alvo: Record<string, number> = { ...EXPR[g.expr], px: g.olhar[0] + jx, py: g.olhar[1] };
      for (const k of ks) {
        const [kk, cc] = MOLAS_ROSTO[k];
        const a = kk * (alvo[k] - th[k]) - cc * w[k];
        w[k] += a * dt; th[k] += w[k] * dt;
      }
    }
    out.push({ ...(th as Rosto) });
  }
  return out;
}

const PALP = `rgb(${(RIG.cabeca as any).cor_palpebra?.join(",") ?? "27,26,25"})`;
const SOBR = `rgb(${(RIG.cabeca as any).cor_sobrancelha?.join(",") ?? "78,59,47"})`;
const BROWS = ((RIG.cabeca as any).sobrancelhas ?? []) as { x0: number; x1: number; y0: number; y1: number; cx: number; cy: number }[];

/** desenha olhos e sobrancelhas em coordenadas da cabeça (mesma escala e rotação da imagem) */
const Olhos: React.FC<{ r: Rosto; pisca: number }> = ({ r, pisca }) => {
  const R = EYE_W / 2;
  const Re = R * 1.05;
  return (
    <>
      {EYES.map(([cx, cy], i) => {
        const lado = i === 0 ? -1 : 1; // −1 olho da esquerda da tela
        const ex = cx, ey = cy - 0.35 * R;
        const abre = Math.max(0, r.abre * (1 - pisca));
        const lidY = ey - Re + 2 * Re * (1 - Math.min(1.1, abre));
        const tilt = r.inclina * Re;
        const yOut = lidY + tilt, yIn = lidY - tilt * 0.4; // canto de fora / de dentro
        const xL = ex - Re - 4, xR = ex + Re + 4;
        const yL = lado < 0 ? yOut : yIn, yR = lado < 0 ? yIn : yOut;
        const lowY = ey + Re - 2 * Re * Math.max(0, r.baixo);
        const pr = 0.42 * R * r.pupila;
        const pxx = ex + r.px * 0.42 * Re, pyy = ey + 0.12 * Re + r.py * 0.3 * Re;
        const id = `olho${i}`;
        return (
          <g key={i}>
            <defs><clipPath id={id}><ellipse cx={ex} cy={ey} rx={Re} ry={Re * 0.98} /></clipPath></defs>
            <g clipPath={`url(#${id})`}>
              <ellipse cx={ex} cy={ey} rx={Re} ry={Re} fill="#FAF6EF" />
              <circle cx={pxx} cy={pyy} r={pr} fill="#1E1714" />
              <circle cx={pxx - pr * 0.35} cy={pyy - pr * 0.4} r={pr * 0.22} fill="#FFFFFF" opacity={0.9} />
              {/* pálpebra de cima (cor de pele) e de baixo */}
              <path d={`M ${xL} ${ey - Re - 6} L ${xR} ${ey - Re - 6} L ${xR} ${yR} Q ${ex} ${(yL + yR) / 2 - 2} ${xL} ${yL} Z`} fill={PELE} />
              <path d={`M ${xL} ${ey + Re + 6} L ${xR} ${ey + Re + 6} L ${xR} ${lowY + 3 + Re * r.baixo * 0.8} Q ${ex} ${lowY - Re * 1.3 * r.baixo} ${xL} ${lowY + 3 + Re * r.baixo * 0.8} Z`} fill={PELE} />
            </g>
            {/* traço da pálpebra, como no desenho original */}
            <path d={`M ${xL + 1} ${yL} Q ${ex} ${(yL + yR) / 2 - 2} ${xR - 1} ${yR}`} fill="none" stroke={PALP} strokeWidth={R * 0.2} strokeLinecap="round" />
          </g>
        );
      })}
      {BROWS.map((b, i) => {
        const lado = i === 0 ? -1 : 1;
        const bw = (b.x1 - b.x0) / 2;
        const sobe = (r.sobY + (lado > 0 ? r.sobAsym : -r.sobAsym * 0.3)) * R * 0.55;
        const cy = b.cy - sobe;
        const inc = r.sobInc * R * 0.45; // ponta de dentro
        const xIn = b.cx - lado * bw, xOut = b.cx + lado * bw;
        const yIn = cy - inc, yOut = cy + inc * 0.35;
        const arco = r.sobArco * R * 0.6;
        return (
          <path key={`s${i}`} d={`M ${xIn} ${yIn} Q ${b.cx} ${cy - arco - 4} ${xOut} ${yOut}`} fill="none" stroke={SOBR} strokeWidth={(b.y1 - b.y0) * 0.95} strokeLinecap="round" />
        );
      })}
    </>
  );
};

export type Fala = "neutro" | "fala" | "sorriso" | "o";
export const JoaoRig: React.FC<{ estado: Estado; fala: Fala; pisca: number; x: number; y: number; escala: number; rosto?: Rosto }> = ({ estado: e, fala, pisca, x, y, escala, rosto }) => {
  // origem = canto superior esquerdo do tronco, em px da peça; tudo é multiplicado por `escala`
  const S = escala;
  const hip: [number, number] = [TORSO.hip[0] * S, TORSO.hip[1] * S];
  const T = (p: [number, number]): [number, number] => {
    const d = rot([(p[0] - TORSO.hip[0]) * S, (p[1] - TORSO.hip[1]) * S], e.torso);
    return [hip[0] + d[0], hip[1] + d[1]];
  };
  const partes: { z: number; p: Parte }[] = [];
  const arms: [string, [number, number], number, number, string, string][] = [
    ["a", SHOULDER_A, e.sA, e.eA, "braco_a", "antebraco_a"],
    ["b", SHOULDER_B, e.sB, e.eB, "braco_b", "antebraco_b"],
  ];
  for (const [, sh, s, el, up, fo] of arms) {
    const shw = T(sh);
    const angS = s + e.torso;
    const elOff = rot([(ARM.elbow[0] - ARM.shoulder[0]) * ARM_SX * S, (ARM.elbow[1] - ARM.shoulder[1]) * ARM_SY * S], angS);
    const elw: [number, number] = [shw[0] + elOff[0], shw[1] + elOff[1]];
    partes.push({ z: 1, p: { src: IMG(up), w: ARM.w, h: ARM.h, piv: ARM.shoulder, at: shw, ang: angS, sc: ARM_SX * S, sy: ARM_SY * S } });
    partes.push({ z: 3.5, p: { src: IMG(fo), w: FORE.w, h: FORE.h, piv: FORE.pivot, at: elw, ang: angS + el, sc: ARM_SX * S, sy: ARM_SY * S } });
  }
  partes.push({ z: 2, p: { src: IMG("tronco"), w: TORSO.w, h: TORSO.h, piv: TORSO.hip, at: hip, ang: e.torso, sc: S } });
  const neck = T(NECK_ON_TORSO);
  const headAng = e.head + e.torso;
  partes.push({ z: 4, p: { src: IMG("cabeca_lisa"), w: HEAD.w, h: HEAD.h, piv: HEAD.neck, at: neck, ang: headAng, sc: S } });
  // boca e pálpebras viajam com a cabeça
  const headPt = (p: [number, number]): [number, number] => {
    const d = rot([(p[0] - HEAD.neck[0]) * S, (p[1] - HEAD.neck[1]) * S], headAng);
    return [neck[0] + d[0], neck[1] + d[1]];
  };
  if (fala !== "neutro") {
    const m = MOUTH[fala];
    const mp = headPt([m.x, m.y]);
    partes.push({ z: 5, p: { src: IMG(`boca_${fala}`), w: m.w, h: m.h, piv: [0, 0], at: mp, ang: headAng, sc: S * m.s } });
  }
  partes.push({ z: 6, p: { src: IMG("tronco_gola"), w: TORSO.w, h: TORSO.h, piv: TORSO.hip, at: hip, ang: e.torso, sc: S } });
  partes.sort((a, b) => a.z - b.z);
  const r = rosto ?? ({ ...EXPR.neutro, px: 0, py: 0 } as Rosto);
  const svgCabeca = (
    <svg key="rosto" viewBox={`0 0 ${HEAD.w} ${HEAD.h}`} style={{
      position: "absolute", left: neck[0] - HEAD.neck[0] * S, top: neck[1] - HEAD.neck[1] * S, width: HEAD.w * S, height: HEAD.h * S,
      transformOrigin: `${HEAD.neck[0] * S}px ${HEAD.neck[1] * S}px`, transform: `rotate(${headAng}deg)`, overflow: "visible",
    }}>
      <Olhos r={r} pisca={pisca} />
    </svg>
  );
  const atras = partes.filter((q) => q.z <= 4), frente = partes.filter((q) => q.z > 4);
  return (
    <div style={{ position: "absolute", left: x, top: y + e.bob * S, width: 0, height: 0 }}>
      {atras.map((q, i) => <Peca key={`a${i}`} p={q.p} />)}
      {svgCabeca}
      {frente.map((q, i) => <Peca key={`f${i}`} p={q.p} />)}
    </div>
  );
};

// ---------- teste: gestos + fala + piscadas ----------
const track = (t: number): Alvo => {
  const wave = Math.sin(2 * Math.PI * 2.9 * t);
  if (t < 0.8) return { sA: 6, eA: 6, sB: -6, eB: -6, head: 0, torso: 0 };
  if (t < 2.7) return { sA: 6, eA: 6, sB: -132, eB: -30 + 24 * wave, head: -4, torso: -2 };
  if (t < 4.3) return { sA: 64, eA: 22, sB: -8, eB: -8, head: 6, torso: 2.5 };
  return { sA: 30, eA: 62, sB: -30, eB: -62, head: -5, torso: 0 };
};
const falaEm = (t: number): Fala => {
  if (t < 0.4 || t > 5.6) return "neutro";
  const v = Math.sin(2 * Math.PI * 3.3 * t) + 0.6 * Math.sin(2 * Math.PI * 5.2 * t + 1);
  if (t > 4.4 && t < 5.2) return v > -0.4 ? "sorriso" : "fala";
  return v > 0.35 ? "fala" : v < -1.0 ? "o" : "neutro";
};
const piscaEm = (t: number): number => {
  for (const b of [1.5, 3.4, 5.0]) { const d = (t - b) * 30; if (d >= 0 && d < 5) return d < 1 ? 0.6 : 1; }
  return 0;
};

const ESC = 1.45;
const TOPO = 560;
export const JoaoTeste: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const est = React.useMemo(() => simular(durationInFrames, fps, track), [durationInFrames, fps]);
  const t = frame / fps;
  return (
    <div style={{ position: "absolute", inset: 0, background: "#EDECE6", overflow: "hidden" }}>
      <JoaoRig estado={est[Math.min(frame, est.length - 1)]} fala={falaEm(t)} pisca={piscaEm(t)} x={540 - TORSO.hip[0] * ESC} y={TOPO} escala={ESC} />
      {/* balcão: o boneco aparece do quadril para cima, como na referência */}
      <div style={{ position: "absolute", left: 0, right: 0, top: TOPO + TORSO.h * 0.9 * ESC, bottom: 0, background: "#1B3A6B" }}>
        <div style={{ height: 14, background: "#16181C", opacity: 0.35 }} />
      </div>
    </div>
  );
};

/** prancha de conferência: as expressões lado a lado */
export const JoaoExpressoes: React.FC = () => {
  const est = { sA: 7, eA: 8, sB: -7, eB: -8, head: 0, torso: 0, bob: 0 };
  const nomes = Object.keys(EXPR);
  const olhares: [number, number][] = [[0, 0], [0.6, -0.7], [0, 0], [-0.2, 0.5], [0, 0], [-0.7, 0], [-0.8, -0.4]];
  return (
    <div style={{ position: "absolute", inset: 0, background: "#EDECE6" }}>
      {nomes.map((n, i) => (
        <div key={n}>
          <JoaoRig estado={est} fala={n === "feliz" ? "sorriso" : n === "surpresa" ? "o" : "neutro"} pisca={0} x={(i % 4) * 270 + 10} y={(Math.floor(i / 4)) * 660 + 330} escala={0.75}
            rosto={{ ...EXPR[n], px: olhares[i][0], py: olhares[i][1] }} />
          <div style={{ position: "absolute", left: (i % 4) * 270, width: 260, top: Math.floor(i / 4) * 660 + 610, textAlign: "center", fontFamily: "monospace", fontSize: 26, color: "#1B3A6B" }}>{n}</div>
        </div>
      ))}
    </div>
  );
};
