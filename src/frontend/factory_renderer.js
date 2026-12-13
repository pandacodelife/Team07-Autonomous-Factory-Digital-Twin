/* TEAM07 Autonomous Factory Digital Twin — Studio-Grade Industrial 3D Engine (v3.0)
 *
 * Rendering & Drawing Architecture:
 *  - WebGL2 -> WebGL1 preferred GPU path with 12-float PBR-inspired vertex attributes
 *    (position, normal, albedo RGB, emissive, metallic, roughness).
 *  - Procedural epoxy floor sheen, Fresnel silhouette rim, directional contact shadows,
 *    grounded AO, and real per-fragment 5-bay overhead LED spotlight pools in Night Shift.
 *  - Clean fresh <canvas> DOM replacement before Software 2D Canvas fallback (ground-pass
 *    elevation sort + back-to-front scene sort; zero context-reuse or floor-clipping bugs).
 *
 * Mechanical Geometry & 60 FPS Animation:
 *  - Open-front recessed M1 CNC Cell: visible T-slot table, animated clamping vise,
 *    X-Y gantry, spinning spindle + carbide tool, interior worklight & machining sparks,
 *    and rotating side ATC tool drum.
 *  - Oriented AGV1 Forklift: yaw-aligned chassis, spinning wheels, rotating LiDAR turret,
 *    smooth hydraulic fork lift/lower, and live cargo transfer from RCV1 to M1.
 *  - Animated BUF1 6-Zone FIFO & Outfeed Roller Conveyors: animated rotating rollers
 *    (freeze cleanly when BLOCKED/PAUSED/FAULTED), zone photoeye LEDs, and spaced pallets.
 *  - M2 Hydraulic Assembly Press: heavy H-frame, 4 chrome tie-rods, reciprocating ram,
 *    safety light curtains, and 2-part housing + cap mating animation.
 *  - QC1 Optical Inspection Arch: sweeping cyan laser scan plane & vision cameras.
 *  - Overhead double-girder bridge crane + hoist trolley + smooth 60 FPS dead-reckoning
 *    interpolation between backend polls + smooth camera preset easing.
 */
(() => {
  'use strict';

  const EQUIP_LAYOUT = [
    { id: 'RCV1', name: 'Receiving Bay',        x: -13.6, z:  1.8, labelY: 3.15 },
    { id: 'AGV1', name: 'Forklift AGV-1',       x: -11.6, z:  2.2, labelY: 2.35 },
    { id: 'M1',   name: 'M1 CNC Preparation',   x:  -5.5, z: -0.5, labelY: 3.75 },
    { id: 'BUF1', name: 'FIFO Buffer (6-Zone)', x:   0.0, z: -0.5, labelY: 2.65 },
    { id: 'M2',   name: 'M2 Assembly Press',    x:   5.5, z: -0.5, labelY: 4.55 },
    { id: 'QC1',  name: 'QC Optical Gate',      x:  10.2, z: -0.5, labelY: 3.35 },
    { id: 'DSP1', name: 'Dispatch Bay',         x:  13.8, z:  1.4, labelY: 3.15 },
  ];

  const STRIDE_FLOATS = 12; // pos(3), norm(3), rgb(3), emit(1), metal(1), rough(1)
  const STRIDE_BYTES = STRIDE_FLOATS * 4;

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const lerp = (a, b, t) => a + (b - a) * clamp(t, 0, 1);
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const norm = (a) => {
    const l = Math.hypot(a[0], a[1], a[2]) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  };

  const colorCache = new Map();
  function hexRgb(hex) {
    if (Array.isArray(hex)) return hex;
    let c = colorCache.get(hex);
    if (!c) {
      const s = String(hex || '#9aa8b8').replace('#', '');
      c = [
        parseInt(s.slice(0, 2), 16) / 255,
        parseInt(s.slice(2, 4), 16) / 255,
        parseInt(s.slice(4, 6), 16) / 255,
      ];
      colorCache.set(hex, c);
    }
    return c;
  }

  function mat4Mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        o[c * 4 + r] =
          a[r] * b[c * 4] +
          a[4 + r] * b[c * 4 + 1] +
          a[8 + r] * b[c * 4 + 2] +
          a[12 + r] * b[c * 4 + 3];
      }
    }
    return o;
  }

  function mat4Perspective(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad / 2);
    const nf = 1.0 / (near - far);
    const o = new Float32Array(16);
    o[0] = f / aspect;
    o[5] = f;
    o[10] = (far + near) * nf;
    o[11] = -1;
    o[14] = 2 * far * near * nf;
    return o;
  }

  function mat4LookAt(eye, target) {
    const z = norm(sub(eye, target));
    const x = norm(cross([0, 1, 0], z));
    const y = cross(z, x);
    return new Float32Array([
      x[0], y[0], z[0], 0,
      x[1], y[1], z[1], 0,
      x[2], y[2], z[2], 0,
      -dot(x, eye), -dot(y, eye), -dot(z, eye), 1,
    ]);
  }

  function projectPoint(m, p, w, h) {
    const x = p[0], y = p[1], z = p[2];
    const ww = m[3] * x + m[7] * y + m[11] * z + m[15];
    if (ww <= 0.15) return null;
    return {
      x: (1 + (m[0] * x + m[4] * y + m[8] * z + m[12]) / ww) * 0.5 * w,
      y: (1 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / ww) * 0.5 * h,
      depth: ww,
    };
  }

  class MeshBuilder {
    constructor() {
      this.verts = []; // stride 12: pos(3), norm(3), rgb(3), emit(1), metal(1), rough(1)
      this.parts = 0;
    }

    _tri(a, b, c, color, emit = 0, metal = 0.15, rough = 0.65) {
      const n = norm(cross(sub(b, a), sub(c, a)));
      const col = hexRgb(color);
      this.verts.push(
        a[0], a[1], a[2], n[0], n[1], n[2], col[0], col[1], col[2], emit, metal, rough,
        b[0], b[1], b[2], n[0], n[1], n[2], col[0], col[1], col[2], emit, metal, rough,
        c[0], c[1], c[2], n[0], n[1], n[2], col[0], col[1], col[2], emit, metal, rough
      );
    }

    quad(a, b, c, d, color, emit = 0, metal = 0.15, rough = 0.65) {
      this._tri(a, b, c, color, emit, metal, rough);
      this._tri(a, c, d, color, emit, metal, rough);
    }

    box(x, y, z, w, h, d, color, emit = 0, metal = 0.18, rough = 0.62) {
      const x0 = x - w / 2, x1 = x + w / 2;
      const y0 = y,         y1 = y + h;
      const z0 = z - d / 2, z1 = z + d / 2;
      const p = [
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
      ];
      this.quad(p[4], p[5], p[6], p[7], color, emit, metal, rough); // +Z
      this.quad(p[1], p[0], p[3], p[2], color, emit, metal, rough); // -Z
      this.quad(p[0], p[4], p[7], p[3], color, emit, metal, rough); // -X
      this.quad(p[5], p[1], p[2], p[6], color, emit, metal, rough); // +X
      this.quad(p[7], p[6], p[2], p[3], color, emit, metal, rough); // +Y
      this.quad(p[0], p[1], p[5], p[4], color, emit, metal, rough); // -Y
      this.parts++;
    }

    // Yaw-rotated box around (cx, cz) with local offset (lx, y, lz)
    rbox(cx, cz, yaw, lx, y, lz, w, h, d, color, emit = 0, metal = 0.22, rough = 0.55) {
      const cy = Math.cos(yaw), sy = Math.sin(yaw);
      const x0 = lx - w / 2, x1 = lx + w / 2;
      const y0 = y,          y1 = y + h;
      const z0 = lz - d / 2, z1 = lz + d / 2;
      const rot = (x, yy, z) => [cx + x * cy - z * sy, yy, cz + x * sy + z * cy];
      const p = [
        rot(x0, y0, z0), rot(x1, y0, z0), rot(x1, y1, z0), rot(x0, y1, z0),
        rot(x0, y0, z1), rot(x1, y0, z1), rot(x1, y1, z1), rot(x0, y1, z1),
      ];
      this.quad(p[4], p[5], p[6], p[7], color, emit, metal, rough);
      this.quad(p[1], p[0], p[3], p[2], color, emit, metal, rough);
      this.quad(p[0], p[4], p[7], p[3], color, emit, metal, rough);
      this.quad(p[5], p[1], p[2], p[6], color, emit, metal, rough);
      this.quad(p[7], p[6], p[2], p[3], color, emit, metal, rough);
      this.quad(p[0], p[1], p[5], p[4], color, emit, metal, rough);
      this.parts++;
    }

    shadow(x, z, w, d) {
      // Projected slightly along primary key light (-0.40, +0.86, +0.34) -> offset (+0.26, -0.22)
      this.box(x + 0.22, 0.004, z - 0.14, w, 0.005, d, '#1d252e', 0, 0.0, 1.0);
    }

    beam(p0, p1, w, color, emit = 0, metal = 0.45, rough = 0.40) {
      const dx = p1[0] - p0[0], dy = p1[1] - p0[1], dz = p1[2] - p0[2];
      const len = Math.hypot(dx, dy, dz) || 0.001;
      const fwd = [dx / len, dy / len, dz / len];
      const upRef = Math.abs(fwd[1]) > 0.92 ? [1, 0, 0] : [0, 1, 0];
      const right = norm(cross(fwd, upRef));
      const up = cross(right, fwd);
      const hw = w * 0.5;
      const off = (pt, r, u) => [
        pt[0] + right[0] * r + up[0] * u,
        pt[1] + right[1] * r + up[1] * u,
        pt[2] + right[2] * r + up[2] * u,
      ];
      const a0 = off(p0, -hw, -hw), a1 = off(p0, hw, -hw), a2 = off(p0, hw, hw), a3 = off(p0, -hw, hw);
      const b0 = off(p1, -hw, -hw), b1 = off(p1, hw, -hw), b2 = off(p1, hw, hw), b3 = off(p1, -hw, hw);
      this.quad(a0, a1, b1, b0, color, emit, metal, rough);
      this.quad(a1, a2, b2, b1, color, emit, metal, rough);
      this.quad(a2, a3, b3, b2, color, emit, metal, rough);
      this.quad(a3, a0, b0, b3, color, emit, metal, rough);
      this.quad(a3, a2, a1, a0, color, emit, metal, rough);
      this.quad(b0, b1, b2, b3, color, emit, metal, rough);
      this.parts++;
    }

    cyl(x, y, z, r, h, color, emit = 0, segs = 14, metal = 0.55, rough = 0.35, phase = 0) {
      const step = (Math.PI * 2) / segs;
      for (let i = 0; i < segs; i++) {
        const a0 = phase + i * step, a1 = phase + (i + 1) * step;
        const c0 = Math.cos(a0) * r, s0 = Math.sin(a0) * r;
        const c1 = Math.cos(a1) * r, s1 = Math.sin(a1) * r;
        const b0 = [x + c0, y,     z + s0];
        const b1 = [x + c1, y,     z + s1];
        const t1 = [x + c1, y + h, z + s1];
        const t0 = [x + c0, y + h, z + s0];
        this.quad(b0, b1, t1, t0, color, emit, metal, rough);
        this._tri([x, y + h, z], t0, t1, color, emit, metal, rough);
      }
      this.parts++;
    }

    toFloat32() {
      return new Float32Array(this.verts);
    }
  }

  function buildStaticFactory(showGrid, nightMode) {
    const m = new MeshBuilder();

    // 1. Industrial foundation & light-cool epoxy concrete floor
    m.box(0, -0.42, 0, 35.6, 0.42, 19.6, '#232c36', 0, 0.05, 0.92);
    m.box(0, -0.02, 0, 34.8, 0.02, 18.8, '#556372', 0, 0.12, 0.62);

    if (showGrid) {
      for (let x = -16; x <= 16; x += 2) m.box(x, 0.002, 0, 0.024, 0.003, 18.2, '#647484', 0, 0.05, 0.8);
      for (let z = -8; z <= 8; z += 2) m.box(0, 0.002, z, 34.2, 0.003, 0.024, '#647484', 0, 0.05, 0.8);
    }

    // Pedestrian safety walkway + AGV guided corridor
    m.box(0, 0.005, 5.8, 32.0, 0.006, 2.0, '#3e4d5c', 0, 0.05, 0.85);
    m.box(0, 0.009, 4.75, 32.0, 0.007, 0.11, '#ebb938', 0.08, 0.05, 0.65);
    m.box(0, 0.009, 6.85, 32.0, 0.007, 0.11, '#ebb938', 0.08, 0.05, 0.65);
    for (let x = -14; x <= 14; x += 2.8) m.box(x, 0.010, 5.8, 0.16, 0.005, 1.45, '#b8c6d4', 0, 0.05, 0.75);

    // AGV guided lane
    m.box(-9.6, 0.006, 2.2, 9.8, 0.006, 2.9, '#445362', 0, 0.06, 0.8);
    m.box(-9.6, 0.010, 0.75, 9.8, 0.006, 0.09, '#e0ac34', 0.08, 0.05, 0.65);
    m.box(-9.6, 0.010, 3.65, 9.8, 0.006, 0.09, '#e0ac34', 0.08, 0.05, 0.65);
    // Dashed center guide stripe for AGV
    for (let x = -13.6; x <= -5.8; x += 1.2) {
      m.box(x, 0.011, 2.2, 0.55, 0.004, 0.08, '#7cc0ff', 0.15, 0.05, 0.6);
    }

    // 2. Rear industrial hall wall, dado trim, clerestory windows, steel columns & roof trusses
    m.box(0, 0, -8.8, 35.0, 8.4, 0.36, '#394654', 0, 0.08, 0.85);
    m.box(0, 0, -8.56, 34.8, 1.45, 0.12, '#4c5b6b', 0, 0.10, 0.78);
    m.box(0, 1.45, -8.54, 34.8, 0.10, 0.14, '#e0ac34', 0.05, 0.15, 0.6); // safety dado stripe

    const winCol = nightMode ? '#142438' : '#7cb4d8';
    const winEmit = nightMode ? 0.15 : 0.62;
    for (const x of [-12.5, -7.5, -2.5, 2.5, 7.5, 12.5]) {
      m.box(x, 4.5, -8.58, 3.8, 2.2, 0.08, winCol, winEmit, 0.4, 0.2);
      m.box(x, 4.5, -8.52, 3.9, 0.09, 0.14, '#8d9eae', 0, 0.5, 0.4);
      m.box(x, 6.65, -8.52, 3.9, 0.09, 0.14, '#8d9eae', 0, 0.5, 0.4);
      m.box(x, 5.58, -8.52, 3.8, 0.06, 0.10, '#8d9eae', 0, 0.5, 0.4);
    }
    for (const x of [-16, -9.6, -3.2, 3.2, 9.6, 16]) {
      m.box(x, 0, -8.25, 0.40, 8.4, 0.46, '#7d8e9e', 0, 0.55, 0.42);
      m.box(x, 7.1, -4.1, 0.24, 0.32, 8.8, '#667787', 0, 0.50, 0.48);
    }
    // Overhead yellow bridge crane rails (rear + front runway girders)
    m.box(0, 6.25, -7.55, 34.0, 0.28, 0.24, '#e2b036', 0.05, 0.35, 0.45);
    m.box(0, 7.70, -5.2, 34.0, 0.12, 0.12, '#8fa0b0', 0, 0.65, 0.35);
    // 5 Overhead high-bay LED fixtures (aligned with Night Shift shader spotlights)
    for (const x of [-12, -6, 0, 6, 12]) {
      m.box(x, 7.45, -1.2, 0.56, 0.14, 2.0, '#9eb0c0', 0, 0.6, 0.38);
      m.box(x, 7.38, -1.2, 0.40, 0.07, 1.82, '#f5fbff', nightMode ? 1.15 : 0.85, 0.1, 0.2);
    }

    // 3. Electrical PLC control cabinets along rear wall
    for (const x of [-11.5, -1.5, 8.5]) {
      m.shadow(x, -7.2, 1.55, 0.95);
      m.box(x, 0, -7.2, 1.42, 2.25, 0.76, '#b8c4d0', 0, 0.35, 0.48);
      m.box(x, 2.25, -7.2, 1.48, 0.09, 0.80, '#465463', 0, 0.4, 0.5);
      m.box(x, 0.0, -7.2, 1.44, 0.18, 0.78, '#2d3742', 0, 0.3, 0.6);
      m.box(x - 0.14, 1.42, -6.80, 0.62, 0.40, 0.04, '#13283c', 0.25, 0.3, 0.25);
      m.box(x + 0.46, 1.90, -6.80, 0.12, 0.12, 0.04, '#3fb950', 0.85, 0.1, 0.3);
      m.box(x + 0.46, 1.70, -6.80, 0.12, 0.12, 0.04, '#4ea1ff', 0.70, 0.1, 0.3);
    }

    // 4. RCV1 Receiving Bay
    m.shadow(-13.6, 1.8, 3.7, 4.1);
    m.box(-13.6, 0.0, 1.8, 3.4, 0.16, 3.8, '#3d4b59', 0, 0.25, 0.7);
    m.box(-13.6, 0.16, 1.8, 3.0, 0.07, 3.4, '#7d8e9e', 0, 0.35, 0.55);
    m.box(-15.12, 0.0, 1.8, 0.15, 1.35, 3.7, '#e2b036', 0.05, 0.25, 0.5);
    // Staged raw material pallets waiting in receiving
    for (const dz of [-0.95, 0.95]) {
      m.box(-14.1, 0.23, 1.8 + dz, 0.86, 0.11, 0.86, '#a67f4e', 0, 0.05, 0.85);
      m.cyl(-14.1, 0.34, 1.8 + dz, 0.27, 0.38, '#8ab4dc', 0, 14, 0.70, 0.30);
    }

    // 5. M1 CNC Preparation Cell — OPEN-FRONT RECESSED MACHINING BAY (so spindle & workpiece are 100% visible!)
    m.shadow(-5.5, -0.5, 4.4, 4.1);
    m.box(-5.5, 0.0, -0.5, 4.0, 0.18, 3.8, '#2d3945', 0, 0.30, 0.65); // machine bed
    // Lower coolant sump base
    m.box(-5.5, 0.18, -0.95, 3.60, 0.52, 2.25, '#3b4b5c', 0, 0.38, 0.52);
    // Rear enclosure wall (bright machine-tool white-steel inside & out)
    m.box(-5.5, 0.70, -1.96, 3.60, 2.22, 0.24, '#cad5e0', 0, 0.35, 0.42);
    // Left enclosure wall
    m.box(-7.18, 0.70, -0.95, 0.24, 2.22, 2.25, '#cfd9e3', 0, 0.35, 0.42);
    // Right enclosure wall + integrated operator HMI column
    m.box(-3.82, 0.70, -0.95, 0.24, 2.22, 2.25, '#cfd9e3', 0, 0.35, 0.42);
    // Top roof crown & industrial blue accent fascia
    m.box(-5.5, 2.90, -0.95, 3.74, 0.26, 2.38, '#4a5b6c', 0, 0.45, 0.45);
    m.box(-5.5, 2.74,  0.22, 3.64, 0.16, 0.10, '#388bfd', 0.25, 0.35, 0.35);
    // Front door safety frame posts (framing the open bay so interior is completely visible)
    m.box(-7.14, 0.70, 0.15, 0.18, 2.08, 0.14, '#566778', 0, 0.55, 0.4);
    m.box(-4.82, 0.70, 0.15, 0.16, 2.08, 0.14, '#566778', 0, 0.55, 0.4);
    // Side 6-pocket automatic tool changer housing
    m.box(-7.52, 1.35, -1.05, 0.48, 1.25, 0.92, '#5c6d7e', 0, 0.50, 0.45);
    // Operator HMI Control Pendant on right front face
    m.box(-4.24, 0.72, 0.20, 0.86, 1.98, 0.26, '#435364', 0, 0.40, 0.48);
    m.box(-4.24, 1.72, 0.35, 0.58, 0.42, 0.04, '#3898ff', 0.78, 0.20, 0.20);
    m.box(-4.24, 1.25, 0.35, 0.54, 0.26, 0.04, '#243240', 0.05, 0.25, 0.5);
    m.box(-4.42, 1.05, 0.36, 0.10, 0.10, 0.04, '#3fb950', 0.80, 0.1, 0.3);
    m.box(-4.24, 1.05, 0.36, 0.10, 0.10, 0.04, '#f85149', 0.65, 0.1, 0.3);
    // Machined T-slot fixture table inside the open CNC bay
    m.box(-5.98, 0.70, -0.82, 1.56, 0.18, 1.12, '#adbac7', 0, 0.75, 0.28);
    m.box(-5.98, 0.88, -0.82, 0.90, 0.06, 0.82, '#627384', 0, 0.65, 0.38);

    // 6. BUF1 6-Zone FIFO Roller Accumulation Conveyor (static frame; rollers are animated in dynamic pass!)
    m.shadow(0.0, -0.5, 7.0, 1.85);
    m.box(0.0, 0.60, -0.5, 6.9, 0.20, 1.52, '#344250', 0, 0.45, 0.52);
    m.box(0.0, 0.80, -1.26, 6.9, 0.16, 0.11, '#b8c5d2', 0, 0.65, 0.35);
    m.box(0.0, 0.80,  0.26, 6.9, 0.16, 0.11, '#b8c5d2', 0, 0.65, 0.35);
    // Side drive motor & gearbox
    m.box(-2.85, 0.38, 0.42, 0.62, 0.36, 0.36, '#3876b0', 0, 0.55, 0.40);
    for (let x = -3.0; x <= 3.0; x += 1.2) {
      m.box(x, 0.0, -1.14, 0.14, 0.60, 0.14, '#7d8e9e', 0, 0.55, 0.45);
      m.box(x, 0.0,  0.14, 0.14, 0.60, 0.14, '#7d8e9e', 0, 0.55, 0.45);
    }

    // 7. M2 Hydraulic Assembly Press Cell (crisp bright steel H-frame, 4 chrome tie-rods, cylinder)
    m.shadow(5.5, -0.5, 4.4, 4.1);
    m.box(5.5, 0.0, -0.5, 4.0, 0.18, 3.8, '#2d3945', 0, 0.30, 0.65);
    m.box(4.12, 0.18, -0.5, 0.42, 3.02, 1.82, '#c5d1dd', 0, 0.40, 0.42);
    m.box(6.88, 0.18, -0.5, 0.42, 3.02, 1.82, '#c5d1dd', 0, 0.40, 0.42);
    m.box(5.5, 3.02, -0.5, 3.30, 0.48, 1.96, '#d6e0ea', 0, 0.42, 0.38);
    m.box(5.5, 3.34,  0.48, 3.24, 0.14, 0.06, '#e2b036', 0.10, 0.25, 0.45); // safety crown stripe
    // Top hydraulic cylinder + manifold block
    m.cyl(5.5, 3.50, -0.5, 0.38, 0.78, '#5a6d80', 0, 16, 0.75, 0.28);
    m.box(5.5, 4.24, -0.5, 0.62, 0.18, 0.62, '#3d4d5e', 0, 0.65, 0.35);
    // 4 polished chrome tie-rods
    for (const dx of [-0.96, 0.96]) {
      m.cyl(5.5 + dx, 0.84, -1.06, 0.075, 2.18, '#e3ebf2', 0, 10, 0.95, 0.16);
      m.cyl(5.5 + dx, 0.84,  0.06, 0.075, 2.18, '#e3ebf2', 0, 10, 0.95, 0.16);
    }
    // Lower press bolster & machined die anvil
    m.box(5.5, 0.18, -0.5, 2.74, 0.66, 1.70, '#4a5a6a', 0, 0.45, 0.48);
    m.box(5.5, 0.84, -0.5, 1.56, 0.11, 1.20, '#cfdbe6', 0, 0.78, 0.24);

    // 8. Outfeed Conveyor M2 -> QC1 -> DSP1 (static frame; rollers animated dynamically)
    m.shadow(9.8, -0.5, 5.4, 1.75);
    m.box(9.8, 0.60, -0.5, 5.2, 0.20, 1.52, '#344250', 0, 0.45, 0.52);
    m.box(9.8, 0.80, -1.26, 5.2, 0.16, 0.11, '#b8c5d2', 0, 0.65, 0.35);
    m.box(9.8, 0.80,  0.26, 5.2, 0.16, 0.11, '#b8c5d2', 0, 0.65, 0.35);
    for (const x of [7.6, 9.8, 12.0]) {
      m.box(x, 0.0, -1.14, 0.14, 0.60, 0.14, '#7d8e9e', 0, 0.55, 0.45);
      m.box(x, 0.0,  0.14, 0.14, 0.60, 0.14, '#7d8e9e', 0, 0.55, 0.45);
    }

    // 9. QC1 Optical Vision Inspection Arch
    m.box(10.2, 0.0, -1.38, 0.26, 2.68, 0.26, '#c5d1dd', 0, 0.55, 0.38);
    m.box(10.2, 0.0,  0.38, 0.26, 2.68, 0.26, '#c5d1dd', 0, 0.55, 0.38);
    m.box(10.2, 2.54, -0.5, 0.62, 0.30, 2.08, '#d8e2ec', 0, 0.55, 0.35);
    m.box(10.2, 2.20, -0.5, 0.48, 0.34, 0.48, '#283848', 0, 0.50, 0.40);
    m.cyl(10.2, 2.08, -0.5, 0.16, 0.12, '#62c4ff', 0.68, 14, 0.4, 0.2);

    // 10. DSP1 Finished Goods Dispatch Bay
    m.shadow(13.8, 1.4, 3.7, 4.4);
    m.box(13.8, 0.0, 1.4, 3.4, 0.16, 4.2, '#3d4b59', 0, 0.25, 0.7);
    m.box(13.8, 0.16, 1.4, 3.0, 0.07, 3.8, '#738596', 0, 0.35, 0.55);
    m.box(15.32, 0.0, 1.4, 0.15, 1.35, 4.1, '#3fb950', 0.12, 0.25, 0.5);

    // 11. Perimeter safety bollards
    for (const x of [-7.6, -3.4, 3.4, 7.6, 12.2]) {
      m.cyl(x, 0.0, 1.65, 0.07, 1.18, '#e8b339', 0.04, 10, 0.35, 0.45);
      m.cyl(x, 0.94, 1.65, 0.074, 0.14, '#1f2832', 0, 10, 0.2, 0.6);
    }

    return m;
  }

  function statusColor(state) {
    switch (String(state || '').toUpperCase()) {
      case 'RUNNING':
      case 'ACTIVE':
      case 'INSPECTING':
      case 'TRANSPORT_TO_M1':
        return '#3fb950';
      case 'FAULTED':
      case 'BLOCKED':
        return '#f85149';
      case 'ACCUMULATING':
      case 'APPROACH_PICKUP':
      case 'RETURN_TO_PARK':
        return '#e3a82b';
      default:
        return '#7d8894';
    }
  }

  function buildDynamicFactory(plant, anim, selectedId, showSensors, animSec) {
    const m = new MeshBuilder();
    const eq = plant?.equipment || {};

    // Selection highlight bracket on floor
    const selMeta = EQUIP_LAYOUT.find((e) => e.id === selectedId);
    if (selMeta) {
      const sx = selectedId === 'AGV1' ? anim.agvX : selMeta.x;
      const sz = selectedId === 'AGV1' ? anim.agvZ : selMeta.z;
      const bw = selectedId === 'BUF1' ? 7.2 : selectedId === 'AGV1' ? 2.6 : 4.2;
      const bd = selectedId === 'BUF1' ? 2.1 : selectedId === 'AGV1' ? 2.0 : 4.0;
      const pulse = 0.72 + 0.22 * Math.sin(animSec * 3.5);
      m.box(sx, 0.024, sz + bd / 2, bw, 0.026, 0.09, '#58b4ff', pulse, 0.1, 0.3);
      m.box(sx, 0.024, sz - bd / 2, bw, 0.026, 0.09, '#58b4ff', pulse, 0.1, 0.3);
      m.box(sx - bw / 2, 0.024, sz, 0.09, 0.026, bd, '#58b4ff', pulse, 0.1, 0.3);
      m.box(sx + bw / 2, 0.024, sz, 0.09, 0.026, bd, '#58b4ff', pulse, 0.1, 0.3);
    }

    // 0. Overhead Traveling Double-Girder Bridge Crane (glides gently along rail)
    const craneX = Math.sin(anim.cranePhase) * 9.5;
    m.box(craneX - 0.36, 6.52, -4.4, 0.26, 0.36, 6.8, '#e8b339', 0.05, 0.35, 0.45);
    m.box(craneX + 0.36, 6.52, -4.4, 0.26, 0.36, 6.8, '#e8b339', 0.05, 0.35, 0.45);
    m.box(craneX, 6.22, -3.2, 0.96, 0.42, 0.95, '#3b4958', 0, 0.55, 0.42); // hoist trolley
    m.cyl(craneX, 5.55, -3.2, 0.04, 0.68, '#b8c4d0', 0, 8, 0.85, 0.25); // cable
    m.box(craneX, 5.38, -3.2, 0.22, 0.20, 0.14, '#e8b339', 0.05, 0.4, 0.45); // hook block

    // 1. AGV1 Autonomous Forklift (yaw-oriented chassis, spinning wheels, rotating LiDAR, animated forks)
    const agv = eq.AGV1 || { state: 'PARKED', progress: 0, cargo_confirmed: false };
    const agvX = anim.agvX, agvZ = anim.agvZ, yaw = anim.agvYaw, forkH = anim.forkH;
    m.shadow(agvX, agvZ, 1.85, 1.2);
    // 4 rubber wheels with rotating tread-indicator hub
    const wheelPulse = Math.sin(anim.wheelAngle) > 0 ? '#5d6b78' : '#8d9ca8';
    for (const dx of [-0.46, 0.44]) {
      for (const dz of [-0.48, 0.48]) {
        m.rbox(agvX, agvZ, yaw, dx, 0.02, dz, 0.30, 0.26, 0.16, '#1c2228', 0, 0.05, 0.92);
        m.rbox(agvX, agvZ, yaw, dx, 0.10, dz * 1.05, 0.12, 0.10, 0.06, wheelPulse, 0, 0.7, 0.3);
      }
    }
    m.rbox(agvX, agvZ, yaw, 0.0, 0.17, 0.0, 1.48, 0.46, 0.94, '#ebb634', 0.04, 0.30, 0.44); // safety yellow body
    m.rbox(agvX, agvZ, yaw, -0.58, 0.19, 0.0, 0.34, 0.38, 0.90, '#2e3a46', 0, 0.40, 0.55); // rear counterweight
    m.rbox(agvX, agvZ, yaw, -0.34, 0.63, 0.0, 0.50, 0.44, 0.80, '#364554', 0, 0.35, 0.50); // battery/compute pack
    // Rotating LiDAR turret + status beacon
    const ldx = -0.34 * Math.cos(yaw), ldz = -0.34 * Math.sin(yaw);
    m.cyl(agvX + ldx, 1.07, agvZ + ldz, 0.11, 0.14, '#24303c', 0, 10, 0.5, 0.4, anim.lidarAngle);
    m.cyl(agvX + ldx, 1.21, agvZ + ldz, 0.085, 0.13, statusColor(agv.state), 0.95, 10, 0.1, 0.25);
    // Twin vertical mast + animated carriage + steel forks
    m.rbox(agvX, agvZ, yaw, 0.66, 0.18, -0.28, 0.13, 1.48, 0.11, '#4f5f70', 0, 0.65, 0.38);
    m.rbox(agvX, agvZ, yaw, 0.66, 0.18,  0.28, 0.13, 1.48, 0.11, '#4f5f70', 0, 0.65, 0.38);
    m.rbox(agvX, agvZ, yaw, 0.72, forkH + 0.02, 0.0, 0.09, 0.28, 0.72, '#3a4856', 0, 0.6, 0.4);
    m.rbox(agvX, agvZ, yaw, 1.06, forkH, -0.24, 0.82, 0.065, 0.12, '#c8d4e0', 0, 0.85, 0.25);
    m.rbox(agvX, agvZ, yaw, 1.06, forkH,  0.24, 0.82, 0.065, 0.12, '#c8d4e0', 0, 0.85, 0.25);
    if (agv.cargo_confirmed) {
      m.rbox(agvX, agvZ, yaw, 1.08, forkH + 0.065, 0.0, 0.76, 0.10, 0.76, '#a67f4e', 0, 0.05, 0.85);
      const cx = agvX + 1.08 * Math.cos(yaw), cz = agvZ + 1.08 * Math.sin(yaw);
      m.cyl(cx, forkH + 0.165, cz, 0.25, 0.36, '#62a8eb', 0.05, 14, 0.75, 0.26);
    }

    // 2. M1 Open-Front CNC Cell — Animated X/Y Gantry, Spinning Spindle, Vise Clamps, Workpiece & Cutting Glow
    const m1 = eq.M1 || { state: 'IDLE', progress: 0, phase: 'WAITING' };
    const m1Prog = anim.m1Prog;
    const m1Running = m1.state === 'RUNNING';
    const m1SweepX = m1Running ? Math.sin(m1Prog * Math.PI * 4) * 0.22 : 0;
    const m1SweepZ = m1Running ? Math.cos(m1Prog * Math.PI * 3) * 0.14 : 0;
    const m1SpindleY = m1Running ? 1.56 - 0.36 * Math.sin(m1Prog * Math.PI) : 1.88;
    // Overhead X-bridge + carriage inside the open CNC bay
    m.box(-5.98, 2.38, -0.82 + m1SweepZ, 1.95, 0.16, 0.22, '#7d8e9e', 0, 0.7, 0.32);
    m.box(-5.98 + m1SweepX, m1SpindleY + 0.38, -0.82 + m1SweepZ, 0.54, 0.34, 0.44, '#4b5e70', 0, 0.55, 0.4);
    // Spinning CNC spindle + golden carbide cutter
    m.cyl(-5.98 + m1SweepX, m1SpindleY, -0.82 + m1SweepZ, 0.11, 0.40, '#e3ebf2', 0, 12, 0.92, 0.18, anim.spindleAngle);
    m.cyl(-5.98 + m1SweepX, m1SpindleY - 0.20, -0.82 + m1SweepZ, 0.048, 0.20, '#f0be40', m1Running ? 0.25 : 0, 8, 0.90, 0.20, anim.spindleAngle * 2);
    // Interior CNC worklight bar
    m.box(-5.98, 2.74, -0.82, 1.65, 0.06, 0.18, '#eef7ff', m1Running ? 0.95 : 0.35, 0.1, 0.2);
    // Animated hydraulic vise jaws (clamped tight during MACHINING, open when IDLE)
    const jawOffset = m1.current_job ? 0.30 : 0.46;
    m.box(-5.98 - jawOffset, 0.94, -0.82, 0.10, 0.22, 0.44, '#d9a436', 0, 0.5, 0.4);
    m.box(-5.98 + jawOffset, 0.94, -0.82, 0.10, 0.22, 0.44, '#d9a436', 0, 0.5, 0.4);
    // Side rotating ATC tool magazine drum
    m.cyl(-7.52, 1.48, -1.05, 0.36, 0.92, '#78899a', 0, 12, 0.65, 0.35, anim.spindleAngle * 0.15);
    if (m1.current_job) {
      m.cyl(-5.98, 0.94, -0.82, 0.25, 0.34, '#58a6ff', m1Running ? 0.18 : 0.04, 14, 0.78, 0.24);
      if (m1Running && m1SpindleY < 1.38) {
        // Animated machining spark / coolant mist glow at contact point
        const sp = 0.55 + 0.45 * Math.sin(animSec * 22.0);
        m.box(-5.98 + m1SweepX, 1.26, -0.82 + m1SweepZ, 0.14, 0.10, 0.14, '#ffdc75', sp, 0.1, 0.2);
      }
    }
    // M1 Stack light tower
    m.cyl(-3.72, 0.18, -1.92, 0.055, 2.92, '#6c7c8c', 0, 8, 0.6, 0.4);
    m.cyl(-3.72, 3.10, -1.92, 0.12, 0.28, statusColor(m1.state), 0.95, 10, 0.1, 0.25);

    // 3. Animated Rollers on BUF1 & Outfeed Conveyors (spin only when running & unblocked!)
    const buf = eq.BUF1 || { queue_occupancy: 0, state: 'CLEAR' };
    const rShift = (anim.rollerPhase % 1.0) * 0.34;
    for (let i = 0; i < 20; i++) {
      const rx = -3.32 + i * 0.34 + rShift;
      if (rx > 3.35) continue;
      const bright = i % 2 === 0;
      m.box(rx, 0.80, -0.5, 0.14, 0.065, 1.36, bright ? '#b8c6d4' : '#738494', 0, 0.78, 0.28);
    }
    const rShiftOut = (anim.outRollerPhase % 1.0) * 0.36;
    for (let i = 0; i < 14; i++) {
      const rx = 7.30 + i * 0.36 + rShiftOut;
      if (rx > 12.25) continue;
      const bright = i % 2 === 0;
      m.box(rx, 0.80, -0.5, 0.14, 0.065, 1.36, bright ? '#b8c6d4' : '#738494', 0, 0.78, 0.28);
    }

    // BUF1 6-Zone FIFO Workpieces + Zone Photoeye LEDs
    const visibleQueued = Math.min(6, Number(buf.queue_occupancy) || 0);
    for (let s = 0; s < 6; s++) {
      const targetX = 2.6 - s * 1.04;
      const occupied = s < visibleQueued;
      const ledCol = occupied ? (buf.state === 'BLOCKED' ? '#f85149' : '#e8b339') : '#455464';
      m.box(targetX, 0.90, 0.34, 0.11, 0.09, 0.09, ledCol, occupied ? 0.92 : 0.05, 0.2, 0.3);
      if (occupied) {
        const wx = anim.bufSlotsX ? anim.bufSlotsX[s] : targetX;
        m.box(wx, 0.87, -0.5, 0.68, 0.08, 0.68, '#a67f4e', 0, 0.05, 0.85);
        m.cyl(wx, 0.95, -0.5, 0.24, 0.33, buf.state === 'BLOCKED' ? '#e8b339' : '#58a6ff', 0.05, 14, 0.76, 0.26);
      }
    }

    // 4. M2 Hydraulic Assembly Press — Reciprocating Ram, Safety Light Curtains, 2-Part Assembly Mating
    const m2 = eq.M2 || { state: 'IDLE', progress: 0 };
    const m2Prog = anim.m2Prog;
    const stroke = (m2.state === 'RUNNING' || m2.state === 'FAULTED') ? Math.sin(m2Prog * Math.PI) : 0;
    const m2RamY = 2.12 - 0.68 * stroke;
    // Polished hydraulic piston rod + heavy upper ram platen
    m.cyl(5.5, m2RamY + 0.36, -0.5, 0.23, Math.max(0.15, 3.04 - (m2RamY + 0.36)), '#e3ebf2', 0, 14, 0.95, 0.15);
    m.box(5.5, m2RamY, -0.5, 1.50, 0.36, 1.12, m2.state === 'FAULTED' ? '#d94848' : '#b8c5d2', m2.state === 'FAULTED' ? 0.22 : 0, 0.55, 0.38);
    m.box(5.5, m2RamY + 0.04, 0.07, 1.42, 0.08, 0.03, m2.state === 'FAULTED' ? '#ff6b6b' : '#e8b339', 0.15, 0.2, 0.4);
    // Safety light curtains (twin glowing columns + thin beam when sensors on)
    const curtainCol = m2.state === 'FAULTED' ? '#f85149' : '#3fb950';
    m.box(3.86, 0.42, 0.48, 0.09, 1.95, 0.09, curtainCol, 0.85, 0.2, 0.3);
    m.box(7.14, 0.42, 0.48, 0.09, 1.95, 0.09, curtainCol, 0.85, 0.2, 0.3);
    if (m2.current_job) {
      // Lower machined blue housing seated on die anvil
      m.cyl(5.5, 0.95, -0.5, 0.26, 0.33, m2.state === 'FAULTED' ? '#f85149' : '#58a6ff', 0.06, 14, 0.78, 0.24);
      // Upper green precision assembly cap descends smoothly with press ram then locks onto housing!
      const capY = m2Prog < 0.5 ? Math.max(1.28, m2RamY - 0.16) : 1.28;
      m.cyl(5.5, capY, -0.5, 0.20, 0.15, '#3fb950', 0.18, 14, 0.65, 0.28);
    }
    const m2Emit = m2.state === 'FAULTED' ? (0.45 + 0.55 * Math.sin(animSec * 8.0)) : 0.95;
    m.cyl(7.28, 0.18, -1.92, 0.055, 2.92, '#6c7c8c', 0, 8, 0.6, 0.4);
    m.cyl(7.28, 3.10, -1.92, 0.12, 0.28, statusColor(m2.state), m2Emit, 10, 0.1, 0.25);

    // 5. QC1 Optical Inspection Arch — Animated Passing 2-Part Assembly & Sweeping Cyan Laser Plane
    const qc = eq.QC1 || { state: 'IDLE', progress: 0 };
    if (qc.state === 'INSPECTING') {
      const scanX = 9.4 + 1.6 * anim.qcProg;
      m.box(scanX, 0.87, -0.5, 0.66, 0.08, 0.66, '#a67f4e', 0, 0.05, 0.85);
      m.cyl(scanX, 0.95, -0.5, 0.24, 0.33, '#58a6ff', 0.06, 14, 0.78, 0.24);
      m.cyl(scanX, 1.28, -0.5, 0.19, 0.14, '#3fb950', 0.22, 14, 0.65, 0.28);
      // Sweeping cyan optical laser scan sheet
      const beamZ = -0.5 + Math.sin(animSec * 9.0) * 0.28;
      m.box(10.2, 1.38, beamZ, 0.06, 0.68, 0.05, '#58f0d0', 1.1, 0.1, 0.1);
      m.box(10.2, 1.06, -0.5, 0.05, 0.04, 1.42, '#58f0d0', 1.0, 0.1, 0.1);
    }

    // 5b. Articulated 6-DOF Palletizing Robot Arm (transfers finished assemblies QC1 outfeed -> DSP1)
    const rBaseX = 12.15, rBaseZ = 0.82;
    m.shadow(rBaseX, rBaseZ, 1.15, 1.15);
    // Floor safety perimeter around robot cell
    m.box(rBaseX, 0.012, rBaseZ, 1.38, 0.006, 1.38, '#2d3742', 0, 0.1, 0.8);
    m.box(rBaseX, 0.015, rBaseZ + 0.68, 1.38, 0.005, 0.06, '#e8b339', 0.08, 0.1, 0.6);
    m.box(rBaseX, 0.015, rBaseZ - 0.68, 1.38, 0.005, 0.06, '#e8b339', 0.08, 0.1, 0.6);
    // Pedestal & rotating waist turret
    m.cyl(rBaseX, 0.02, rBaseZ, 0.42, 0.48, '#364554', 0, 14, 0.55, 0.42);
    m.cyl(rBaseX, 0.50, rBaseZ, 0.30, 0.34, '#e66c24', 0.04, 14, 0.45, 0.38, anim.robotYaw);
    // Kinematic joints driven strictly by real QC1/DSP1 transfer phase (parked when idle)
    const rp = anim.robotPhase; // 0 = parked/pick-ready, 0..0.5 = pick & lift, 0.5..1.0 = place at DSP1
    const rYaw = anim.robotYaw;
    const reach = anim.robotActive ? (0.85 + 0.45 * Math.sin(rp * Math.PI)) : 0.72;
    const liftY = anim.robotActive ? (1.42 + 0.45 * Math.sin(rp * Math.PI)) : 1.72;
    const pShoulder = [rBaseX, 0.84, rBaseZ];
    const pElbow = [
      rBaseX + Math.cos(rYaw) * (reach * 0.48),
      liftY + 0.42,
      rBaseZ + Math.sin(rYaw) * (reach * 0.48),
    ];
    const pWrist = [
      rBaseX + Math.cos(rYaw) * reach,
      liftY - 0.12,
      rBaseZ + Math.sin(rYaw) * reach,
    ];
    m.beam(pShoulder, pElbow, 0.22, '#e66c24', 0.04, 0.42, 0.38);
    m.cyl(pElbow[0], pElbow[1] - 0.12, pElbow[2], 0.15, 0.24, '#2d3945', 0, 12, 0.6, 0.35);
    m.beam(pElbow, pWrist, 0.17, '#f07c32', 0.04, 0.42, 0.38);
    // Wrist + twin-finger parallel gripper
    m.cyl(pWrist[0], pWrist[1] - 0.18, pWrist[2], 0.11, 0.20, '#364554', 0, 10, 0.7, 0.3);
    const holdingPart = anim.robotActive && rp > 0.22 && rp < 0.82;
    const fingerGap = holdingPart ? 0.22 : 0.32;
    m.box(pWrist[0] - fingerGap * 0.5, pWrist[1] - 0.36, pWrist[2], 0.05, 0.20, 0.12, '#cfdbe6', 0, 0.85, 0.22);
    m.box(pWrist[0] + fingerGap * 0.5, pWrist[1] - 0.36, pWrist[2], 0.05, 0.20, 0.12, '#cfdbe6', 0, 0.85, 0.22);
    if (holdingPart) {
      // Synchronized 2-part finished assembly gripped inside twin fingers!
      m.cyl(pWrist[0], pWrist[1] - 0.54, pWrist[2], 0.21, 0.28, '#58a6ff', 0.06, 12, 0.76, 0.25);
      m.cyl(pWrist[0], pWrist[1] - 0.26, pWrist[2], 0.16, 0.12, '#3fb950', 0.18, 12, 0.65, 0.28);
    }

    // 6. DSP1 Finished Goods Pallet Stack
    const dsp = eq.DSP1 || { dispatched_count: 0 };
    const stacks = Math.min(12, Math.ceil((Number(dsp.dispatched_count) || 0) / 6));
    for (let i = 0; i < stacks; i++) {
      const col = i % 3;
      const row = Math.floor(i / 3) % 2;
      const layer = Math.floor(i / 6);
      const dx = 13.0 + col * 0.84;
      const dz = 0.55 + row * 1.15;
      const dy = 0.23 + layer * 0.54;
      m.box(dx, dy, dz, 0.70, 0.08, 0.70, '#a67f4e', 0, 0.05, 0.85);
      m.cyl(dx, dy + 0.08, dz, 0.23, 0.31, '#58a6ff', 0.04, 12, 0.75, 0.26);
      m.cyl(dx, dy + 0.39, dz, 0.18, 0.13, '#3fb950', 0.08, 12, 0.65, 0.28);
    }

    // 7. Crisp Sensor & Photoeye Laser Overlay (when Sensors: ON)
    if (showSensors) {
      // Photoeye laser beams across all 6 BUF1 zones + QC1
      for (let s = 0; s < 6; s++) {
        const wx = 2.6 - s * 1.04;
        const hit = s < visibleQueued;
        m.box(wx, 0.94, -0.5, 0.035, 0.035, 1.56, hit ? '#ff8b3d' : '#40f5d8', 1.05, 0.1, 0.1);
      }
      // AGV LiDAR safety ring
      const lCol = agv.state === 'PARKED' ? '#40f5d8' : '#ffcf48';
      m.box(agvX, 0.12, agvZ + 1.05, 2.3, 0.04, 0.05, lCol, 0.95, 0.1, 0.1);
      m.box(agvX, 0.12, agvZ - 1.05, 2.3, 0.04, 0.05, lCol, 0.95, 0.1, 0.1);
      m.box(agvX - 1.15, 0.12, agvZ, 0.05, 0.04, 2.1, lCol, 0.95, 0.1, 0.1);
      m.box(agvX + 1.15, 0.12, agvZ, 0.05, 0.04, 2.1, lCol, 0.95, 0.1, 0.1);
      // Station presence beacons
      for (const e of EQUIP_LAYOUT) {
        const st = eq[e.id];
        const on = Boolean(st?.sensor_present);
        const sx = e.id === 'AGV1' ? agvX : e.x;
        const sz = e.id === 'AGV1' ? agvZ : e.z;
        m.cyl(sx, 0.08, sz + 1.38, 0.12, 0.28, on ? '#40f5d8' : '#536270', on ? 1.0 : 0.15, 10, 0.2, 0.2);
      }
    }

    return m;
  }

  class WebGLBackend {
    constructor(canvas, preferWebGL2 = true) {
      this.canvas = canvas;
      const opts = { alpha: false, antialias: true, depth: true, powerPreference: 'high-performance', preserveDrawingBuffer: true };
      let gl = null;
      let kind = 'WebGL1';
      if (preferWebGL2) {
        gl = canvas.getContext('webgl2', opts);
        if (gl) kind = 'WebGL2';
      }
      if (!gl) gl = canvas.getContext('webgl', opts) || canvas.getContext('experimental-webgl', opts);
      if (!gl) throw new Error('WebGL context creation returned null');
      this.gl = gl;
      this.kind = kind;
      this.software = false;
      const dbg = gl.getExtension('WEBGL_debug_renderer_info');
      this.gpuRenderer = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
      this.gpuVendor = dbg ? gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR);
      this._initPipeline();
    }

    _initPipeline() {
      const gl = this.gl;
      const vertSrc = `
        precision highp float;
        attribute vec3 aPos;
        attribute vec3 aNorm;
        attribute vec3 aRgb;
        attribute float aEmit;
        attribute float aMetal;
        attribute float aRough;
        uniform mat4 uVP;
        uniform vec3 uEye;
        varying vec3 vNorm;
        varying vec3 vRgb;
        varying vec3 vWorld;
        varying float vEmit;
        varying float vMetal;
        varying float vRough;
        varying float vDist;
        void main() {
          gl_Position = uVP * vec4(aPos, 1.0);
          vWorld = aPos;
          vNorm = aNorm;
          vRgb = aRgb;
          vEmit = aEmit;
          vMetal = aMetal;
          vRough = aRough;
          vDist = length(aPos - uEye);
        }`;
      const fragSrc = `
        precision highp float;
        varying vec3 vNorm;
        varying vec3 vRgb;
        varying vec3 vWorld;
        varying float vEmit;
        varying float vMetal;
        varying float vRough;
        varying float vDist;
        uniform vec3 uEye;
        uniform float uAmbient;
        uniform float uNight;
        uniform vec3 uFogColor;
        void main() {
          vec3 N = normalize(vNorm);
          vec3 V = normalize(uEye - vWorld);

          // Studio industrial 3-point lighting: key sun/high-bay + cool sky fill + warm bounce
          vec3 L1 = normalize(vec3(-0.40, 0.86, 0.34));
          vec3 L2 = normalize(vec3(0.52, 0.56, -0.64));
          float d1 = max(dot(N, L1), 0.0) * mix(0.62, 0.28, uNight);
          float d2 = max(dot(N, L2), 0.0) * mix(0.22, 0.12, uNight);

          // Real 5-bay overhead LED spotlight pools (vivid in Night Shift, subtle lift in Day Shift)
          float spotSum = 0.0;
          for (int i = 0; i < 5; i++) {
            float bx = -12.0 + float(i) * 6.0;
            vec3 toL = vec3(bx, 7.3, -1.2) - vWorld;
            float dist2 = dot(toL, toL) + 4.0;
            vec3 Ld = normalize(toL);
            float cone = smoothstep(0.35, 0.92, dot(-Ld, vec3(0.0, -1.0, 0.0)));
            float ndl = max(dot(N, Ld), 0.0);
            spotSum += (ndl * cone * 28.0) / dist2;
          }
          vec3 spotLight = vec3(0.92, 0.97, 1.05) * spotSum * mix(0.10, 0.86, uNight);

          // Procedural subtle concrete tile modulation on floor (y ~ 0)
          vec3 albedo = vRgb;
          if (abs(vWorld.y) < 0.03 && N.y > 0.9) {
            vec2 tile = fract(vWorld.xz * 0.5);
            float seam = smoothstep(0.0, 0.03, tile.x) * smoothstep(0.0, 0.03, tile.y);
            albedo *= mix(0.91, 1.02, seam);
          }

          // Hemisphere sky/ground tint + grounded ambient occlusion near floor
          vec3 hemi = mix(vec3(0.84, 0.87, 0.92), vec3(1.04, 1.07, 1.12), N.y * 0.5 + 0.5);
          float ao = mix(0.78, 1.0, clamp(vWorld.y / 0.38, 0.0, 1.0));

          // Metallic Blinn-Phong specular + Fresnel edge rim for crisp machine silhouettes
          vec3 H1 = normalize(L1 + V);
          float shininess = mix(96.0, 14.0, clamp(vRough, 0.05, 1.0));
          float specPow = pow(max(dot(N, H1), 0.0), shininess);
          float specStr = mix(0.12, 0.72, vMetal) * mix(1.0, 0.45, uNight);
          vec3 specCol = mix(vec3(1.0), albedo * 1.25, vMetal) * (specPow * specStr);

          float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.0) * mix(0.14, 0.24, vMetal);
          vec3 rimCol = mix(vec3(0.65, 0.80, 0.98), vec3(0.35, 0.62, 0.92), uNight) * fresnel;

          vec3 col = albedo * ((uAmbient + d1 + d2) * hemi + spotLight) * ao
                   + specCol
                   + rimCol
                   + albedo * vEmit * mix(0.82, 1.18, uNight);

          float fog = clamp((vDist - 40.0) / 76.0, 0.0, 0.24);
          col = mix(col, uFogColor, fog);
          // Mild filmic highlight rolloff
          col = pow(clamp(col / (col + vec3(0.32)) * 1.24, 0.0, 1.0), vec3(1.06));
          gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
        }`;

      const compile = (type, src) => {
        const sh = gl.createShader(type);
        gl.shaderSource(sh, src);
        gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
          const log = gl.getShaderInfoLog(sh) || 'Shader compile error';
          gl.deleteShader(sh);
          throw new Error(log);
        }
        return sh;
      };

      const vs = compile(gl.VERTEX_SHADER, vertSrc);
      const fs = compile(gl.FRAGMENT_SHADER, fragSrc);
      const prog = gl.createProgram();
      gl.attachShader(prog, vs);
      gl.attachShader(prog, fs);
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
        const log = gl.getProgramInfoLog(prog) || 'Program link error';
        gl.deleteProgram(prog);
        throw new Error(log);
      }
      gl.deleteShader(vs);
      gl.deleteShader(fs);

      this.program = prog;
      this.staticBuf = gl.createBuffer();
      this.dynamicBuf = gl.createBuffer();
      this.staticCount = 0;
      this.dynamicCount = 0;

      this.locPos = gl.getAttribLocation(prog, 'aPos');
      this.locNorm = gl.getAttribLocation(prog, 'aNorm');
      this.locRgb = gl.getAttribLocation(prog, 'aRgb');
      this.locEmit = gl.getAttribLocation(prog, 'aEmit');
      this.locMetal = gl.getAttribLocation(prog, 'aMetal');
      this.locRough = gl.getAttribLocation(prog, 'aRough');
      this.uVP = gl.getUniformLocation(prog, 'uVP');
      this.uEye = gl.getUniformLocation(prog, 'uEye');
      this.uAmbient = gl.getUniformLocation(prog, 'uAmbient');
      this.uNight = gl.getUniformLocation(prog, 'uNight');
      this.uFogColor = gl.getUniformLocation(prog, 'uFogColor');

      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.enable(gl.CULL_FACE);
      gl.cullFace(gl.BACK);
    }

    uploadStatic(floatArr) {
      const gl = this.gl;
      gl.bindBuffer(gl.ARRAY_BUFFER, this.staticBuf);
      gl.bufferData(gl.ARRAY_BUFFER, floatArr, gl.STATIC_DRAW);
      this.staticCount = floatArr.length / STRIDE_FLOATS;
    }

    uploadDynamic(floatArr) {
      const gl = this.gl;
      gl.bindBuffer(gl.ARRAY_BUFFER, this.dynamicBuf);
      gl.bufferData(gl.ARRAY_BUFFER, floatArr, gl.DYNAMIC_DRAW);
      this.dynamicCount = floatArr.length / STRIDE_FLOATS;
    }

    _bindAttribs(buf) {
      const gl = this.gl;
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.enableVertexAttribArray(this.locPos);
      gl.vertexAttribPointer(this.locPos, 3, gl.FLOAT, false, STRIDE_BYTES, 0);
      gl.enableVertexAttribArray(this.locNorm);
      gl.vertexAttribPointer(this.locNorm, 3, gl.FLOAT, false, STRIDE_BYTES, 12);
      gl.enableVertexAttribArray(this.locRgb);
      gl.vertexAttribPointer(this.locRgb, 3, gl.FLOAT, false, STRIDE_BYTES, 24);
      gl.enableVertexAttribArray(this.locEmit);
      gl.vertexAttribPointer(this.locEmit, 1, gl.FLOAT, false, STRIDE_BYTES, 36);
      gl.enableVertexAttribArray(this.locMetal);
      gl.vertexAttribPointer(this.locMetal, 1, gl.FLOAT, false, STRIDE_BYTES, 40);
      gl.enableVertexAttribArray(this.locRough);
      gl.vertexAttribPointer(this.locRough, 1, gl.FLOAT, false, STRIDE_BYTES, 44);
    }

    draw(w, h, vp, eye, nightMode) {
      const gl = this.gl;
      if (gl.isContextLost()) return;
      if (this.canvas.width !== w || this.canvas.height !== h) {
        this.canvas.width = w;
        this.canvas.height = h;
      }
      gl.viewport(0, 0, w, h);
      const bg = nightMode ? [0.03, 0.05, 0.085] : [0.15, 0.20, 0.27];
      gl.clearColor(bg[0], bg[1], bg[2], 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

      gl.useProgram(this.program);
      gl.uniformMatrix4fv(this.uVP, false, vp);
      gl.uniform3fv(this.uEye, eye);
      gl.uniform1f(this.uAmbient, nightMode ? 0.15 : 0.33);
      gl.uniform1f(this.uNight, nightMode ? 1.0 : 0.0);
      gl.uniform3fv(this.uFogColor, bg);

      if (this.staticCount > 0) {
        this._bindAttribs(this.staticBuf);
        gl.drawArrays(gl.TRIANGLES, 0, this.staticCount);
      }
      if (this.dynamicCount > 0) {
        this._bindAttribs(this.dynamicBuf);
        gl.drawArrays(gl.TRIANGLES, 0, this.dynamicCount);
      }
    }

    dispose() {
      const gl = this.gl;
      if (this.staticBuf) gl.deleteBuffer(this.staticBuf);
      if (this.dynamicBuf) gl.deleteBuffer(this.dynamicBuf);
      if (this.program) gl.deleteProgram(this.program);
    }
  }

  class Software2DBackend {
    constructor(canvas) {
      this.canvas = canvas;
      const ctx = canvas.getContext('2d', { alpha: false });
      if (!ctx) throw new Error('2D software canvas context unavailable on fresh canvas');
      this.ctx = ctx;
      this.kind = 'Software2D';
      this.software = true;
      this.gpuRenderer = 'CPU Painter Fallback (2D Canvas)';
      this.gpuVendor = 'Software';
      this.staticVerts = new Float32Array(0);
      this.dynamicVerts = new Float32Array(0);
      this.staticCount = 0;
      this.dynamicCount = 0;
    }

    uploadStatic(arr) {
      this.staticVerts = arr;
      this.staticCount = arr.length / STRIDE_FLOATS;
    }

    uploadDynamic(arr) {
      this.dynamicVerts = arr;
      this.dynamicCount = arr.length / STRIDE_FLOATS;
    }

    draw(w, h, vp, eye, nightMode) {
      const ctx = this.ctx;
      if (this.canvas.width !== w || this.canvas.height !== h) {
        this.canvas.width = w;
        this.canvas.height = h;
      }
      ctx.fillStyle = nightMode ? '#080c15' : '#263345';
      ctx.fillRect(0, 0, w, h);

      const light = norm([-0.40, 0.86, 0.34]);
      const ambient = nightMode ? 0.24 : 0.52;
      const groundTris = [];
      const sceneTris = [];
      const triStep = STRIDE_FLOATS * 3;

      const pushVerts = (v) => {
        for (let i = 0; i < v.length; i += triStep) {
          const i1 = i + STRIDE_FLOATS;
          const i2 = i + STRIDE_FLOATS * 2;
          const a = [v[i], v[i + 1], v[i + 2]];
          const b = [v[i1], v[i1 + 1], v[i1 + 2]];
          const c = [v[i2], v[i2 + 1], v[i2 + 2]];
          const mid = [(a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3];
          const n = [v[i + 3], v[i + 4], v[i + 5]];
          if (dot(n, sub(eye, mid)) <= 0.001) continue;
          const q0 = projectPoint(vp, a, w, h);
          const q1 = projectPoint(vp, b, w, h);
          const q2 = projectPoint(vp, c, w, h);
          if (!q0 || !q1 || !q2) continue;
          if (Math.max(q0.x, q1.x, q2.x) < 0 || Math.min(q0.x, q1.x, q2.x) > w ||
              Math.max(q0.y, q1.y, q2.y) < 0 || Math.min(q0.y, q1.y, q2.y) > h) continue;
          const diff = Math.max(0, dot(n, light)) * (nightMode ? 0.42 : 0.72);
          const em = v[i + 9];
          const metal = v[i + 10];
          const shade = ambient + diff + em * (nightMode ? 1.0 : 0.78) + metal * 0.08;
          const r = Math.round(clamp(v[i + 6] * shade, 0, 1) * 255);
          const g = Math.round(clamp(v[i + 7] * shade, 0, 1) * 255);
          const bl = Math.round(clamp(v[i + 8] * shade, 0, 1) * 255);
          const maxY = Math.max(a[1], b[1], c[1]);
          const tri = { z: (q0.depth + q1.depth + q2.depth) / 3, maxY, q0, q1, q2, fill: `rgb(${r},${g},${bl})` };
          if (maxY <= 0.025) groundTris.push(tri);
          else sceneTris.push(tri);
        }
      };

      pushVerts(this.staticVerts);
      pushVerts(this.dynamicVerts);
      groundTris.sort((a, b) => (a.maxY - b.maxY) || (b.z - a.z));
      sceneTris.sort((a, b) => b.z - a.z);
      const tris = groundTris.concat(sceneTris);

      for (let i = 0; i < tris.length; i++) {
        const t = tris[i];
        ctx.beginPath();
        ctx.moveTo(t.q0.x, t.q0.y);
        ctx.lineTo(t.q1.x, t.q1.y);
        ctx.lineTo(t.q2.x, t.q2.y);
        ctx.closePath();
        ctx.fillStyle = t.fill;
        ctx.fill();
      }
    }

    dispose() {}
  }

  class FactoryViewport {
    constructor(container, options = {}) {
      this.container = container;
      this.onSelect = options.onSelect || (() => {});
      this.quality = options.quality || 'balanced';
      this.showGrid = true;
      this.showLabels = true;
      this.showSensors = false;
      this._nightMode = false;
      this.selectedId = 'M2';
      this.plantState = null;
      this.errors = [];
      this.camera = { azimuth: 0.34, elevation: 0.34, distance: 29, center: [0, 1.4, 0] };
      this._camTarget = null;
      this.vpMatrix = null;
      this.frameCount = 0;
      this.fps = 0;
      this.frameMs = 0;
      this._fpsFrames = 0;
      this._fpsTimer = performance.now();
      this._rafId = null;
      this._keys = new Set();

      // 60 FPS continuous mechanical animation & dead-reckoning state
      this.anim = {
        agvX: -11.6, agvZ: 2.2, agvYaw: 0.0, forkH: 0.22,
        wheelAngle: 0, lidarAngle: 0, spindleAngle: 0,
        rollerPhase: 0, outRollerPhase: 0, cranePhase: 0,
        m1Prog: 0, m2Prog: 0, qcProg: 0,
        robotPhase: 0, robotActive: false, robotYaw: -1.35, lastDispatched: 0,
        bufSlotsX: [-2.6, -2.6, -2.6, -2.6, -2.6, -2.6],
        lastSimMin: 0,
      };

      this.labelLayer = document.createElement('div');
      this.labelLayer.className = 'vp-labels';
      this.container.appendChild(this.labelLayer);
      this.labels = new Map();
      for (const eq of EQUIP_LAYOUT) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'vp-label';
        btn.dataset.eq = eq.id;
        btn.textContent = eq.id;
        btn.addEventListener('click', () => this.selectEquipment(eq.id));
        this.labelLayer.appendChild(btn);
        this.labels.set(eq.id, btn);
      }

      this.initBackend(Boolean(options.forceSoftware));
      this._bindControls();
      this._startLoop();
    }

    get nightMode() { return this._nightMode; }
    set nightMode(v) {
      const nv = Boolean(v);
      if (this._nightMode !== nv) {
        this._nightMode = nv;
        if (this.backend) this.rebuildStatic();
      }
    }

    _freshCanvas() {
      if (this.canvas && this.canvas.parentNode) this.canvas.parentNode.removeChild(this.canvas);
      const c = document.createElement('canvas');
      c.className = 'vp-canvas';
      c.tabIndex = 0;
      c.setAttribute('aria-label', '3D Factory Production Line Viewport');
      this.container.insertBefore(c, this.labelLayer);
      this.canvas = c;
      this._bindCanvasEvents(c);
      return c;
    }

    initBackend(forceSoftware = false) {
      if (this.backend) {
        try { this.backend.dispose(); } catch (_) {}
      }
      if (!forceSoftware) {
        const c = this._freshCanvas();
        try {
          this.backend = new WebGLBackend(c, true);
          this._bindContextLoss(c);
          this.rebuildStatic();
          return;
        } catch (err) {
          this.errors.push(`WebGL init failed: ${err.message}; switching to clean Software 2D canvas.`);
        }
      }
      const fresh = this._freshCanvas();
      this.backend = new Software2DBackend(fresh);
      this.rebuildStatic();
    }

    _bindContextLoss(canvas) {
      canvas.addEventListener('webglcontextlost', (e) => {
        e.preventDefault();
        this.errors.push('WebGL context lost — awaiting restore or software fallback.');
        setTimeout(() => {
          if (this.backend && !this.backend.software && this.backend.gl.isContextLost()) {
            this.initBackend(true);
          }
        }, 1800);
      });
      canvas.addEventListener('webglcontextrestored', () => {
        try {
          this.backend._initPipeline();
          this.rebuildStatic();
        } catch (err) {
          this.errors.push(`Context restore failed: ${err.message}`);
          this.initBackend(true);
        }
      });
    }

    rebuildStatic() {
      const mesh = buildStaticFactory(this.showGrid, this._nightMode);
      this.staticParts = mesh.parts;
      this.backend.uploadStatic(mesh.toFloat32());
    }

    setPlantState(plant) {
      this.plantState = plant;
      const eq = plant?.equipment || {};
      if (eq.M1) this.anim.m1Prog = Number(eq.M1.progress || 0);
      if (eq.M2) this.anim.m2Prog = Number(eq.M2.progress || 0);
      if (eq.QC1) this.anim.qcProg = Number(eq.QC1.progress || 0);
    }

    selectEquipment(id) {
      this.selectedId = id;
      for (const [k, el] of this.labels.entries()) el.classList.toggle('selected', k === id);
      this.onSelect(id);
    }

    setPreset(name) {
      const presets = {
        isometric: { azimuth: 0.34, elevation: 0.34, distance: 29, center: [0, 1.4, 0] },
        top:       { azimuth: 0.0,  elevation: 1.48, distance: 35, center: [0, 0.5, 0] },
        front:     { azimuth: 0.0,  elevation: 0.14, distance: 28, center: [0, 1.6, 0] },
        side:      { azimuth: 1.54, elevation: 0.24, distance: 25, center: [0, 1.5, 0] },
        fit:       { azimuth: 0.26, elevation: 0.42, distance: 33, center: [0, 1.2, 0] },
      };
      const p = presets[name] || presets.isometric;
      this._camTarget = { azimuth: p.azimuth, elevation: p.elevation, distance: p.distance, center: [...p.center] };
    }

    focusSelected() {
      const meta = EQUIP_LAYOUT.find((e) => e.id === this.selectedId);
      if (!meta) return;
      const fx = this.selectedId === 'AGV1' ? this.anim.agvX : meta.x;
      const fz = this.selectedId === 'AGV1' ? this.anim.agvZ : meta.z;
      this._camTarget = { azimuth: 0.36, elevation: 0.26, distance: 10.5, center: [fx, 1.45, fz] };
    }

    setQuality(q) { this.quality = q; }

    getDiagnostics() {
      return {
        backend: this.backend?.kind || 'NONE',
        software: Boolean(this.backend?.software),
        gpu_renderer: this.backend?.gpuRenderer || 'N/A',
        gpu_vendor: this.backend?.gpuVendor || 'N/A',
        fps: this.fps,
        frame_ms: Number(this.frameMs.toFixed(2)),
        frame_count: this.frameCount,
        static_triangles: Math.round((this.backend?.staticCount || 0) / 3),
        dynamic_triangles: Math.round((this.backend?.dynamicCount || 0) / 3),
        canvas_width: this.canvas?.width || 0,
        canvas_height: this.canvas?.height || 0,
        quality: this.quality,
        errors: this.errors.slice(-5),
      };
    }

    _stepAnimation(dt) {
      const a = this.anim;
      const eq = this.plantState?.equipment || {};
      const m1 = eq.M1 || { state: 'IDLE', progress: 0 };
      const m2 = eq.M2 || { state: 'IDLE', progress: 0 };
      const buf = eq.BUF1 || { state: 'CLEAR', queue_occupancy: 0 };
      const qc = eq.QC1 || { state: 'IDLE', progress: 0 };
      const agv = eq.AGV1 || { state: 'PARKED', progress: 0 };

      const lineActive = m1.state === 'RUNNING' || m2.state === 'RUNNING' || qc.state === 'INSPECTING' || agv.state !== 'PARKED';
      const speedMult = clamp(Number(this.plantState?.sim_speed || 1), 0.5, 6);

      // Smooth 60 FPS dead-reckoning between backend polls (frozen if faulted/idle)
      if (m1.state === 'RUNNING') {
        a.spindleAngle += dt * 14.0;
        a.m1Prog = clamp(a.m1Prog + dt * 0.04 * speedMult, 0, 1);
      }
      if (m2.state === 'RUNNING') {
        a.m2Prog = clamp(a.m2Prog + dt * 0.03 * speedMult, 0, 1);
      }
      if (qc.state === 'INSPECTING') {
        a.qcProg = clamp(a.qcProg + dt * 0.08 * speedMult, 0, 1);
      }
      // Conveyor rollers rotate only when unblocked & active
      if (lineActive && buf.state !== 'BLOCKED') {
        a.rollerPhase += dt * 1.6 * Math.min(2.5, speedMult);
      }
      if (m2.state === 'RUNNING' || qc.state === 'INSPECTING') {
        a.outRollerPhase += dt * 1.8 * Math.min(2.5, speedMult);
      }
      if (lineActive) {
        a.cranePhase += dt * 0.14;
      }

      // AGV target pose + smooth yaw & fork interpolation
      let tx = -11.6, tz = 2.2, tyaw = 0.0, tfork = 0.22;
      if (agv.state === 'APPROACH_PICKUP') {
        tx = -11.6 - 1.35 * agv.progress;
        tz = 2.1;
        tyaw = Math.PI;
        tfork = 0.24;
      } else if (agv.state === 'TRANSPORT_TO_M1') {
        tx = -12.95 + 6.75 * agv.progress;
        tz = 2.1 - 0.85 * agv.progress;
        tyaw = -0.14;
        tfork = 0.46;
      } else if (agv.state === 'RETURN_TO_PARK') {
        tx = -6.2 - 5.4 * agv.progress;
        tz = 1.25 + 0.95 * agv.progress;
        tyaw = Math.PI - 0.16;
        tfork = 0.24;
      }
      const k = 1 - Math.exp(-dt * 10.0);
      const movedDist = Math.hypot(tx - a.agvX, tz - a.agvZ);
      a.agvX = lerp(a.agvX, tx, k);
      a.agvZ = lerp(a.agvZ, tz, k);
      a.agvYaw = lerp(a.agvYaw, tyaw, k);
      a.forkH = lerp(a.forkH, tfork, k);
      a.lidarAngle += dt * (agv.state === 'PARKED' ? 1.5 : 8.0);
      if (movedDist > 0.01 || agv.state !== 'PARKED') a.wheelAngle += dt * 10.0;

      // Smooth BUF1 workpiece slot sliding
      const visibleQ = Math.min(6, Number(buf.queue_occupancy) || 0);
      const bk = 1 - Math.exp(-dt * 8.0);
      for (let i = 0; i < 6; i++) {
        const targetX = 2.6 - i * 1.04;
        if (i < visibleQ) a.bufSlotsX[i] = lerp(a.bufSlotsX[i], targetX, bk);
        else a.bufSlotsX[i] = -3.1; // reset behind M1 exit ready to slide in smoothly
      }

      // Articulated Palletizing Robot kinematics (moves ONLY when QC1/DSP1 has active transfer)
      const dspCount = Number(eq.DSP1?.dispatched_count || 0);
      if (dspCount > a.lastDispatched) {
        a.lastDispatched = dspCount;
        a.robotActive = true;
        a.robotPhase = 0.01;
      } else if (qc.state === 'INSPECTING' && a.qcProg > 0.65 && !a.robotActive) {
        a.robotActive = true;
        a.robotPhase = 0.01;
      }
      if (a.robotActive) {
        a.robotPhase += dt * 0.55 * Math.min(2.5, speedMult);
        if (a.robotPhase >= 1.0) {
          a.robotPhase = 0.0;
          a.robotActive = false;
        }
      }
      const targetRobotYaw = a.robotActive
        ? lerp(-1.52, 0.42, Math.sin(a.robotPhase * Math.PI))
        : -1.20;
      a.robotYaw = lerp(a.robotYaw, targetRobotYaw, 1 - Math.exp(-dt * 9.0));

      // Smooth camera easing toward preset / focus target
      if (this._camTarget) {
        const ck = 1 - Math.exp(-dt * 11.0);
        const t = this._camTarget;
        this.camera.azimuth = lerp(this.camera.azimuth, t.azimuth, ck);
        this.camera.elevation = lerp(this.camera.elevation, t.elevation, ck);
        this.camera.distance = lerp(this.camera.distance, t.distance, ck);
        this.camera.center[0] = lerp(this.camera.center[0], t.center[0], ck);
        this.camera.center[1] = lerp(this.camera.center[1], t.center[1], ck);
        this.camera.center[2] = lerp(this.camera.center[2], t.center[2], ck);
        if (Math.abs(this.camera.azimuth - t.azimuth) < 0.002 &&
            Math.abs(this.camera.elevation - t.elevation) < 0.002 &&
            Math.abs(this.camera.distance - t.distance) < 0.03) {
          this.camera = { azimuth: t.azimuth, elevation: t.elevation, distance: t.distance, center: [...t.center] };
          this._camTarget = null;
        }
      }
    }

    _eye() {
      const c = this.camera;
      const hor = Math.cos(c.elevation) * c.distance;
      return [
        c.center[0] + Math.sin(c.azimuth) * hor,
        c.center[1] + Math.sin(c.elevation) * c.distance,
        c.center[2] + Math.cos(c.azimuth) * hor,
      ];
    }

    _bindCanvasEvents(canvas) {
      let dragging = false, panning = false, moved = false, lx = 0, ly = 0;
      canvas.addEventListener('contextmenu', (e) => e.preventDefault());
      canvas.addEventListener('pointerdown', (e) => {
        this._camTarget = null;
        dragging = true; panning = e.button === 2 || e.shiftKey; moved = false;
        lx = e.clientX; ly = e.clientY;
        canvas.setPointerCapture?.(e.pointerId);
      });
      canvas.addEventListener('pointermove', (e) => {
        if (!dragging) return;
        const dx = e.clientX - lx, dy = e.clientY - ly;
        if (Math.hypot(dx, dy) > 3) moved = true;
        lx = e.clientX; ly = e.clientY;
        if (panning) {
          const panScale = this.camera.distance * 0.0014;
          const ca = Math.cos(this.camera.azimuth), sa = Math.sin(this.camera.azimuth);
          this.camera.center[0] -= (dx * ca) * panScale;
          this.camera.center[2] += (dx * sa) * panScale;
          this.camera.center[1] = clamp(this.camera.center[1] + dy * panScale, 0.2, 8.0);
        } else {
          this.camera.azimuth -= dx * 0.0065;
          this.camera.elevation = clamp(this.camera.elevation + dy * 0.005, 0.08, 1.52);
        }
      });
      const stopDrag = (e) => {
        if (dragging && !moved && this.vpMatrix) {
          const rect = canvas.getBoundingClientRect();
          const px = e.clientX - rect.left, py = e.clientY - rect.top;
          let best = 64, hit = null;
          for (const eq of EQUIP_LAYOUT) {
            const ex = eq.id === 'AGV1' ? this.anim.agvX : eq.x;
            const ez = eq.id === 'AGV1' ? this.anim.agvZ : eq.z;
            const pr = projectPoint(this.vpMatrix, [ex, 1.4, ez], rect.width, rect.height);
            if (!pr) continue;
            const d = Math.hypot(pr.x - px, pr.y - py);
            if (d < best) { best = d; hit = eq.id; }
          }
          if (hit) this.selectEquipment(hit);
        }
        dragging = false; panning = false;
      };
      canvas.addEventListener('pointerup', stopDrag);
      canvas.addEventListener('pointercancel', () => { dragging = false; panning = false; });
      canvas.addEventListener('wheel', (e) => {
        e.preventDefault();
        this._camTarget = null;
        this.camera.distance = clamp(this.camera.distance * Math.exp(e.deltaY * 0.001), 7, 65);
      }, { passive: false });
    }

    _bindControls() {
      window.addEventListener('keydown', (e) => {
        if (/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || '')) return;
        const k = e.key.toLowerCase();
        if (['w', 'a', 's', 'd', 'q', 'e'].includes(k)) { this._camTarget = null; this._keys.add(k); }
        if (k === '+' || k === '=') { this._camTarget = null; this.camera.distance = clamp(this.camera.distance - 2, 7, 65); }
        if (k === '-') { this._camTarget = null; this.camera.distance = clamp(this.camera.distance + 2, 7, 65); }
        if (k === 'r') this.setPreset('isometric');
      });
      window.addEventListener('keyup', (e) => this._keys.delete(e.key.toLowerCase()));
    }

    _updateLabels(w, h) {
      this.labelLayer.style.display = this.showLabels ? 'block' : 'none';
      if (!this.showLabels || !this.vpMatrix) return;
      const eqMap = this.plantState?.equipment || {};
      for (const eq of EQUIP_LAYOUT) {
        const el = this.labels.get(eq.id);
        const lx = eq.id === 'AGV1' ? this.anim.agvX : eq.x;
        const lz = eq.id === 'AGV1' ? this.anim.agvZ : eq.z;
        const p = projectPoint(this.vpMatrix, [lx, eq.labelY, lz], w, h);
        if (!p || p.x < 10 || p.x > w - 10 || p.y < 10 || p.y > h - 10) {
          el.style.opacity = '0'; continue;
        }
        el.style.opacity = '1';
        el.style.left = `${p.x}px`;
        el.style.top = `${p.y}px`;
        const st = eqMap[eq.id]?.state || 'IDLE';
        el.dataset.state = st;
        el.textContent = `${eq.id} · ${st}`;
      }
    }

    _startLoop() {
      let last = performance.now();
      const step = (now) => {
        this._rafId = requestAnimationFrame(step);
        const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
        last = now;
        if (document.hidden || !this.canvas) return;

        if (this._keys.size) {
          const spd = 8.0 * dt;
          const ca = Math.cos(this.camera.azimuth), sa = Math.sin(this.camera.azimuth);
          if (this._keys.has('w')) { this.camera.center[0] -= sa * spd; this.camera.center[2] -= ca * spd; }
          if (this._keys.has('s')) { this.camera.center[0] += sa * spd; this.camera.center[2] += ca * spd; }
          if (this._keys.has('a')) { this.camera.center[0] -= ca * spd; this.camera.center[2] += sa * spd; }
          if (this._keys.has('d')) { this.camera.center[0] += ca * spd; this.camera.center[2] -= sa * spd; }
          if (this._keys.has('q')) { this.camera.center[1] = clamp(this.camera.center[1] - spd, 0.2, 8); }
          if (this._keys.has('e')) { this.camera.center[1] = clamp(this.camera.center[1] + spd, 0.2, 8); }
        }

        this._stepAnimation(dt);

        const rect = this.canvas.getBoundingClientRect();
        if (rect.width < 10 || rect.height < 10) return;

        const dprCap = this.quality === 'low' ? 1.0 : this.quality === 'high' ? 2.0 : 1.5;
        const dpr = Math.min(window.devicePixelRatio || 1, this.backend.software ? 1.0 : dprCap);
        const w = Math.max(1, Math.round(rect.width * dpr));
        const h = Math.max(1, Math.round(rect.height * dpr));

        const t0 = performance.now();
        const eye = this._eye();
        const vp = mat4Mul(mat4Perspective(42 * Math.PI / 180, w / h, 0.1, 180), mat4LookAt(eye, this.camera.center));
        this.vpMatrix = vp;

        const dyn = buildDynamicFactory(this.plantState, this.anim, this.selectedId, this.showSensors, now / 1000);
        this.backend.uploadDynamic(dyn.toFloat32());
        this.backend.draw(w, h, vp, eye, this._nightMode);
        this.frameMs = performance.now() - t0;
        this.frameCount++;

        this._fpsFrames++;
        if (now - this._fpsTimer >= 1000) {
          this.fps = Math.round((this._fpsFrames * 1000) / (now - this._fpsTimer));
          this._fpsFrames = 0;
          this._fpsTimer = now;
        }
        this._updateLabels(rect.width, rect.height);
      };
      this._rafId = requestAnimationFrame(step);
    }

    destroy() {
      if (this._rafId) cancelAnimationFrame(this._rafId);
      if (this.backend) this.backend.dispose();
    }
  }

  window.Team07Viewport = FactoryViewport;
})();
