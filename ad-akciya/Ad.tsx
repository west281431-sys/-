import React from "react";
import { AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate, spring, Easing } from "remotion";
import { ReelBase, ReelCfg, Title, Script, Flash, Chevrons, FPS, s, useLife, Fit } from "./core";

export const AD_DUR = 17.4;
const GOLD = "#E9C47E";
const o = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// smooth full-screen cutaway (voice keeps playing underneath)
const Cut: React.FC<{ from: number; to: number; src: string; start?: number; zoom?: [number, number] }> = ({ from, to, src, start = 0, zoom = [1.06, 1.14] }) => (
  <Sequence from={s(from)} durationInFrames={s(to - from)}>
    <CutIn dur={to - from} src={src} start={start} zoom={zoom} />
  </Sequence>
);
const CutIn: React.FC<{ dur: number; src: string; start: number; zoom: [number, number] }> = ({ dur, src, start, zoom }) => {
  const t = useCurrentFrame() / FPS;
  const pin = interpolate(t, [0, 0.22], [0, 1], { ...o, easing: Easing.out(Easing.cubic) });
  const pout = interpolate(t, [dur - 0.2, dur], [0, 1], { ...o, easing: Easing.in(Easing.cubic) });
  const z = interpolate(t, [0, dur], zoom, o);
  return (
    <AbsoluteFill style={{ opacity: pin * (1 - pout), filter: `blur(${(1 - pin) * 12 + pout * 10}px)`, transform: `scale(${z})` }}>
      <OffthreadVideo src={staticFile(src)} startFrom={s(start)} muted />
    </AbsoluteFill>
  );
};

// blueprint drawing turns into the real kitchen (3D visualisation)
const Blueprint: React.FC<{ from: number; to: number }> = ({ from, to }) => {
  const { pin, pout, visible, t } = useLife(from, to, 0.2, 0.2);
  if (!visible) return null;
  const lt = t - from;
  const wipe = interpolate(lt, [0.55, 1.35], [0, 100], { ...o, easing: Easing.inOut(Easing.cubic) });
  const z = 1.04 + lt * 0.03;
  return (
    <AbsoluteFill style={{ opacity: pin * (1 - pout) }}>
      <AbsoluteFill style={{ transform: `scale(${z})` }}><Img src={staticFile("media/kblue.jpg")} style={{ width: 1080, height: 1920 }} /></AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${z})`, clipPath: `inset(0 ${100 - wipe}% 0 0)` }}><Img src={staticFile("media/kphoto.jpg")} style={{ width: 1080, height: 1920 }} /></AbsoluteFill>
      {wipe > 0 && wipe < 100 && <div style={{ position: "absolute", top: 0, bottom: 0, left: `${wipe}%`, width: 6, background: GOLD, boxShadow: `0 0 30px ${GOLD}, 0 0 80px ${GOLD}` }} />}
      <div style={{ position: "absolute", left: 60, top: 430, fontFamily: "Mont", fontWeight: 700, fontSize: 30, letterSpacing: 4, color: GOLD,
        opacity: interpolate(lt, [0.1, 0.3, 0.6, 0.8], [0, 1, 1, 0], o) }}>3D-ВИЗУАЛИЗАЦИЯ</div>
    </AbsoluteFill>
  );
};

// gift label that pops in
const Gift: React.FC<{ from: number; to: number; text: string; y: number; size?: number }> = ({ from, to, text, y, size = 84 }) => {
  const f = useCurrentFrame();
  const { pout, visible } = useLife(from, to, 0.2, 0.2);
  if (!visible) return null;
  const p = spring({ frame: f - s(from), fps: FPS, config: { damping: 11, stiffness: 170, mass: 0.6 } });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center", opacity: 1 - pout }}>
      <div style={{ transform: `scale(${p}) rotate(${(1 - p) * -8 - 3}deg)`, background: GOLD, color: "#1a1406", padding: "18px 40px 22px", borderRadius: 22,
        fontFamily: "Head", fontWeight: 700, fontSize: size, textTransform: "uppercase", boxShadow: "0 20px 50px rgba(0,0,0,.45), 0 0 40px rgba(233,196,126,.5)", whiteSpace: "nowrap" }}>{text}</div>
    </div>
  );
};

// calendar card "10 желтоқсанға дейін"
const DateCard: React.FC<{ from: number; to: number; y: number }> = ({ from, to, y }) => {
  const f = useCurrentFrame();
  const { pout, visible } = useLife(from, to, 0.2, 0.25);
  if (!visible) return null;
  const p = spring({ frame: f - s(from), fps: FPS, config: { damping: 13, stiffness: 160, mass: 0.7 } });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center", opacity: (1 - pout) * Math.min(1, p * 1.4) }}>
      <div style={{ display: "flex", alignItems: "center", gap: 26, transform: `perspective(900px) rotateX(${(1 - p) * 60}deg) scale(${0.8 + 0.2 * p})`,
        background: "rgba(16,14,11,.82)", border: `3px solid ${GOLD}`, borderRadius: 28, padding: "18px 34px", backdropFilter: "blur(10px)", boxShadow: "0 24px 60px rgba(0,0,0,.45)" }}>
        <div style={{ width: 150, borderRadius: 18, overflow: "hidden", textAlign: "center", background: "#fff" }}>
          <div style={{ background: "#C8402F", color: "#fff", fontFamily: "Mont", fontWeight: 700, fontSize: 17, padding: "7px 0" }}>ЖЕЛТОҚСАН</div>
          <div style={{ fontFamily: "Head", fontWeight: 700, fontSize: 86, color: "#1E1B17", lineHeight: 1.05 }}>10</div>
        </div>
        <div style={{ fontFamily: "Head", fontWeight: 700, fontSize: 72, color: "#fff", textTransform: "uppercase", lineHeight: 1 }}>
          дейін<br /><span style={{ color: GOLD, fontSize: 46 }}>акция</span></div>
      </div>
    </div>
  );
};

// big "ТЕГІН" stamp
const Stamp: React.FC<{ from: number; to: number; y: number }> = ({ from, to, y }) => {
  const f = useCurrentFrame();
  const { pout, visible } = useLife(from, to, 0.1, 0.2);
  if (!visible) return null;
  const p = spring({ frame: f - s(from), fps: FPS, config: { damping: 8, stiffness: 260, mass: 0.6 } });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y, display: "flex", justifyContent: "center", opacity: 1 - pout }}>
      <div style={{ transform: `scale(${interpolate(p, [0, 1], [2.4, 1])}) rotate(-6deg)`, opacity: Math.min(1, p * 2), border: `10px solid ${GOLD}`, borderRadius: 30,
        padding: "6px 46px 12px", fontFamily: "Head", fontWeight: 700, fontSize: 200, color: GOLD, lineHeight: 1, textShadow: "0 8px 40px rgba(0,0,0,.6)",
        background: "rgba(16,14,11,.55)", backdropFilter: "blur(6px)" }}>ТЕГІН</div>
    </div>
  );
};

// final card
const End: React.FC<{ from: number; to: number }> = ({ from, to }) => {
  const f = useCurrentFrame();
  const { pin, visible, t } = useLife(from, to, 0.35, 0.01);
  if (!visible) return null;
  const sp = (d: number) => spring({ frame: f - s(from + d), fps: FPS, config: { damping: 12, stiffness: 150, mass: 0.6 } });
  const a = sp(0.05), b = sp(0.3), c = sp(0.55), d = sp(0.8), e = sp(1.0);
  const pulse = 1 + Math.sin((t - from) * 7) * 0.025;
  const row = (p: number): React.CSSProperties => ({ opacity: Math.min(1, p * 1.3), transform: `translateY(${(1 - p) * 40}px)` });
  return (
    <AbsoluteFill style={{ opacity: pin }}>
      <AbsoluteFill style={{ backdropFilter: "blur(24px)", background: "radial-gradient(circle at 50% 35%, rgba(40,33,22,.82), rgba(8,7,6,.95))" }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 300, textAlign: "center", ...row(a) }}><Img src={staticFile("logo-full-light.png")} style={{ height: 230 }} /></div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 600, ...row(b) }}>
        <Fit maxW={940}><span style={{ fontFamily: "Head", fontWeight: 700, fontSize: 96, color: "#fff", textTransform: "uppercase" }}>10 желтоқсанға дейін</span></Fit></div>
      <div style={{ position: "absolute", left: 70, right: 70, top: 740, display: "flex", flexDirection: "column", gap: 18, ...row(c) }}>
        {["🎁 Ас үй жиһазы — тегін", "🎁 3D-дизайн — сыйлыққа"].map((x) => (
          <div key={x} style={{ background: "rgba(255,255,255,.08)", border: "2px solid rgba(233,196,126,.6)", borderRadius: 22, padding: "20px 30px", fontFamily: "Mont", fontWeight: 700, fontSize: 50, color: "#fff" }}>{x}</div>))}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1040, textAlign: "center", fontFamily: "Mont", fontWeight: 600, fontSize: 40, color: "rgba(255,255,255,.8)", ...row(d) }}>
        Толық жөндеу · 1 м² — <b style={{ color: GOLD }}>140 000 ₸</b>-ден<br /><span style={{ fontSize: 34, color: "rgba(255,255,255,.6)" }}>Тек 2–3 жобаға</span></div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1210, display: "flex", justifyContent: "center", ...row(e) }}>
        <div style={{ transform: `scale(${pulse})`, background: "#1FAF5A", color: "#fff", borderRadius: 999, padding: "26px 56px", fontFamily: "Mont", fontWeight: 700, fontSize: 52,
          boxShadow: "0 0 50px rgba(31,175,90,.55)" }}>WhatsApp-қа жазыңыз</div>
      </div>
      <Chevrons from={from + 1.2} to={to} y={1380} />
    </AbsoluteFill>
  );
};

const cfg: ReelCfg = {
  src: "media/speaker.mp4",
  speechEnd: 10.3,
  subTop: 1440,
  zoomOrigin: "540px 760px",
  punch: [1.7, 4.86, 9.2],
  words: [
    ["|*10", 0.0], ["желтоқсанға", 1.04], ["дейін,", 1.72], ["|толық", 2.54], ["жөндеу", 2.88], ["|жұмыстарын", 3.18], ["|беретін", 3.68], ["болсаңыздар,", 3.98],
    ["|«Арт", 4.86], ["Модерн»", 5.06], ["|компаниясынан", 5.42], ["|*ас", 6.3], ["үй", 6.5], ["|жиһазымен", 6.72], ["|*3D-дизайн", 7.58], ["|визуализацияны", 8.32], ["|*тегін", 9.2], ["береміз!", 9.6],
  ],
  sfx: [
    [0.0, "boom", 0.3], [0.05, "whoosh", 0.22], [0.35, "pop", 0.22], [1.7, "cin1", 0.24], [1.75, "pop", 0.2],
    [2.54, "whoosh", 0.18], [4.86, "cin2", 0.22], [6.3, "whoosh", 0.22], [6.45, "pop", 0.24], [7.58, "glitch", 0.16],
    [8.2, "whoosh", 0.22], [8.4, "ding", 0.18], [8.6, "pop", 0.22], [9.2, "boom", 0.34], [9.22, "thud", 0.26],
    [10.6, "cin3", 0.24], [10.75, "pop", 0.2], [12.3, "tick", 0.2], [13.5, "whoosh", 0.2], [14.9, "cin1", 0.26],
    [15.0, "pop", 0.2], [15.3, "pop", 0.2], [15.55, "pop", 0.2], [15.8, "click", 0.24], [16.0, "ding", 0.22],
  ],
};

export const Ad: React.FC = () => (
  <ReelBase cfg={cfg}>
    <Audio src={staticFile("sfx/music.wav")} volume={(fr) => interpolate(fr / FPS, [0, 0.4, 10.1, 10.6, 16.6, 17.4], [0.3, 0.13, 0.13, 0.32, 0.32, 0], o)} />

    {/* cutaways over the speaker (voice continues) */}
    <Cut from={0} to={1.7} src="media/k2.mp4" zoom={[1.18, 1.06]} />
    <Cut from={6.3} to={7.55} src="media/k1.mp4" />
    <Blueprint from={7.55} to={9.15} />
    <Cut from={10.6} to={13.5} src="media/k2.mp4" zoom={[1.04, 1.12]} />
    <Cut from={13.5} to={15.1} src="media/k1.mp4" start={1.2} zoom={[1.1, 1.18]} />

    {/* hook */}
    <Title from={0.05} to={1.7} text="Ас үй жиһазы" p={1} top={440} size={150} />
    <Gift from={0.35} to={1.7} text="Тегін 🎁" y={610} size={150} />
    <Flash at={1.7} dur={0.22} />

    {/* speaker part: graphics stay below the face */}
    <DateCard from={1.75} to={4.75} y={1000} />
    <Title from={2.54} to={4.75} text="Толық жөндеу" p={3} top={1210} size={120} />
    <Title from={4.86} to={6.25} text="Art Modern" p={7} top={1030} size={170} />
    <Gift from={6.45} to={7.55} text="🎁 Ас үй жиһазы" y={1080} />
    <Gift from={8.4} to={9.15} text="🎁 3D-дизайн" y={1080} />
    <Stamp from={9.2} to={10.6} y={1000} />
    <Flash at={10.6} dur={0.2} />

    {/* kitchen b-roll */}
    <Title from={10.7} to={13.45} text="Тек 2–3 жобаға" p={1} top={460} size={140} />
    <Script from={11.2} to={13.45} text="орын шектеулі" p={1} top={600} kz />
    <Title from={13.55} to={15.0} text="10 желтоқсанға дейін" p={3} top={460} size={120} />

    <Flash at={14.9} dur={0.3} color={GOLD} />
    <End from={14.9} to={AD_DUR} />
  </ReelBase>
);
