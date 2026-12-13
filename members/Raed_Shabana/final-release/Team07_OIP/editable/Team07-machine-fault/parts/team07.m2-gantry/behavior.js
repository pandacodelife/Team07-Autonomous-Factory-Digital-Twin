// M2 Precision Assembly Gantry Behavior
// 5 taught poses [gy (m along Z), gz (m downward from y=2.23)]:
//   0: Park clear over magazine  [-0.825, 0.15] (tool at y=2.08 m, totally clear of M2 press!)
//   1: Approach over pick nest   [-0.825, 0.72] (tool at y=1.51 m)
//   2: Pick cover on nest        [-0.825, 1.33] (tool at y=0.90 m -> cover at y=0.85 m!)
//   3: Approach over M2 fixture  [+0.825, 0.62] (tool at y=1.61 m -> clears housing 1.22 m & retracted press 1.78 m!)
//   4: Place cover in M2 slot    [+0.825, 0.91] (tool at y=1.32 m -> cover at y=1.27 m = EXACT assembly slot!)

const POSES = [
  [-0.825, 0.15],
  [-0.825, 0.72],
  [-0.825, 1.33],
  [0.825, 0.62],
  [0.825, 0.91],
]

let gy = -0.825
let gz = 0.15
let tgtY = -0.825
let tgtZ = 0.15
let moving = false
let ackLeft = 0
let grip = false

definePart({
  joints: ['gy', 'gz'],
  grippers: ['gripper'],
  lamps: ['vacuum'],
  params: {
    speed: { type: 'number', default: 1.4, min: 0.2, max: 5, step: 0.1, label: 'Axis speed (m/s)' },
    enableTag: { type: 'tag', dir: 'in', stType: 'BOOL', onlyWhenDriven: true, default: '', label: 'Enable tag', group: 'Comms' },
    pauseTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Pause/Hold tag', group: 'Comms' },
    commandTag: { type: 'tag', dir: 'in', stType: 'INT', default: '', label: 'Pose command (0..4)', group: 'Comms' },
    executeTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Execute move (rising edge)', group: 'Comms' },
    gripTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Gripper command tag', group: 'Comms' },
    doneTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Move done / ready tag', group: 'Comms' },
    holdingTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Cover physically held feedback', group: 'Comms' },
    actualYTag: { type: 'tag', dir: 'out', stType: 'REAL', default: '', label: 'Actual Y (Z-rail) m', group: 'Comms' },
    actualZTag: { type: 'tag', dir: 'out', stType: 'REAL', default: '', label: 'Actual Z (down) m', group: 'Comms' },
  },
  init() {
    gy = POSES[0][0]; gz = POSES[0][1]
    tgtY = gy; tgtZ = gz; moving = false; ackLeft = 0; grip = false
  },
  step(ctx) {
    const p = ctx.params
    const enabled = !ctx.tagDriven(p.enableTag) || ctx.readTag(p.enableTag)
    const paused = p.pauseTag ? ctx.readTag(p.pauseTag) : false

    if (enabled && !paused && ctx.rising(p.executeTag) && !moving && ackLeft <= 0) {
      const cmd = Math.round(ctx.readNumber(p.commandTag))
      if (cmd >= 0 && cmd < POSES.length) {
        tgtY = POSES[cmd][0]
        tgtZ = POSES[cmd][1]
        moving = true
        ackLeft = 0.25
      }
    }

    if (enabled && !paused && moving) {
      // Safe L-motion: if changing Y while deep down, retract Z first to clear machine walls;
      // otherwise move smoothly directly to target
      const dy = Math.abs(tgtY - gy)
      const dz = Math.abs(tgtZ - gz)
      const step = p.speed * ctx.dt
      if (dy > 0.02 && gz > 0.75) {
        gz = ctx.approach(gz, 0.62, step)
      } else {
        gy = ctx.approach(gy, tgtY, step)
        if (Math.abs(tgtY - gy) < 0.005) {
          gz = ctx.approach(gz, tgtZ, step)
        }
      }
      if (Math.abs(tgtY - gy) < 0.002 && Math.abs(tgtZ - gz) < 0.002) {
        gy = tgtY
        gz = tgtZ
        moving = false
      }
    }

    if (p.gripTag) grip = ctx.readTag(p.gripTag)
    ctx.setJoint('gy', gy)
    ctx.setJoint('gz', gz)
    ctx.grips.gripper = grip
    ctx.lamps.vacuum = grip

    const held = !!ctx.measured.grips.gripper
    const done = !moving && ackLeft <= 0
    if (ackLeft > 0) ackLeft = ctx.readTag(p.executeTag) ? ackLeft - ctx.dt : 0

    if (p.doneTag) ctx.writeTag(p.doneTag, done)
    if (p.holdingTag) ctx.writeTag(p.holdingTag, held)
    if (p.actualYTag) ctx.writeNumber(p.actualYTag, ctx.measured.joints.gy)
    if (p.actualZTag) ctx.writeNumber(p.actualZTag, ctx.measured.joints.gz)
  },
})

