// Story sets added for shadow-lunch-hi: a kid's bedroom, a school hallway, a zoo gate and the Moon's surface.
// All geometry is built from boxes, cylinders, spheres and canvas textures; sets are pure static scenery (y = 0 is the ground).
import * as THREE from "three";
import { rng } from "../core/rng";
import { makeCanvas, noiseCanvas, toTexture } from "../tex/textures";

const d2r = Math.PI / 180;
const std = (color: string, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.86, metalness: 0, ...o });

const box = (parent: THREE.Object3D, w: number, h: number, d: number, mat: THREE.Material, x: number, y: number, z: number, ry = 0, cast = true) => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z); m.rotation.y = ry * d2r; m.castShadow = cast; m.receiveShadow = true;
  parent.add(m);
  return m;
};
const cyl = (parent: THREE.Object3D, rt: number, rb: number, h: number, mat: THREE.Material, x: number, y: number, z: number, seg = 20) => {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat);
  m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
};
const ball = (parent: THREE.Object3D, r: number, mat: THREE.Material, x: number, y: number, z: number, detail = 1, sy = 1) => {
  const m = new THREE.Mesh(new THREE.IcosahedronGeometry(r, detail), mat);
  m.position.set(x, y, z); m.scale.y = sy; m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
};

const drawCanvas = (w: number, h: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void) => {
  const { canvas, ctx } = makeCanvas(w, h);
  draw(ctx, w, h);
  return canvas;
};
const texOf = (canvas: HTMLCanvasElement, repeat: [number, number] = [1, 1]) => toTexture(canvas, repeat);

const plankCanvas = (seed: number, base: string, dark: string, light: string) => {
  const S = 512, rows = 8, rh = S / rows, { canvas, ctx } = makeCanvas(S, S), r = rng(seed);
  const a = new THREE.Color(dark), b = new THREE.Color(light), c = new THREE.Color();
  ctx.fillStyle = base; ctx.fillRect(0, 0, S, S);
  for (let row = 0; row < rows; row++) {
    const off = Math.floor(r() * S);
    ctx.fillStyle = "#" + c.copy(a).lerp(b, 0.25 + r() * 0.5).getHexString();
    ctx.fillRect(0, row * rh, S, rh - 2);
    ctx.fillStyle = "rgba(60,36,18,0.55)"; ctx.fillRect(0, row * rh + rh - 2, S, 2);
    for (let k = 0; k < 2; k++) { const x = (off + k * (S / 2)) % S; ctx.fillStyle = "rgba(60,36,18,0.5)"; ctx.fillRect(x, row * rh, 3, rh); }
    for (let k = 0; k < 6; k++) { ctx.strokeStyle = `rgba(80,50,25,${0.08 + r() * 0.12})`; ctx.lineWidth = 1 + r() * 2; ctx.beginPath(); const y = row * rh + 4 + r() * (rh - 8); ctx.moveTo(0, y); ctx.bezierCurveTo(S * 0.3, y + (r() - 0.5) * 8, S * 0.6, y + (r() - 0.5) * 8, S, y + (r() - 0.5) * 4); ctx.stroke(); }
  }
  return canvas;
};

// ======================================================================================= BEDROOM
export const buildBedroom = (scene: THREE.Scene, _p: Record<string, unknown> = {}) => {
  const W = 30, D = 22, H = 12, zBack = -D / 2;
  const root = new THREE.Group(); scene.add(root);

  // floor: warm wooden planks
  const floorTex = texOf(plankCanvas(11, "#b98d62", "#8f6238", "#d8ab78"), [W / 7, D / 7]);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(W + 8, D + 10), std("#ffffff", { map: floorTex, roughness: 0.7 }));
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, D / 2 - 2); floor.receiveShadow = true; scene.add(floor);

  // ceiling with an emissive fill (stands in for bounce light) and a pendant lamp
  const ceilMat = std("#f4eee4", { emissive: new THREE.Color("#f0e6d6"), emissiveIntensity: 0.32 });
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(W + 8, D + 10), ceilMat);
  ceil.rotation.x = Math.PI / 2; ceil.position.set(0, H, D / 2 - 2); scene.add(ceil);
  cyl(root, 0.05, 0.05, 1.4, std("#5a4636"), 0.5, H - 0.7, -2.5);
  const shade = new THREE.Mesh(new THREE.ConeGeometry(1.25, 1.1, 24, 1, true), std("#ffe2b0", { emissive: new THREE.Color("#ffe0a8"), emissiveIntensity: 0.65, side: THREE.DoubleSide }));
  shade.position.set(0.5, H - 1.8, -2.5); root.add(shade);
  const glow = new THREE.PointLight("#ffd9a0", 14, 26, 2); glow.position.set(0.5, H - 2.1, -2.5); root.add(glow);

  // back wall: warm striped wallpaper with a wainscot and baseboard
  const wallBase = drawCanvas(128, 128, (g, w, h) => {
    g.fillStyle = "#ecdcc6"; g.fillRect(0, 0, w, h);
    g.fillStyle = "rgba(210,186,156,0.55)"; for (let x = 0; x < w; x += 32) g.fillRect(x, 0, 14, h);
    g.fillStyle = "rgba(255,255,255,0.35)"; for (let y = 10; y < h; y += 32) for (let x = 24; x < w; x += 32) { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); }
  });
  box(root, W, H, 0.6, std("#ffffff", { map: texOf(wallBase, [W / 6, H / 6]) }), 0, H / 2, zBack, 0, false);
  box(root, W, 3.2, 0.22, std("#c7a98a", { roughness: 0.75 }), 0, 1.6, zBack + 0.38, 0, false);
  box(root, W, 0.28, 0.32, std("#f8f3ea"), 0, 3.3, zBack + 0.42, 0, false);
  box(root, W, 0.32, 0.3, std("#f8f3ea"), 0, 0.16, zBack + 0.42, 0, false);
  // side walls
  box(root, 0.6, H, D + 6, std("#e6d6c0"), -W / 2, H / 2, 1, 0, false);
  box(root, 0.6, H, D + 6, std("#e6d6c0"), W / 2, H / 2, 1, 0, false);

  // window on the back wall (right of centre): bright morning sky, frame, curtains
  const skyG = drawCanvas(64, 96, (g, w, h) => {
    const grd = g.createLinearGradient(0, 0, 0, h); grd.addColorStop(0, "#6fb0ee"); grd.addColorStop(0.55, "#bfe2fb"); grd.addColorStop(0.8, "#e8f4ff"); grd.addColorStop(0.81, "#bcd7a4"); grd.addColorStop(1, "#8fbf74"); g.fillStyle = grd; g.fillRect(0, 0, w, h);
    g.fillStyle = "rgba(255,255,255,0.85)"; g.beginPath(); g.ellipse(18, 30, 14, 6, 0, 0, 7); g.ellipse(36, 24, 12, 5, 0, 0, 7); g.fill();
    g.fillStyle = "#7a9c5c"; g.beginPath(); g.arc(50, 78, 18, 0, 7); g.fill();
  });
  const wx = 7.6, wy = 7.2, ww = 5.6, wh = 5.0;
  box(root, ww + 0.7, wh + 0.7, 0.3, std("#fbf7f0"), wx, wy, zBack + 0.62, 0, false);
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), new THREE.MeshBasicMaterial({ map: texOf(skyG), fog: false }));
  pane.position.set(wx, wy, zBack + 0.79); root.add(pane);
  box(root, 0.2, wh, 0.16, std("#fbf7f0"), wx, wy, zBack + 0.82, 0, false);
  box(root, ww, 0.2, 0.16, std("#fbf7f0"), wx, wy, zBack + 0.82, 0, false);
  box(root, ww + 1.1, 0.26, 0.6, std("#fbf7f0"), wx, wy - wh / 2 - 0.42, zBack + 0.86, 0, false);
  for (const s of [-1, 1]) {
    box(root, 1.1, wh + 1.4, 0.22, std(s < 0 ? "#e98f74" : "#e98f74", { roughness: 0.9 }), wx + s * (ww / 2 + 0.95), wy + 0.1, zBack + 0.9, 0, false);
    box(root, 0.36, wh + 1.4, 0.26, std("#f3b39c"), wx + s * (ww / 2 + 0.55), wy + 0.1, zBack + 0.92, 0, false);
  }
  box(root, ww + 3.6, 0.22, 0.26, std("#8a6a4c"), wx, wy + wh / 2 + 0.85, zBack + 0.95, 0, false);

  // posters on the back wall (left of the window)
  const poster = (x: number, y: number, w: number, h: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void) => {
    box(root, w + 0.24, h + 0.24, 0.1, std("#fbf7f0"), x, y, zBack + 0.64, 0, false);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), std("#ffffff", { map: texOf(drawCanvas(128, 170, draw)), roughness: 0.95 }));
    m.position.set(x, y, zBack + 0.7); root.add(m);
  };
  poster(-1.9, 8.5, 2.3, 3.0, (g, w, h) => { // star poster
    g.fillStyle = "#2c4c8c"; g.fillRect(0, 0, w, h); g.fillStyle = "#ffd23f";
    g.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? 26 : 58; g.lineTo(w / 2 + Math.cos(a) * r, h * 0.42 + Math.sin(a) * r); } g.closePath(); g.fill();
    g.fillStyle = "#ffffff"; g.font = "bold 22px Arial"; g.textAlign = "center"; g.fillText("STAR", w / 2, h - 26);
  });
  poster(1.4, 8.5, 2.3, 3.0, (g, w, h) => { // rocket poster
    g.fillStyle = "#f6f1e7"; g.fillRect(0, 0, w, h); g.fillStyle = "#e2573f";
    g.beginPath(); g.moveTo(w / 2, 22); g.lineTo(w / 2 + 28, 116); g.lineTo(w / 2 - 28, 116); g.closePath(); g.fill();
    g.fillStyle = "#2c4c8c"; g.beginPath(); g.arc(w / 2, 74, 13, 0, 7); g.fill();
    g.fillStyle = "#f2b338"; g.beginPath(); g.moveTo(w / 2 - 16, 116); g.lineTo(w / 2, 152); g.lineTo(w / 2 + 16, 116); g.closePath(); g.fill();
    g.fillStyle = "#2c4c8c"; g.fillRect(18, 128, w - 36, 8);
  });

  // bed along the left wall, head against the back wall
  const wood = std("#8f6a4a", { roughness: 0.75 });
  box(root, 5.8, 3.6, 0.5, wood, -9.4, 1.8, zBack + 0.6);
  box(root, 5.8, 1.0, 8.6, wood, -9.4, 0.5, -6.0);
  box(root, 5.5, 0.65, 8.2, std("#f7f2e8", { roughness: 0.95 }), -9.4, 1.32, -6.0);
  box(root, 5.56, 0.3, 5.6, std("#3f9bb0", { roughness: 0.95 }), -9.4, 1.72, -4.8);
  box(root, 5.6, 0.14, 0.5, std("#8ed6df", { roughness: 0.95 }), -9.4, 1.86, -2.05);
  box(root, 2.7, 0.5, 1.5, std("#ffffff", { roughness: 0.95 }), -9.4, 1.9, -9.3);

  // nightstand + lamp beside the bed
  box(root, 2.2, 2.1, 2.0, wood, -5.7, 1.05, -9.6);
  box(root, 1.7, 0.16, 1.7, std("#c8a074"), -5.7, 2.16, -9.6);
  box(root, 0.18, 0.18, 0.18, std("#f2d16b", { metalness: 0.4, roughness: 0.4 }), -5.7, 1.3, -8.58);
  cyl(root, 0.32, 0.46, 0.4, std("#e8d8b8"), -5.7, 2.34, -9.7);
  cyl(root, 0.08, 0.08, 1.1, std("#d9c6a0"), -5.7, 2.95, -9.7);
  const nlShade = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.8, 0.9, 24, 1, true), std("#ffe6b4", { emissive: new THREE.Color("#ffd995"), emissiveIntensity: 0.8, side: THREE.DoubleSide }));
  nlShade.position.set(-5.7, 3.75, -9.7); root.add(nlShade);
  const nl = new THREE.PointLight("#ffd28a", 9, 12, 2); nl.position.set(-5.7, 3.6, -9.2); root.add(nl);

  // desk against the back wall on the right
  const deskWood = std("#b98a58", { roughness: 0.65 });
  box(root, 6.2, 0.32, 2.7, deskWood, 7.2, 3.0, -8.9);
  for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const) box(root, 0.42, 3.0, 0.42, wood, 7.2 + dx * 2.7, 1.5, -8.9 + dz * 1.05);
  box(root, 2.4, 0.9, 2.2, deskWood, 8.7, 2.55, -8.9); // drawer block
  box(root, 0.9, 0.2, 0.2, std("#f2d16b", { metalness: 0.4, roughness: 0.4 }), 8.7, 2.6, -7.72, 0, false);
  // desk lamp + books + cup
  cyl(root, 0.5, 0.62, 0.22, std("#2f4a6b"), 5.2, 3.27, -9.4);
  cyl(root, 0.07, 0.07, 1.5, std("#2f4a6b"), 5.2, 4.05, -9.4);
  const dShade = new THREE.Mesh(new THREE.ConeGeometry(0.72, 0.8, 20, 1, true), std("#ffd98a", { emissive: new THREE.Color("#ffd27a"), emissiveIntensity: 0.55, side: THREE.DoubleSide }));
  dShade.position.set(5.2, 4.9, -9.0); dShade.rotation.x = 0.5; dShade.castShadow = true; root.add(dShade);
  const stack = [["#e2573f", 1.9, 0.34], ["#2f6fd6", 1.7, 0.3], ["#f2b338", 1.6, 0.28]] as const;
  let sy = 3.16; for (const [c, w, h] of stack) { box(root, w, h, 1.35, std(c, { roughness: 0.7 }), 8.3, sy + h / 2, -9.0, (sy - 3.16) * 12); sy += h; }
  cyl(root, 0.32, 0.28, 0.7, std("#4ca6a0", { roughness: 0.5 }), 6.6, 3.5, -9.2);
  for (const [c, x, z] of [["#ffd23f", 6.52, -9.18], ["#e2573f", 6.7, -9.26], ["#2c4c8c", 6.6, -9.1]] as const) cyl(root, 0.05, 0.05, 1.1, std(c), x, 4.0, z);

  // backpack on the floor by the desk
  const packMat = std("#e2573f", { roughness: 0.9 });
  box(root, 1.9, 2.5, 1.2, packMat, 10.7, 1.25, -5.6, -18);
  box(root, 1.5, 1.0, 0.45, std("#c8432e", { roughness: 0.9 }), 10.55, 1.05, -4.96, -18);
  const strap = box(root, 0.22, 2.2, 0.3, std("#3a2a20"), 11.4, 1.55, -6.15, -18); strap.rotation.z = 0.25;

  // bookshelf against the back wall (between the posters and the bed)
  const shelfMat = wood;
  box(root, 4.4, 6.6, 1.3, std("#7d5a3e", { roughness: 0.8 }), -4.6, 3.3, zBack + 1.15);
  box(root, 3.8, 0.16, 1.1, std("#b98a58"), -4.6, 3.42, zBack + 1.2, 0, false);
  box(root, 3.8, 0.16, 1.1, std("#b98a58"), -4.6, 5.12, zBack + 1.2, 0, false);
  const bookCols = ["#e2573f", "#2f6fd6", "#f2b338", "#3fa37a", "#8a5cc2", "#f08a3c", "#4ca6a0"];
  const rr = rng(31);
  for (const base of [2.55, 3.5, 5.2]) {
    let bx = -6.15;
    for (let i = 0; i < 11 && bx < -3.1; i++) {
      const bw = 0.26 + rr() * 0.22, bh = 1.1 + rr() * 0.75;
      box(root, bw, bh, 0.95, std(bookCols[Math.floor(rr() * bookCols.length)], { roughness: 0.8 }), bx + bw / 2, base + bh / 2, zBack + 1.55, 0, false);
      bx += bw + 0.04;
    }
  }
  ball(root, 0.62, std("#f2b338", { roughness: 0.5 }), -7.2, 6.8, zBack + 1.2, 2); // globe
  cyl(root, 0.12, 0.2, 0.3, std("#5a4636"), -7.2, 6.2, zBack + 1.2);

  // rug in the middle + a toy ball and blocks
  const rugTex = drawCanvas(128, 128, (g, w, h) => {
    g.fillStyle = "#d8b25a"; g.fillRect(0, 0, w, h);
    g.strokeStyle = "#3f8fa0"; g.lineWidth = 10; g.strokeRect(10, 10, w - 20, h - 20);
    g.strokeStyle = "#f4ead2"; g.lineWidth = 5; g.strokeRect(24, 24, w - 48, h - 48);
    g.fillStyle = "#e27a5e"; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(w / 2, 26 + i * 38, 13, 0, 7); g.fill(); }
  });
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(9, 6.4), std("#ffffff", { map: texOf(rugTex), roughness: 0.98 }));
  rug.rotation.x = -Math.PI / 2; rug.position.set(0.6, 0.025, -1.4); rug.receiveShadow = true; root.add(rug);
  ball(root, 0.62, std("#e2573f", { roughness: 0.55 }), 3.4, 0.62, -3.4, 2);
  ball(root, 0.62, std("#2f6fd6", { roughness: 0.55 }), 2.25, 0.5, -2.6, 2);
  const blk = (x: number, z: number, c: string, s: number, ry: number) => box(root, s, s, s, std(c, { roughness: 0.6 }), x, s / 2, z, ry);
  blk(4.1, -0.6, "#f2b338", 0.9, 12); blk(4.75, -0.2, "#3fa37a", 0.8, -20); blk(4.35, -0.35, "#e2573f", 0.7, 30).position.y = 0.9 + 0.35;
};

// ======================================================================================= SCHOOL HALLWAY
export const buildSchoolHall = (scene: THREE.Scene, _p: Record<string, unknown> = {}) => {
  const W = 12.6, H = 12, zFar = -32, zNear = 16, len = zNear - zFar, zc = (zNear + zFar) / 2;
  const root = new THREE.Group(); scene.add(root);

  // tiled floor: checker of cream and teal with grout lines
  const tileTex = drawCanvas(256, 256, (g, w, h) => {
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { g.fillStyle = (x + y) % 2 ? "#e9eef1" : "#86b3c2"; g.fillRect(x * 64, y * 64, 64, 64); }
    g.strokeStyle = "rgba(70,90,100,0.45)"; g.lineWidth = 2; for (let i = 0; i <= 4; i++) { g.beginPath(); g.moveTo(i * 64, 0); g.lineTo(i * 64, h); g.moveTo(0, i * 64); g.lineTo(w, i * 64); g.stroke(); }
    g.fillStyle = "rgba(255,255,255,0.12)"; g.fillRect(4, 4, 26, 26);
  });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(W + 4, len + 8), std("#ffffff", { map: texOf(tileTex, [(W + 4) / 4, (len + 8) / 4]), roughness: 0.55, metalness: 0.05 }));
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, zc); floor.receiveShadow = true; root.add(floor);

  // ceiling + strip lights
  const ceilMat = std("#f1f3f5", { emissive: new THREE.Color("#f4f7fb"), emissiveIntensity: 0.3 });
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(W + 2, len + 6), ceilMat);
  ceil.rotation.x = Math.PI / 2; ceil.position.set(0, H, zc); root.add(ceil);
  const lampMat = std("#ffffff", { emissive: new THREE.Color("#ffffff"), emissiveIntensity: 1.15, roughness: 0.4 });
  for (let z = zNear - 5; z > zFar + 2; z -= 8) {
    box(root, 3.8, 0.2, 1.3, lampMat, 0, H - 0.22, z, 0, false);
    box(root, 4.2, 0.16, 1.7, std("#c8ccd2"), 0, H - 0.1, z, 0, false);
  }

  // side walls: cream upper, teal wainscot below, white trim
  const wallMat = std("#f0f0e6", { roughness: 0.9 });
  const wainsMat = std("#7cb5ad", { roughness: 0.8 });
  for (const s of [-1, 1]) {
    box(root, 0.6, H, len + 4, wallMat, s * (W / 2 + 0.3), H / 2, zc, 0, false);
    box(root, 0.16, 4.3, len + 4, wainsMat, s * (W / 2 - 0.06), 2.15, zc, 0, false);
    box(root, 0.22, 0.26, len + 4, std("#ffffff"), s * (W / 2 - 0.1), 4.45, zc, 0, false);
    box(root, 0.2, 0.3, len + 4, std("#4f8b86", { roughness: 0.7 }), s * (W / 2 - 0.08), 0.15, zc, 0, false);
    // raised panel strips on the wainscot
    for (let z = zNear - 2; z > zFar; z -= 3.2) box(root, 0.1, 3.3, 0.24, std("#6aa49c"), s * (W / 2 - 0.16), 2.25, z, 0, false);
  }

  // lockers on the right wall (facing -X)
  const cols = ["#3d7ea6", "#4a97a8", "#d9644f", "#e0b03c", "#4a97a8"];
  const lockerMat = (c: string) => std(c, { roughness: 0.42, metalness: 0.18 });
  let li = 0;
  for (let z = zFar + 4; z < 7.5; z += 1.62, li++) {
    const c = cols[Math.floor(li / 3) % cols.length], lx = W / 2 - 0.55;
    box(root, 0.9, 5.7, 1.56, lockerMat(c), lx, 3.12, z);
    // recessed door panel, vents and handle
    box(root, 0.06, 4.6, 1.16, lockerMat(c), lx - 0.47, 3.15, z, 0, false).material = std(c, { roughness: 0.5, metalness: 0.12 });
    for (let k = 0; k < 3; k++) box(root, 0.05, 0.1, 0.72, std("#26333c"), lx - 0.5, 5.25 - k * 0.24, z, 0, false);
    box(root, 0.09, 0.5, 0.12, std("#e8e8ea", { metalness: 0.5, roughness: 0.35 }), lx - 0.53, 3.1, z + 0.42, 0, false);
    box(root, 0.14, 0.16, 1.6, std("#2c3e46"), lx, 5.98, z, 0, false);
  }
  // a trophy shelf / notice case on the right wall near the camera
  box(root, 0.5, 4.6, 5.2, std("#5a4636", { roughness: 0.7 }), W / 2 - 0.55, 7.4, 9.2);
  box(root, 0.12, 3.8, 4.4, std("#cfe8f2", { roughness: 0.25, metalness: 0.1, emissive: new THREE.Color("#cfe8f2"), emissiveIntensity: 0.18 }), W / 2 - 0.84, 7.4, 9.2, 0, false);
  for (let i = 0; i < 3; i++) {
    cyl(root, 0.16, 0.2, 0.3, std("#e0b03c", { metalness: 0.6, roughness: 0.3 }), W / 2 - 0.78, 6.0, 7.9 + i * 1.3, 12);
    cyl(root, 0.05, 0.05, 0.8, std("#e0b03c", { metalness: 0.6, roughness: 0.3 }), W / 2 - 0.78, 6.6, 7.9 + i * 1.3, 10);
    cyl(root, 0.34, 0.14, 0.62, std("#e0b03c", { metalness: 0.6, roughness: 0.3 }), W / 2 - 0.78, 7.35, 7.9 + i * 1.3, 16);
  }

  // classroom doors on the left wall (facing +X)
  const door = (z: number, label: string, color: string) => {
    box(root, 0.22, 8.2, 3.3, std("#f8f5ee"), -W / 2 + 0.1, 4.1, z, 0, false);
    box(root, 0.26, 7.4, 2.6, std(color, { roughness: 0.6 }), -W / 2 + 0.18, 3.7, z);
    box(root, 0.28, 2.0, 1.4, std("#cfe6ef", { roughness: 0.25, emissive: new THREE.Color("#dff0f7"), emissiveIntensity: 0.25 }), -W / 2 + 0.19, 5.6, z, 0, false);
    box(root, 0.1, 2.1, 0.1, std("#f8f5ee"), -W / 2 + 0.3, 5.6, z, 0, false);
    box(root, 0.14, 0.8, 0.14, std("#e0b03c", { metalness: 0.5, roughness: 0.35 }), -W / 2 + 0.32, 3.5, z + 0.95, 0, false);
    box(root, 0.3, 0.5, 1.4, std("#3a4a52"), -W / 2 + 0.3, 3.9, z + 0.55, 0, false);
    const sign = drawCanvas(256, 64, (g, w, h) => { g.fillStyle = "#2e4a62"; g.fillRect(0, 0, w, h); g.fillStyle = "#fff4c8"; g.font = "bold 34px Arial"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(label, w / 2, h / 2 + 2); });
    const sp = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.42), std("#ffffff", { map: texOf(sign), roughness: 0.8, emissive: new THREE.Color("#ffffff"), emissiveMap: texOf(sign), emissiveIntensity: 0.25 }));
    sp.rotation.y = Math.PI / 2; sp.position.set(-W / 2 + 0.36, 8.55, z); root.add(sp);
  };
  door(-4.5, "CLASS 5A", "#a8794f");
  door(-17.5, "CLASS 6B", "#8f6a4a");
  door(6.0, "LIBRARY", "#6f8fa8");

  // cork notice board between the doors
  const cork = drawCanvas(256, 160, (g, w, h) => {
    g.fillStyle = "#b98a58"; g.fillRect(0, 0, w, h); g.fillStyle = "#8a6238"; g.fillRect(0, 0, w, 10); g.fillRect(0, h - 10, w, 10);
    const notes: [number, number, number, number, string][] = [[18, 24, 58, 62, "#fff6c8"], [86, 20, 66, 44, "#ffd9d0"], [160, 26, 72, 70, "#d6ecff"], [24, 100, 76, 42, "#e6f7d9"], [112, 82, 52, 56, "#fff1b8"], [176, 108, 58, 40, "#ffe0ef"]];
    for (const [x, y, ww, hh, c] of notes) { g.fillStyle = c; g.fillRect(x, y, ww, hh); g.fillStyle = "rgba(40,40,60,0.55)"; for (let k = 0; k < 3; k++) g.fillRect(x + 6, y + 10 + k * 11, ww - 14, 3); g.fillStyle = "#d94f3d"; g.beginPath(); g.arc(x + ww / 2, y + 4, 4, 0, 7); g.fill(); }
  });
  const corkMat = std("#ffffff", { map: texOf(cork), roughness: 0.9 });
  const board = new THREE.Mesh(new THREE.BoxGeometry(0.16, 3.6, 5.6), [corkMat, corkMat, std("#8a6238"), std("#8a6238"), std("#8a6238"), std("#8a6238")]);
  board.position.set(-W / 2 + 0.15, 6.9, -11); root.add(board);

  // far end wall with double exit doors and a glowing EXIT sign
  box(root, W + 1.5, H, 0.6, std("#e7e9e2"), 0, H / 2, zFar - 0.3, 0, false);
  for (const s of [-1, 1]) {
    box(root, 2.0, 6.6, 0.3, std("#3f7d5a", { roughness: 0.6 }), s * 1.02, 3.3, zFar + 0.05);
    box(root, 0.95, 2.2, 0.34, std("#bfe3f0", { roughness: 0.25, emissive: new THREE.Color("#dff3fb"), emissiveIntensity: 0.35 }), s * 1.02, 4.9, zFar + 0.08, 0, false);
    box(root, 0.14, 0.8, 0.12, std("#d9dde2", { metalness: 0.5, roughness: 0.35 }), s * 0.2, 3.3, zFar + 0.26, 0, false);
  }
  box(root, 2.6, 0.5, 0.3, std("#2c3a44"), 0, 6.95, zFar + 0.1, 0, false);
  const exitC = drawCanvas(256, 64, (g, w, h) => { g.fillStyle = "#1a6a3f"; g.fillRect(0, 0, w, h); g.fillStyle = "#eafff0"; g.font = "bold 46px Arial"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("EXIT", w / 2, h / 2 + 2); });
  const exitM = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.56), new THREE.MeshBasicMaterial({ map: texOf(exitC), fog: false }));
  exitM.position.set(0, 7.55, zFar + 0.12); root.add(exitM);
  // a row of wall lamps on the far wall
  for (const s of [-1, 1]) box(root, 1.0, 0.5, 0.3, lampMat, s * 4.2, 8.2, zFar + 0.15, 0, false);

  // a potted plant and a bench by the right wall near the camera
  cyl(root, 0.7, 0.5, 1.3, std("#b96a4a", { roughness: 0.8 }), -4.7, 0.65, -1.0);
  const leaf = std("#4e9a5a", { roughness: 0.85 });
  ball(root, 1.25, leaf, -4.7, 2.3, -1.0, 1, 1.25); ball(root, 0.9, std("#63b36a", { roughness: 0.85 }), -4.25, 3.3, -1.1, 1, 1.2); ball(root, 0.85, leaf, -5.1, 3.1, -0.9, 1, 1.2);
  box(root, 1.6, 0.22, 5.2, std("#b98a58", { roughness: 0.65 }), 5.0, 1.85, 0.2);
  for (const dz of [-2.0, 2.0]) { box(root, 1.4, 1.75, 0.24, std("#8a6238"), 5.0, 0.9, 0.2 + dz); box(root, 1.8, 0.18, 0.3, std("#8a6238"), 5.0, 0.1, 0.2 + dz); }
};

// ======================================================================================= ZOO GATE
export const buildZooGate = (scene: THREE.Scene, _p: Record<string, unknown> = {}) => {
  const root = new THREE.Group(); scene.add(root);

  // grass ground + a paved path leading up to the gate
  const grass = noiseCanvas({ size: 512, seed: 21, dark: "#5f8e4a", light: "#86b562", baseCells: 10, octaves: 5, contrast: 1.1, grain: 0.25 });
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), std("#ffffff", { map: texOf(grass, [18, 18]), roughness: 1 }));
  ground.rotation.x = -Math.PI / 2; ground.position.set(0, 0, -20); ground.receiveShadow = true; root.add(ground);
  const paving = drawCanvas(256, 256, (g, w, h) => {
    g.fillStyle = "#d9c79b"; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) {
      const off = y % 2 ? 32 : 0; g.fillStyle = (x + y) % 2 ? "#e3d3ab" : "#d2bf90"; g.fillRect(x * 64 + off - 32, y * 64, 62, 62);
      g.fillStyle = "rgba(120,100,70,0.35)"; g.fillRect(x * 64 + off - 32, y * 64 + 62, 64, 2);
    }
  });
  // paving texture repeat tiles across the path width and along its length
  const path = new THREE.Mesh(new THREE.PlaneGeometry(16, 120), std("#ffffff", { map: texOf(paving, [4, 30]), roughness: 0.9 }));
  path.rotation.x = -Math.PI / 2; path.position.set(0, 0.02, -24); path.receiveShadow = true; root.add(path);
  for (const s of [-1, 1]) box(root, 0.7, 0.34, 120, std("#b6a57c", { roughness: 0.9 }), s * 8.3, 0.17, -24, 0, false);

  // gate pillars and arch
  const stone = std("#c98f5a", { roughness: 0.9 }), trim = std("#8f5f3c", { roughness: 0.85 });
  for (const s of [-1, 1]) {
    box(root, 3.0, 15, 3.0, stone, s * 7.6, 7.5, -14);
    box(root, 3.7, 1.3, 3.7, trim, s * 7.6, 0.65, -14);
    box(root, 3.7, 1.3, 3.7, trim, s * 7.6, 14.4, -14);
    box(root, 2.2, 0.5, 2.2, std("#e0b03c", { metalness: 0.45, roughness: 0.45 }), s * 7.6, 15.5, -14);
    ball(root, 0.62, std("#e0b03c", { metalness: 0.5, roughness: 0.4 }), s * 7.6, 16.35, -14, 2);
    // leafy bushes on the capitals
    ball(root, 1.25, std("#4e9a55", { roughness: 0.9 }), s * 8.6, 16.2, -13.6, 1, 0.9);
    ball(root, 1.05, std("#63b36a", { roughness: 0.9 }), s * 6.6, 16.25, -13.7, 1, 0.9);
    // climbing vines down the front faces
    for (let k = 0; k < 5; k++) ball(root, 0.6, std(k % 2 ? "#4e9a55" : "#63b36a", { roughness: 0.9 }), s * (6.5 + (k % 2) * 1.9), 13.2 - k * 2.3, -12.38, 0);
  }
  box(root, 20.4, 2.8, 3.2, std("#a86a3e", { roughness: 0.85 }), 0, 16.3, -14);
  const sign = drawCanvas(512, 128, (g, w, h) => {
    g.fillStyle = "#1f5b3a"; g.fillRect(0, 0, w, h);
    g.strokeStyle = "#f2c94c"; g.lineWidth = 10; g.strokeRect(8, 8, w - 16, h - 16);
    g.fillStyle = "#fff6d8"; g.font = "bold 104px Georgia, serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("ZOO", w / 2, h / 2 + 8);
    g.fillStyle = "#f2c94c"; g.beginPath(); g.arc(56, h / 2, 20, 0, 7); g.arc(w - 56, h / 2, 20, 0, 7); g.fill();
    g.fillStyle = "#1f5b3a"; g.beginPath(); g.arc(50, h / 2 - 4, 5, 0, 7); g.arc(64, h / 2 - 4, 5, 0, 7); g.fill();
  });
  const signT = texOf(sign);
  const signBack = std("#1f5b3a", { roughness: 0.8 });
  const signMat = std("#ffffff", { map: signT, roughness: 0.75, emissive: new THREE.Color("#ffffff"), emissiveMap: signT, emissiveIntensity: 0.22 });
  const signBoard = new THREE.Mesh(new THREE.BoxGeometry(14.6, 3.8, 0.45), [signBack, signBack, signBack, signBack, signMat, signBack]);
  signBoard.position.set(0, 16.35, -12.15); signBoard.castShadow = true; root.add(signBoard);

  // open wooden doors swung inward from the pillars
  const plank = drawCanvas(128, 256, (g, w, h) => {
    g.fillStyle = "#96613a"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 4; i++) { g.fillStyle = i % 2 ? "#8a5732" : "#a06a40"; g.fillRect(i * 32, 0, 30, h); g.fillStyle = "rgba(40,22,10,0.6)"; g.fillRect(i * 32 + 30, 0, 2, h); }
    g.fillStyle = "#3a3f47"; g.fillRect(0, 44, w, 16); g.fillRect(0, 196, w, 16); g.save(); g.translate(w / 2, h / 2); g.rotate(-0.7); g.fillRect(-90, -8, 180, 16); g.restore();
    g.fillStyle = "#d9c27a"; for (const [x, y] of [[10, 52], [w - 10, 52], [10, 204], [w - 10, 204]]) { g.beginPath(); g.arc(x, y, 4, 0, 7); g.fill(); }
  });
  const doorMat = std("#ffffff", { map: texOf(plank), roughness: 0.8 });
  for (const s of [-1, 1]) {
    const g = new THREE.Group(); g.position.set(s * 5.9, 5.6, -15.4);
    g.rotation.y = s * 1.15; // swung in toward the zoo
    const m = new THREE.Mesh(new THREE.BoxGeometry(5.6, 10.8, 0.42), doorMat); m.position.x = -s * 2.8; m.castShadow = m.receiveShadow = true; g.add(m);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.08, 8, 16), std("#d9b24c", { metalness: 0.6, roughness: 0.35 })); ring.position.set(-s * 4.9, -0.4, -0.3); g.add(ring);
    root.add(g);
  }

  // picket-syle fence running out from the pillars both ways
  const fenceZ = -14.2;
  for (const s of [-1, 1]) {
    for (let x = 9.6; x <= 34; x += 2.4) box(root, 0.55, 6.2, 0.55, std("#8a5a36", { roughness: 0.85 }), s * x, 3.1, fenceZ);
    box(root, 24.6, 0.42, 0.3, std("#9a6a40", { roughness: 0.85 }), s * 21.8, 4.7, fenceZ);
    box(root, 24.6, 0.42, 0.3, std("#9a6a40", { roughness: 0.85 }), s * 21.8, 2.3, fenceZ);
    for (let x = 10.8; x <= 33; x += 2.4) box(root, 0.18, 5.6, 0.14, std("#2f2f36"), s * x, 3.2, fenceZ - 0.12, 0, false);
  }

  // trees and bushes behind the fence and behind the gate
  const leafs = ["#3f7a44", "#4f8f4a", "#63a85a", "#5b9f52"];
  const tree = (x: number, z: number, h: number, r: number, k: number) => {
    cyl(root, 0.5, 0.75, h, std("#7a5233", { roughness: 0.95 }), x, h / 2, z, 10);
    ball(root, r, std(leafs[k % 4], { roughness: 0.95 }), x, h + r * 0.35, z, 1, 0.9);
    ball(root, r * 0.75, std(leafs[(k + 1) % 4], { roughness: 0.95 }), x + r * 0.65, h + r * 0.1, z - 0.3, 1, 0.9);
    ball(root, r * 0.7, std(leafs[(k + 2) % 4], { roughness: 0.95 }), x - r * 0.6, h + r * 0.05, z + 0.2, 1, 0.9);
  };
  tree(-14, -19, 6, 3.4, 0); tree(-20, -23, 7.5, 4.0, 1); tree(14, -20, 6.4, 3.6, 2); tree(21, -24, 7.8, 4.2, 3); tree(-27, -20, 6.5, 3.4, 2); tree(27, -19, 6.6, 3.5, 0);
  tree(-11, -28, 8, 4.4, 1); tree(6, -30, 8.5, 4.6, 2); tree(-2, -27, 7, 3.8, 3); tree(16, -29, 8, 4.2, 0);
  for (let i = 0; i < 12; i++) {
    const s = i % 2 ? 1 : -1, x = s * (10.4 + Math.floor(i / 2) * 3.8), z = -12.6;
    ball(root, 1.4 + (i % 3) * 0.25, std(leafs[i % 4], { roughness: 0.95 }), x, 1.15, z, 0, 0.8);
  }
  // sunflowers along the path edges (yellow balls on green stems)
  for (let i = 0; i < 6; i++) for (const s of [-1, 1]) {
    const x = s * (9.3 + (i % 2) * 0.5), z = 6 - i * 4.2;
    cyl(root, 0.08, 0.1, 2.2, std("#4e8f4a"), x, 1.1, z, 8);
    ball(root, 0.42, std("#ffd23f", { roughness: 0.8 }), x, 2.45, z, 1);
    ball(root, 0.2, std("#6b4423", { roughness: 0.9 }), x, 2.45, z + 0.28, 0);
  }
  // a colorful zoo banner strung from the left pillar
  const banner = drawCanvas(256, 96, (g, w, h) => {
    const cols = ["#e2573f", "#f2b338", "#3fa37a", "#2f6fd6", "#8a5cc2"];
    for (let i = 0; i < 6; i++) { g.fillStyle = cols[i % 5]; g.beginPath(); g.moveTo((i * w) / 6, 0); g.lineTo(((i + 1) * w) / 6, 0); g.lineTo(((i + 0.5) * w) / 6, h); g.closePath(); g.fill(); }
  });
  const bMat = std("#ffffff", { map: texOf(banner), roughness: 0.9, side: THREE.DoubleSide });
  for (const [x, z, ry] of [[-14.5, -11.4, 20], [14.5, -11.4, -20]] as const) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(7.4, 2.4), bMat); m.position.set(x, 10.3, z); m.rotation.y = ry * d2r; m.rotation.z = x < 0 ? -0.16 : 0.16; m.castShadow = true; root.add(m);
  }
};

// ======================================================================================= MOON SURFACE
export const buildMoonSurface = (scene: THREE.Scene, _p: Record<string, unknown> = {}) => {
  const root = new THREE.Group(); scene.add(root);
  // regolith: grey-blue noise with a bump map from the same drawing
  const reg = noiseCanvas({ size: 512, seed: 41, dark: "#6e728b", light: "#b9bdd4", baseCells: 5, octaves: 6, contrast: 1.25, grain: 0.45 });
  const regT = texOf(reg, [26, 26]);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(420, 420), std("#ffffff", { map: regT, bumpMap: regT, bumpScale: 1.2, roughness: 1 }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = 0; ground.receiveShadow = true; root.add(ground);

  // craters: dark inner disc + lighter raised-looking rim ring
  const disc = (x: number, z: number, r: number) => {
    const inner = new THREE.Mesh(new THREE.CircleGeometry(r, 40), std("#666a83", { roughness: 1 }));
    inner.rotation.x = -Math.PI / 2; inner.position.set(x, 0.015, z); inner.receiveShadow = true; root.add(inner);
    const rim = new THREE.Mesh(new THREE.RingGeometry(r, r * 1.22, 40), std("#c6cade", { roughness: 1 }));
    rim.rotation.x = -Math.PI / 2; rim.position.set(x, 0.03, z); rim.receiveShadow = true; root.add(rim);
  };
  disc(-9.5, -6.5, 3.0); disc(9.0, -5.0, 2.2); disc(0.8, 4.2, 1.5); disc(-4.5, 6.5, 1.9); disc(13, -16, 4.2); disc(-17, -18, 4.8); disc(4, -22, 3.2); disc(-6, -30, 6);

  // boulders
  const rock = std("#9a9eb5", { roughness: 0.98, flatShading: true });
  const boulders: [number, number, number, number][] = [[6.8, -9.5, 1.25, 0.2], [-11, -13, 1.7, 0.4], [14, -20, 2.6, 0.1], [-21, -8, 2.0, 0.5], [19, 2, 2.2, 0.3], [-24, 6, 2.8, 0.6], [3, -15, 0.8, 0.9], [-5, -11, 0.65, 0.2], [11, 7, 1.0, 0.4], [-14, 10, 1.3, 0.3]];
  for (const [x, z, r, sy] of boulders) {
    const m = ball(root, r, rock, x, r * 0.62 * sy, z, 1, sy); m.rotation.y = x * 1.7; m.rotation.z = z * 0.2;
    const s2 = ball(root, r * 0.62, std("#858aa3", { roughness: 0.98, flatShading: true }), x + r * 0.95, r * 0.34, z + r * 0.3, 0, sy);
    s2.rotation.y = z;
  }
  // distant crater rims / hills on the horizon
  const hill = std("#5c607b", { roughness: 1 });
  for (const [x, z, r] of [[-46, -92, 22], [-8, -108, 26], [36, -96, 20], [74, -84, 17], [-84, -78, 19], [-10, -86, 10], [22, -100, 12]] as const) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), hill);
    m.position.set(x, -1.5, z); m.scale.set(1.7, 0.5, 1); m.receiveShadow = true; root.add(m);
  }
  // small pebbles scattered deterministically
  const r = rng(77), peb = std("#a5a9c0", { roughness: 1, flatShading: true });
  for (let i = 0; i < 26; i++) {
    const a = r() * Math.PI * 2, d = 3.5 + r() * 16, s = 0.14 + r() * 0.26;
    const m = ball(root, s, peb, Math.cos(a) * d, s * 0.5, Math.sin(a) * d - 2, 0, 0.7);
    m.rotation.set(r() * 2, r() * 3, r() * 2);
  }
};
