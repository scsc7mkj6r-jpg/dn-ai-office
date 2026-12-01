// 3D office: desks, agents, live status and document hand-offs.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";

const root = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
root.appendChild(renderer.domElement);

const labels = new CSS2DRenderer();
labels.domElement.style.position = "absolute";
labels.domElement.style.top = "0";
labels.domElement.style.pointerEvents = "none";
root.appendChild(labels.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0e1320);
scene.fog = new THREE.Fog(0x0e1320, 45, 90);

const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
camera.position.set(0, 26, 30);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0, 1);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI / 2.15;
controls.minDistance = 10;
controls.maxDistance = 60;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.25;
renderer.domElement.addEventListener("pointerdown", () => (controls.autoRotate = false));

// ---------------------------------------------------------------- lights
scene.add(new THREE.HemisphereLight(0xbfd4ff, 0x2a2018, 0.9));
const sun = new THREE.DirectionalLight(0xfff1dd, 1.6);
sun.position.set(14, 26, 12);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 22, bottom: -22 });
scene.add(sun);

// ---------------------------------------------------------------- helpers
const mat = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.75, ...extra });
function box(w, h, d, color, x, y, z, extra) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(color, extra));
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  scene.add(m);
  return m;
}

// ---------------------------------------------------------------- building
const W = 44, D = 30;
const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, D), mat(0x2b2f3a, { roughness: 0.9 }));
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);
const grid = new THREE.GridHelper(W, 22, 0x3a4152, 0x343a49);
grid.scale.z = D / W;
grid.position.y = 0.01;
scene.add(grid);

box(W, 6, 0.4, 0x384052, 0, 3, -D / 2);          // back wall
box(0.4, 6, D, 0x343b4c, -W / 2, 3, 0);          // left wall
for (let i = 0; i < 6; i++) {                     // windows with a night city glow
  const win = box(5, 3, 0.1, 0x6fa8ff, -17.5 + i * 7, 3.4, -D / 2 + 0.25,
    { emissive: 0x3b6fd1, emissiveIntensity: 0.6, roughness: 0.2 });
  win.castShadow = false;
}

// company screen on the back wall
const wallCanvas = document.createElement("canvas");
wallCanvas.width = 1024; wallCanvas.height = 256;
const wallCtx = wallCanvas.getContext("2d");
const wallTex = new THREE.CanvasTexture(wallCanvas);
const wallScreen = new THREE.Mesh(new THREE.PlaneGeometry(14, 3.5),
  new THREE.MeshBasicMaterial({ map: wallTex }));
wallScreen.position.set(0, 4.3, -D / 2 + 0.32);
scene.add(wallScreen);
function drawWall(stats) {
  const g = wallCtx;
  const grad = g.createLinearGradient(0, 0, 1024, 0);
  grad.addColorStop(0, "#1b2335"); grad.addColorStop(1, "#2b1f35");
  g.fillStyle = grad; g.fillRect(0, 0, 1024, 256);
  g.fillStyle = "#f5b041"; g.font = "bold 54px Segoe UI"; g.fillText("DN AI OFFICE", 40, 80);
  g.fillStyle = "#e6edf3"; g.font = "36px Segoe UI";
  g.fillText(`🎞 ${stats.total} видео   ✅ ${stats.published} жарияланды   👀 ${stats.views} қаралым`, 40, 160);
  g.fillStyle = "#8b95a5"; g.font = "28px Segoe UI";
  g.fillText(stats.autopilot ? "Автопилот: ҚОСУЛЫ 🚀" : "Автопилот: өшірулі", 40, 220);
  wallTex.needsUpdate = true;
}
drawWall({ total: 0, published: 0, views: 0, autopilot: false });

// CEO glass office
const glass = mat(0x9ad0ff, { transparent: true, opacity: 0.18, roughness: 0.05, metalness: 0.1 });
const g1 = new THREE.Mesh(new THREE.BoxGeometry(0.15, 3.2, 9), glass); g1.position.set(-12, 1.6, -10.5); scene.add(g1);
const g2 = new THREE.Mesh(new THREE.BoxGeometry(9.8, 3.2, 0.15), glass); g2.position.set(-17, 1.6, -6); scene.add(g2);
const rug = new THREE.Mesh(new THREE.CircleGeometry(3.5, 40), mat(0x5b2c2c)); rug.rotation.x = -Math.PI / 2;
rug.position.set(-17, 0.02, -10.5); scene.add(rug);

// meeting table + plants + sofa
const table = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, 0.15, 40), mat(0x6b4f3a));
table.position.set(15, 1.0, -9); table.castShadow = true; scene.add(table);
box(0.3, 1, 0.3, 0x333333, 15, 0.5, -9);
for (let i = 0; i < 6; i++) {
  const a = (i / 6) * Math.PI * 2;
  box(0.8, 0.9, 0.8, 0x2e4053, 15 + Math.cos(a) * 3.4, 0.45, -9 + Math.sin(a) * 3.4);
}
function plant(x, z) {
  box(0.8, 0.9, 0.8, 0x6e4b3a, x, 0.45, z);
  const leaves = new THREE.Mesh(new THREE.IcosahedronGeometry(0.9, 0), mat(0x2e8b57, { flatShading: true }));
  leaves.position.set(x, 1.6, z); leaves.castShadow = true; scene.add(leaves);
}
[[-20.5, 13.5], [20.5, 13.5], [-20.5, -2], [20.5, -1], [8, -13.8], [-8, -13.8]].forEach(([x, z]) => plant(x, z));
box(6, 0.8, 1.6, 0x34495e, 15, 0.4, 12.6); box(6, 1.4, 0.4, 0x2c3e50, 15, 0.9, 13.4);

// ---------------------------------------------------------------- desks + agents
const LAYOUT = {
  ceo:       [-17, -10.5, 1.4],
  manager:   [-6, -8, 1],
  scout:     [1, -8, 1],
  analyst:   [8, -8, 1],
  writer:    [-9, 1, 1],
  producer:  [-1, 1, 1],
  editor:    [7, 1, 1],
  publisher: [-5, 9.5, 1],
  community: [3, 9.5, 1],
};
const agents3d = {};

function makeAgent(id, info) {
  const [x, z, scale] = LAYOUT[id];
  const color = new THREE.Color(info.color || "#888");
  const group = new THREE.Group();
  group.position.set(x, 0, z);
  scene.add(group);

  // desk with monitor (agent sits on the +z side, facing -z)
  const desk = new THREE.Group();
  desk.scale.setScalar(scale);
  group.add(desk);
  const top = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.12, 1.6), mat(id === "ceo" ? 0x4a2f22 : 0xc8b39a));
  top.position.y = 1.05; top.castShadow = top.receiveShadow = true; desk.add(top);
  for (const [lx, lz] of [[-1.5, -0.7], [1.5, -0.7], [-1.5, 0.7], [1.5, 0.7]]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.05, 0.1), mat(0x333842));
    leg.position.set(lx, 0.52, lz); desk.add(leg);
  }
  const monitor = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.9, 0.08), mat(0x111111));
  monitor.position.set(0, 1.65, -0.45); monitor.castShadow = true; desk.add(monitor);
  const screenMat = new THREE.MeshStandardMaterial({ color: 0x0a0f18, emissive: color, emissiveIntensity: 0.05 });
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(1.38, 0.78), screenMat);
  screen.position.set(0, 1.65, -0.405); desk.add(screen);
  const stand = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.5, 0.1), mat(0x222222));
  stand.position.set(0, 1.3, -0.45); desk.add(stand);
  const kb = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.04, 0.3), mat(0x2b2b2b));
  kb.position.set(0, 1.13, 0.1); desk.add(kb);
  const light = new THREE.PointLight(color, 0, 4);
  light.position.set(0, 1.8, 0.2); desk.add(light);

  // chair
  const chair = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.12, 0.9), mat(0x1f232b));
  chair.position.set(0, 0.7, 1.25); desk.add(chair);
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1, 0.12), mat(0x1f232b));
  back.position.set(0, 1.25, 1.7); desk.add(back);

  // person
  const person = new THREE.Group();
  person.position.set(0, 0.76, 1.25);
  desk.add(person);
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.32, 0.6, 6, 14), mat(color, { roughness: 0.6 }));
  body.position.y = 0.62; body.castShadow = true; person.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.27, 20, 16), mat(0xf1c9a5, { roughness: 0.6 }));
  head.position.y = 1.32; head.castShadow = true; person.add(head);
  const hair = new THREE.Mesh(new THREE.SphereGeometry(0.28, 20, 12, 0, Math.PI * 2, 0, Math.PI / 2),
    mat(id === "ceo" ? 0x222222 : [0x3b2314, 0x111111, 0x8a5a2b, 0x2d1b0e][id.length % 4]));
  hair.position.y = 1.36; person.add(hair);
  if (id === "ceo") { // tie
    const tie = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.4, 0.04), mat(0xaa1f2e));
    tie.position.set(0, 0.78, -0.31); person.add(tie);
  }
  const armL = new THREE.Mesh(new THREE.CapsuleGeometry(0.09, 0.45, 4, 8), mat(color));
  const armR = armL.clone();
  armL.position.set(-0.36, 0.72, -0.25); armR.position.set(0.36, 0.72, -0.25);
  armL.rotation.x = armR.rotation.x = -1.1;
  person.add(armL, armR);

  // status ring
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.05, 8, 40),
    new THREE.MeshBasicMaterial({ color: 0x555555 }));
  ring.rotation.x = Math.PI / 2; ring.position.set(0, 0.04, 1.25); desk.add(ring);

  // label
  const el = document.createElement("div");
  el.className = "agent-label";
  el.innerHTML = `<div class="bubble"></div><div class="agent-name"><span class="dot"></span>${info.emoji} ${info.name}</div>`;
  const label = new CSS2DObject(el);
  label.position.set(0, 2.45 * scale + 0.2, 1.25 * scale);
  group.add(label);

  agents3d[id] = { group, person, head, armL, armR, screenMat, light, ring, el, status: "idle", color,
    anchor: new THREE.Vector3(x, 2.2, z) };
}

function updateAgent(a) {
  const o = agents3d[a.id];
  if (!o) return;
  o.status = a.status;
  const working = a.status === "working";
  o.el.querySelector(".agent-name").classList.toggle("working", working);
  const bubble = o.el.querySelector(".bubble");
  bubble.textContent = a.task || "";
  bubble.classList.toggle("show", working && !!a.task);
  o.screenMat.emissiveIntensity = working ? 1.1 : 0.05;
  o.light.intensity = working ? 2.2 : 0;
  o.ring.material.color.set(working ? 0x3fb950 : 0x555555);
}

// ---------------------------------------------------------------- hand-offs (flying document)
const flights = [];
function handoff(from, to, label) {
  const a = agents3d[from], b = agents3d[to];
  if (!a || !b) return;
  const paper = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.04, 0.75),
    new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xf5b041, emissiveIntensity: 0.5 }));
  scene.add(paper);
  const el = document.createElement("div");
  el.className = "fly-label";
  el.textContent = label;
  const tag = new CSS2DObject(el);
  tag.position.set(0, 0.6, 0);
  paper.add(tag);
  flights.push({ paper, tag, from: a.anchor.clone(), to: b.anchor.clone(), t: 0 });
}

// ---------------------------------------------------------------- main loop
const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const dt = clock.getDelta(), t = clock.elapsedTime;
  for (const [id, o] of Object.entries(agents3d)) {
    const k = id.length;
    if (o.status === "working") {
      o.head.position.y = 1.32 + Math.sin(t * 6 + k) * 0.03;
      o.armL.rotation.x = -1.1 + Math.sin(t * 18 + k) * 0.12;
      o.armR.rotation.x = -1.1 + Math.cos(t * 18 + k) * 0.12;
      o.person.rotation.y = Math.sin(t * 1.5 + k) * 0.12;
      o.screenMat.emissiveIntensity = 0.9 + Math.sin(t * 10) * 0.2;
    } else {
      o.head.position.y = 1.32 + Math.sin(t * 1.4 + k) * 0.015;
      o.person.rotation.y = Math.sin(t * 0.4 + k) * 0.25;
      o.armL.rotation.x = o.armR.rotation.x = -1.1;
    }
  }
  for (let i = flights.length - 1; i >= 0; i--) {
    const f = flights[i];
    f.t += dt / 1.6;
    const p = Math.min(f.t, 1);
    const pos = f.from.clone().lerp(f.to, p);
    pos.y += Math.sin(p * Math.PI) * 4;
    f.paper.position.copy(pos);
    f.paper.rotation.y += dt * 4;
    if (f.t >= 1.15) {
      f.tag.element.remove();
      f.paper.remove(f.tag);
      scene.remove(f.paper);
      flights.splice(i, 1);
    }
  }
  controls.update();
  renderer.render(scene, camera);
  labels.render(scene, camera);
}

function resize() {
  const w = innerWidth - (innerWidth > 900 ? 400 : 0);
  const h = innerWidth > 900 ? innerHeight : innerHeight * 0.55;
  renderer.setSize(w, h);
  labels.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();
animate();

// ---------------------------------------------------------------- wiring to ui.js
function applySnapshot(state) {
  for (const [id, a] of Object.entries(state.agents || {})) {
    if (!agents3d[id]) makeAgent(id, a);
    updateAgent(a);
  }
  updateWall(state);
}
function updateWall(state) {
  const vids = state.videos || [];
  const pub = vids.filter((v) => v.status === "published");
  const views = pub.reduce((s, v) => s + Number(v.stats?.viewCount || 0), 0);
  drawWall({ total: vids.length, published: pub.length, views, autopilot: state.autopilot });
}

addEventListener("office:snapshot", (e) => applySnapshot(e.detail));
addEventListener("office:agent", (e) => updateAgent(e.detail));
addEventListener("office:handoff", (e) => handoff(e.detail.from, e.detail.to, e.detail.label));
addEventListener("office:videos", (e) => updateWall(e.detail));
if (window.__officeState) applySnapshot(window.__officeState);
