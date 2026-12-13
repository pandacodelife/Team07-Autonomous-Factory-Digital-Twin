"""Programmatic Node.js verification of factory_renderer.js WebGL fallback & fresh-canvas replacement."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
RENDERER_JS = ROOT / "frontend" / "factory_renderer.js"


def test_renderer_fresh_canvas_fallback_and_geometry():
    script = f"""
    const fs = require('fs');
    const code = fs.readFileSync({json.dumps(str(RENDERER_JS))}, 'utf8');

    let canvasCreated = 0;
    let drawCalls = 0;
    const makeCanvas = () => {{
      canvasCreated++;
      let boundType = null;
      return {{
        _id: canvasCreated,
        className: '',
        tabIndex: 0,
        width: 800,
        height: 600,
        parentNode: null,
        setAttribute() {{}},
        addEventListener() {{}},
        getBoundingClientRect() {{ return {{ width: 800, height: 600, left: 0, top: 0 }}; }},
        getContext(type) {{
          // Enforce real HTML5 Canvas spec: once bound to webgl/webgl2, getContext('2d') returns null!
          if (boundType && boundType !== type) return null;
          if (type === 'webgl2' || type === 'webgl') {{
            boundType = type;
            // Simulate GPU shader compile failure AFTER context creation (the exact V15 bug!)
            return {{
              VERTEX_SHADER: 1, FRAGMENT_SHADER: 2, COMPILE_STATUS: 3, RENDERER: 4, VENDOR: 5,
              getExtension() {{ return null; }},
              getParameter() {{ return 'Simulated-Broken-GPU'; }},
              createShader() {{ return {{}}; }},
              shaderSource() {{}},
              compileShader() {{}},
              getShaderParameter() {{ return false; }},
              getShaderInfoLog() {{ return 'Simulated shader compile error'; }},
              deleteShader() {{}},
            }};
          }}
          if (type === '2d') {{
            boundType = '2d';
            return {{
              fillStyle: '',
              fillRect() {{}},
              beginPath() {{}},
              moveTo() {{}},
              lineTo() {{}},
              closePath() {{}},
              fill() {{ drawCalls++; }},
            }};
          }}
          return null;
        }},
      }};
    }};

    const container = {{
      children: [],
      appendChild(el) {{ el.parentNode = this; this.children.push(el); return el; }},
      insertBefore(el) {{ el.parentNode = this; this.children.unshift(el); return el; }},
      removeChild(el) {{ const i = this.children.indexOf(el); if (i >= 0) this.children.splice(i, 1); }},
    }};

    let rafCb = null;
    global.window = {{ devicePixelRatio: 1, addEventListener() {{}} }};
    global.document = {{
      hidden: false,
      createElement(tag) {{
        if (tag === 'canvas') return makeCanvas();
        return {{ className: '', dataset: {{}}, style: {{}}, textContent: '', addEventListener() {{}}, appendChild() {{}}, classList: {{ toggle() {{}} }} }};
      }},
    }};
    global.performance = {{ now: () => 1000 }};
    global.requestAnimationFrame = (cb) => {{ rafCb = cb; return 1; }};
    global.cancelAnimationFrame = () => {{}};

    eval(code);

    const vp = new window.Team07Viewport(container, {{}});
    vp.setPlantState({{
      equipment: {{
        M1: {{ state: 'RUNNING', progress: 0.5, current_job: 'JOB-001' }},
        M2: {{ state: 'FAULTED', progress: 0.3, current_job: 'JOB-002' }},
        AGV1: {{ state: 'TRANSPORT_TO_M1', progress: 0.6, cargo_confirmed: true }},
        BUF1: {{ state: 'ACCUMULATING', queue_occupancy: 3 }},
        QC1: {{ state: 'INSPECTING', progress: 0.4 }},
        DSP1: {{ state: 'ACTIVE', dispatched_count: 14 }},
      }},
    }});
    // Trigger one frame
    if (rafCb) rafCb(1016);
    vp.setPreset('top');
    vp.focusSelected();
    const diag = vp.getDiagnostics();
    console.log(JSON.stringify({{ canvasCreated, drawCalls, diag }}));
    """
    out = subprocess.check_output(["node", "-e", script], text=True, timeout=10)
    data = json.loads(out)
    assert data["canvasCreated"] == 2, f"Expected fresh canvas replacement (2 canvases), got {data['canvasCreated']}"
    assert data["diag"]["backend"] == "Software2D"
    assert data["diag"]["static_triangles"] > 500
    assert data["diag"]["dynamic_triangles"] > 100
    assert data["drawCalls"] > 100


def test_animation_continuity_and_interlock():
    script = f"""
    const fs = require('fs');
    const code = fs.readFileSync({json.dumps(str(RENDERER_JS))}, 'utf8');
    let rafCb = null;
    const makeCanvas = () => ({{
      className: '', tabIndex: 0, width: 800, height: 600, parentNode: null,
      setAttribute() {{}}, addEventListener() {{}},
      getBoundingClientRect() {{ return {{ width: 800, height: 600, left: 0, top: 0 }}; }},
      getContext(type) {{
        if (type === '2d') return {{ fillStyle: '', fillRect() {{}}, beginPath() {{}}, moveTo() {{}}, lineTo() {{}}, closePath() {{}}, fill() {{}} }};
        return null;
      }},
    }});
    const container = {{
      children: [],
      appendChild(el) {{ el.parentNode = this; this.children.push(el); return el; }},
      insertBefore(el) {{ el.parentNode = this; this.children.unshift(el); return el; }},
      removeChild(el) {{ const i = this.children.indexOf(el); if (i >= 0) this.children.splice(i, 1); }},
    }};
    global.window = {{ devicePixelRatio: 1, addEventListener() {{}} }};
    global.document = {{
      hidden: false,
      createElement(tag) {{
        if (tag === 'canvas') return makeCanvas();
        return {{ className: '', dataset: {{}}, style: {{}}, textContent: '', addEventListener() {{}}, appendChild() {{}}, classList: {{ toggle() {{}} }} }};
      }},
    }};
    global.performance = {{ now: () => 1000 }};
    global.requestAnimationFrame = (cb) => {{ rafCb = cb; return 1; }};
    global.cancelAnimationFrame = () => {{}};

    eval(code);
    const vp = new window.Team07Viewport(container, {{ forceSoftware: true }});
    vp.setPlantState({{
      sim_speed: 2.0,
      equipment: {{
        M1: {{ state: 'RUNNING', progress: 0.4, current_job: 'JOB-001' }},
        M2: {{ state: 'RUNNING', progress: 0.5, current_job: 'JOB-002' }},
        AGV1: {{ state: 'TRANSPORT_TO_M1', progress: 0.5, cargo_confirmed: true }},
        BUF1: {{ state: 'ACCUMULATING', queue_occupancy: 2 }},
        QC1: {{ state: 'INSPECTING', progress: 0.75 }},
        DSP1: {{ state: 'ACTIVE', dispatched_count: 5 }},
      }},
    }});
    rafCb(1033);
    rafCb(1066);
    const runningSnap = {{
      spindle: vp.anim.spindleAngle,
      roller: vp.anim.rollerPhase,
      robotActive: vp.anim.robotActive,
      robotPhase: vp.anim.robotPhase,
      nanStatic: Array.from(vp.backend.staticVerts).some(Number.isNaN),
      nanDyn: Array.from(vp.backend.dynamicVerts).some(Number.isNaN),
    }};

    // Now test BLOCKED interlock: rollers must freeze immediately
    vp.setPlantState({{
      sim_speed: 2.0,
      equipment: {{
        M1: {{ state: 'IDLE', progress: 0 }},
        M2: {{ state: 'FAULTED', progress: 0.5 }},
        AGV1: {{ state: 'PARKED', progress: 0 }},
        BUF1: {{ state: 'BLOCKED', queue_occupancy: 6 }},
        QC1: {{ state: 'IDLE', progress: 0 }},
        DSP1: {{ state: 'ACTIVE', dispatched_count: 5 }},
      }},
    }});
    const beforeBlockedRoller = vp.anim.rollerPhase;
    rafCb(1100);
    const afterBlockedRoller = vp.anim.rollerPhase;
    console.log(JSON.stringify({{ runningSnap, beforeBlockedRoller, afterBlockedRoller }}));
    """
    out = subprocess.check_output(["node", "-e", script], text=True, timeout=10)
    data = json.loads(out)
    assert data["runningSnap"]["spindle"] > 0.3
    assert data["runningSnap"]["roller"] > 0.05
    assert data["runningSnap"]["robotActive"] is True
    assert data["runningSnap"]["robotPhase"] > 0.0
    assert data["runningSnap"]["nanStatic"] is False
    assert data["runningSnap"]["nanDyn"] is False
    assert data["afterBlockedRoller"] == data["beforeBlockedRoller"]
