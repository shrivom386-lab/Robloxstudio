// The reel program: renders a list of shots (shots.json) back to back. Each shot gets its own stage (scene, camera,
// post chain), built the first time one of its frames is requested. Everything is a pure function of the frame.
import * as THREE from "three";
import cast from "../../../data/cast.json";
import { castFile } from "../../schema/cast";
import { shotsFile, type ShotSpec } from "../../schema/shots";
import { evalClip, clips, type Pose } from "../anim/clips";
import { Avatar } from "../avatar/build";
import { EXPRESSIONS } from "../avatar/faces";
import { cameraSpeed, evalCamera } from "../camera/eval";
import { evalStep } from "../core/ease";
import { programs, type Engine, type Stage } from "../Engine";
import { applyLook, contactShadow, looks } from "../looks";
import { sets } from "../sets";
import { buildCrowd } from "../avatar/crowd";
import { vfx } from "../vfx";
import { hash01 } from "../core/rng";
import { makeCanvas } from "../tex/textures";
import type { Mouth } from "../avatar/faces";

// ---------------------------------------------------------------- held props (notebooks, slips, tests)
// Shown at chest height in front of the actor, upright toward the local +Z (so yaw 0 faces the camera). The actor's
// `propOffAt` local frame hides it again (when the shadow eats it).
const canvasTex = (c: HTMLCanvasElement) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const paper = (w: number, h: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void, glow = 0.14) => {
  const { canvas, ctx } = makeCanvas(w, h); draw(ctx, w, h);
  const t = canvasTex(canvas);
  return new THREE.MeshStandardMaterial({ map: t, roughness: 0.86, emissive: new THREE.Color("#ffffff"), emissiveMap: t, emissiveIntensity: glow });
};
const heldProp = (kind: string): THREE.Group => {
  const g = new THREE.Group();
  if (kind === "notebook") {
    const cover = paper(256, 336, (c, w, h) => {
      c.fillStyle = "#2f6fd6"; c.fillRect(0, 0, w, h);
      c.fillStyle = "#2459b3"; c.fillRect(0, 0, w, 20); c.fillRect(0, h - 20, w, 20);
      c.fillStyle = "#e8eef7"; for (let y = 20; y < h - 10; y += 24) { c.beginPath(); c.arc(15, y, 7, 0, 7); c.fill(); c.fillStyle = "#2459b3"; c.beginPath(); c.arc(15, y, 3, 0, 7); c.fill(); c.fillStyle = "#e8eef7"; }
      c.fillStyle = "#ffffff"; c.fillRect(48, 60, 178, 118);
      c.fillStyle = "#1c2b4a"; c.font = "bold 58px Arial"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("MATHS", 137, 96);
      c.fillStyle = "#2f6fd6"; c.font = "bold 27px Arial"; c.fillText("NOTEBOOK", 137, 148);
      c.strokeStyle = "#ffffff"; c.lineWidth = 7; c.lineCap = "round"; c.lineJoin = "round";
      c.beginPath(); c.moveTo(66, 222); c.lineTo(84, 240); c.lineTo(116, 200); c.stroke();
      c.fillStyle = "rgba(255,255,255,0.85)"; c.fillRect(134, 208, 78, 8); c.fillRect(134, 228, 56, 8);
      c.fillStyle = "#ffd23f"; c.font = "bold 24px Arial"; c.fillText("1 + 1 = 2", 137, 288);
    });
    const edge = new THREE.MeshStandardMaterial({ color: "#f4f1e6", roughness: 0.9 });
    g.add(new THREE.Mesh(new THREE.BoxGeometry(2.7, 3.5, 0.22), [edge, edge, edge, edge, cover, cover]));
    g.position.set(-0.35, 2.55, 1.36); g.rotation.set(-0.12, 0.1, -0.1);
  } else if (kind === "slip") {
    const face = paper(300, 170, (c, w, h) => {
      c.fillStyle = "#fff8ec"; c.fillRect(0, 0, w, h);
      c.strokeStyle = "#d6453a"; c.lineWidth = 6; c.strokeRect(5, 5, w - 10, h - 10);
      c.fillStyle = "#d6453a"; c.fillRect(8, 8, w - 16, 44);
      c.fillStyle = "#ffffff"; c.font = "bold 27px Arial"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("DETENTION SLIP", w / 2, 31);
      c.fillStyle = "rgba(80,80,100,0.5)"; c.fillRect(22, 66, 120, 6); c.fillRect(160, 66, 116, 6);
      c.fillStyle = "#b3261e"; c.font = "bold 30px Arial"; c.fillText("AFTER SCHOOL", w / 2, 102);
      c.fillStyle = "rgba(80,80,100,0.5)"; c.fillRect(30, 128, 98, 6); c.fillRect(146, 128, 124, 6);
      c.strokeStyle = "#b3261e"; c.lineWidth = 3; c.beginPath(); c.arc(252, 140, 20, 0, 7); c.stroke(); c.fillStyle = "#b3261e"; c.font = "bold 15px Arial"; c.fillText("NO!", 252, 141);
    });
    const edge = new THREE.MeshStandardMaterial({ color: "#f4efe2", roughness: 0.9 });
    g.add(new THREE.Mesh(new THREE.BoxGeometry(2.9, 1.65, 0.08), [edge, edge, edge, edge, face, face]));
    g.position.set(-0.25, 3.05, 1.36); g.rotation.set(-0.1, 0.08, -0.07);
  } else if (kind === "test") {
    const face = paper(310, 400, (c, w, h) => {
      c.fillStyle = "#fffdf6"; c.fillRect(0, 0, w, h);
      c.fillStyle = "#2c4c8c"; c.fillRect(0, 0, w, 58);
      c.fillStyle = "#ffffff"; c.font = "bold 34px Arial"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("SCIENCE TEST", w / 2, 31);
      c.fillStyle = "rgba(60,70,100,0.45)"; for (let y = 84; y < 372; y += 26) c.fillRect(24, y, y % 52 ? 150 : 186, 6);
      c.strokeStyle = "#d9312a"; c.lineWidth = 9; c.beginPath(); c.arc(228, 270, 62, 0, 7); c.stroke();
      c.fillStyle = "#d9312a"; c.font = "bold 150px Georgia, serif"; c.fillText("F", 228, 274);
      c.font = "bold 28px Arial"; c.fillText("SEE ME!", 150, 368);
      c.strokeStyle = "#d9312a"; c.lineWidth = 5; c.beginPath(); c.moveTo(60, 372); c.lineTo(240, 372); c.stroke();
    }, 0.16);
    const edge = new THREE.MeshStandardMaterial({ color: "#f4f1e8", roughness: 0.9 });
    g.add(new THREE.Mesh(new THREE.BoxGeometry(3.1, 4.0, 0.08), [edge, edge, edge, edge, face, face]));
    g.position.set(0.08, 2.3, 1.5); g.rotation.set(-0.08, 0.04, -0.05);
  }
  g.traverse((o) => { o.castShadow = true; });
  return g;
};

const STRIDE: Record<string, number> = { walk: 4.6, runLeaning: 6.5 }; // studs covered by one loop of the clip
const TALK: Mouth[] = ["bigD", "smallD", "o", "smallD"];                 // mouth shapes cycled while a word is spoken, 3 frames each

const SAMPLES = 8; // the reference smears into about 8 discrete ghost copies
const BLUR_DEG = 0.45, BLUR_MOVE = 0.35; // per-frame camera turn (deg) / travel (studs) above which a frame is blurred

type Built = { stage: Stage; spec: ShotSpec; start: number; update: (local: number) => void; seed: number };

const buildShot = (e: Engine, spec: ShotSpec, start: number, index: number, CAST: ReturnType<typeof castFile.parse>): Built => {
  const scene = new THREE.Scene();
  const camera = e.makeCamera(spec.camera.fov ?? 47);
  const look = { ...looks.get(spec.look), ...(spec.lookOverrides as object | undefined) } as ReturnType<typeof looks.get>;
  const focus = spec.actors[0] ? new THREE.Vector3(spec.actors[0].pos[0], 2, spec.actors[0].pos[1]) : new THREE.Vector3(0, 2, 0);
  applyLook(scene, look, spec.shadow ? new THREE.Vector3(...spec.shadow.focus) : focus, spec.shadow?.extent ?? 14);
  const setFx = sets.get(spec.set)(scene, spec.setParams ?? {}, index * 7919 + 13) ?? [];
  const actors = spec.actors.map((a) => {
    const def = CAST[a.character];
    if (!def) throw new Error(`shot ${spec.id}: unknown character "${a.character}". Known: ${Object.keys(CAST).join(", ")}`);
    for (const c of a.clips ?? []) clips.get(c.clip); // fail early on unknown clips
    for (const f of a.faces ?? []) if (!EXPRESSIONS[f.v]) throw new Error(`shot ${spec.id}: unknown expression "${f.v}"`);
    const av = new Avatar(def, a.faces?.[0]?.v ?? "neutralTalk");
    av.root.position.set(a.pos[0], 0, a.pos[1]);
    av.root.rotation.y = THREE.MathUtils.degToRad(a.yaw ?? 0);
    if (a.scale && a.scale !== 1) av.root.scale.setScalar(a.scale);
    scene.add(av.root);
    if (a.prop === "spear") {
      // a pole standing on the ground beside the hand, with a small square flag (the arm stays down in the reference)
      const hand = av.handAnchor("R"), g = new THREE.Group();
      const wood = new THREE.MeshStandardMaterial({ color: "#6a4a32", roughness: 0.8 });
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 9, 8), wood);
      pole.position.y = 2.5;
      const tip = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.9, 6), new THREE.MeshStandardMaterial({ color: "#2a2422", roughness: 0.5 }));
      tip.position.y = 7.45;
      const flag = new THREE.Mesh(new THREE.BoxGeometry(0.45, 1.2, 0.05), new THREE.MeshStandardMaterial({ color: a.propColor ?? "#c8201c", roughness: 0.8 }));
      flag.position.set(-0.38, 5.4, 0); // small narrow flag below the tip, as on f01779
      g.add(pole, tip, flag);
      g.position.set(-0.05, 0, 0.66); // measured on f01779: the pole stands 1.55 studs from the body centre, in front of the arm
      g.traverse((o) => { o.castShadow = true; });
      hand.add(g);
    }
    let propG: THREE.Group | null = null;
    if (a.prop && a.prop !== "spear") { propG = heldProp(a.prop); av.root.add(propG); }
    const blob = contactShadow(3.4, a.contactShadow ?? 0.7);
    blob.position.set(a.pos[0], 0.02, a.pos[1]);
    if (a.scale && a.scale !== 1) blob.scale.setScalar(a.scale);
    scene.add(blob);
    // where the actor is at local frame f, and how far they have travelled by then
    const path = a.path && a.path.length > 1 ? a.path : null;
    const at = (f: number): [number, number, number, number] => {   // x, z, distance so far, heading (radians)
      if (!path) return [a.pos[0], a.pos[1], 0, THREE.MathUtils.degToRad(a.yaw ?? 0)];
      let dist = 0, x = path[0].pos[0], z = path[0].pos[1], head = THREE.MathUtils.degToRad(a.yaw ?? 0);
      for (let i = 1; i < path.length; i++) {
        const p = path[i - 1], q = path[i], dx = q.pos[0] - p.pos[0], dz = q.pos[1] - p.pos[1], len = Math.hypot(dx, dz);
        const u = q.f === p.f ? 1 : Math.min(1, Math.max(0, (f - p.f) / (q.f - p.f)));
        if (len > 0.001 && (u > 0 || i === 1)) head = Math.atan2(dx, dz);
        x = p.pos[0] + dx * u; z = p.pos[1] + dz * u; dist += len * u;
        if (u < 1) break;
      }
      return [x, z, dist, a.yaw !== undefined ? THREE.MathUtils.degToRad(a.yaw) : head];
    };
    return { av, a, at, blob, path, propG };
  });
  const seed = index * 7919 + 13;
  const fx = (spec.vfx ?? []).map((v, k) => {
    const built = vfx.get(v.type)(v as Record<string, any>, seed + k * 101);
    scene.add(built.object);
    const q = v as Record<string, any>;   // "follow": index of the actor this effect travels with, "lag": frames it trails behind
    return { ...built, follow: typeof q.follow === "number" ? (q.follow as number) : -1, lag: (q.lag as number) ?? 0 };
  });
  const crowds = (spec.crowds ?? []).map((c, k) => {
    const built = buildCrowd({ ...c, seed: c.seed ?? seed + k });
    scene.add(built.object);
    return built;
  });
  const update = (local: number) => {
    actors.forEach(({ av, a, at, blob, path, propG }, ai) => {
      const [x, z, dist, heading] = at(local);
      av.root.position.set(x, 0, z); av.root.rotation.y = heading; blob.position.set(x, 0.02, z);
      if (propG) propG.visible = a.propOffAt === undefined || local < a.propOffAt;
      const pose: Pose = {};
      for (const c of [...(a.clips ?? [])].sort((p, q) => p.at - q.at)) if (local >= c.at) {
        // a walker's steps follow the ground: the loop advances with the distance covered, not with time
        const t = path && STRIDE[c.clip] ? (dist / STRIDE[c.clip]) * (clips.get(c.clip).period ?? 20) : local - c.at;
        Object.assign(pose, evalClip(c.clip, t));
      }
      const k = Math.ceil(local);                                   // faces change on whole frames
      const word = (a.talk ?? []).find(([f0, f1]) => k >= f0 && k < f1);
      const mouth = word ? TALK[(Math.floor((k - word[0]) / 3) + (word[1] - word[0] > 9 ? 0 : 1)) % TALK.length] : undefined;
      if (word && k - word[0] < 3) pose.headPitch = (pose.headPitch ?? 0) + 4;   // a small nod on each word
      const period = 78 + Math.floor(hash01(ai * 17 + 3, seed) * 44), off = Math.floor(hash01(ai * 29 + 11, seed) * period);
      const blink = a.blink !== false && ((k + off) % period) < 3;
      av.setPose(pose);
      av.setExpression(a.faces?.length ? evalStep(a.faces, k) : "neutralTalk", mouth || blink || a.look ? { mouth, blink, look: a.look } : undefined);
    });
    evalCamera(camera, spec.camera, local, seed);
    for (const c of crowds) c.update(local);
    for (const v of fx) {
      if (v.follow >= 0 && actors[v.follow]) {
        const who = actors[v.follow], [x, z] = who.at(local - v.lag);
        v.object.position.set(x - who.a.pos[0], 0, z - who.a.pos[1]);
      }
      v.update(local, camera);
    }
    for (const v of setFx) v.update(local, camera);
  };
  return { stage: { scene, camera, post: look.post }, spec, start, update, seed };
};

programs.add("reel", (e, props) => {
  const file = shotsFile.parse(props);
  const CAST = castFile.parse(file.cast ?? cast); // a video brings its own characters; data/cast.json is only the fallback
  const starts: number[] = [];
  let total = 0;
  for (const s of file.shots) { starts.push(total); total += s.frames; }
  const built = new Map<number, Built>();
  // a time t in (n-1, n] belongs to whole frame n, so sub-frame samples never cross a cut
  const at = (t: number) => {
    const n = Math.min(total - 1, Math.max(0, Math.ceil(t)));
    let i = starts.length - 1;
    while (i > 0 && starts[i] > n) i--;
    let b = built.get(i);
    if (!b) {
      // keep at most two shots alive (the one being drawn and its neighbour); a 100-shot video would otherwise exhaust the GPU
      for (const [k, old] of built) if (built.size >= 2 && k !== i) { e.release(old.stage); built.delete(k); }
      built.set(i, (b = buildShot(e, file.shots[i], starts[i], i, CAST)));
    }
    return b;
  };
  return {
    update: (t) => {
      const b = at(t);
      b.update(t - b.start + (b.spec.startAt ?? 0));
      e.setStage(b.stage);
    },
    samples: (frame) => {
      const b = at(frame), mb = b.spec.motionBlur ?? "auto", local = frame - b.start + (b.spec.startAt ?? 0);
      if (mb === "off") return 1;
      if (Array.isArray(mb)) return mb.some(([a, z]) => local >= a && local <= z) ? SAMPLES : 1;
      const sp = cameraSpeed(b.stage.camera, b.spec.camera, local, b.seed);
      return sp.deg > BLUR_DEG || sp.move > BLUR_MOVE ? SAMPLES : 1;
    },
  };
});
