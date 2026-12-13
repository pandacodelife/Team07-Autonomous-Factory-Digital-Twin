// M1 CNC Machining Cell Behavior
// Real actuated stopper, clamps, 2-axis spindle head, spinning arbor, pause-preserving cycle timer,
// and real physical workpiece mark + transformation (team07.workpiece-raw -> team07.workpiece-machined).

const wrapPi = (a) => Math.atan2(Math.sin(a), Math.cos(a))

let stopPos = 0
let clampPos = 0
let headX = 0
let headZ = 0
let spindleAngle = 0
let cycleActive = false
let cycleDone = false
let elapsed = 0
let transformed = false

definePart({
  joints: ['stopBlade', 'clampL', 'clampR', 'headX', 'headZ', 'spindle'],
  lamps: ['run', 'wait', 'fault'],
  params: {
    cycleTimeSec: { type: 'number', default: 24, min: 1, max: 600, step: 0.5, label: 'Nominal machining time (s)' },
    enableTag: { type: 'tag', dir: 'in', stType: 'BOOL', onlyWhenDriven: true, default: '', label: 'Enable tag', group: 'Comms' },
    pauseTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Pause/Hold tag', group: 'Comms' },
    stopCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Stop blade raise tag', group: 'Comms' },
    clampCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Clamp close tag', group: 'Comms' },
    cycleCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Start/hold cycle tag', group: 'Comms' },
    partPresentTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Part present tag', group: 'Comms' },
    isRawTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Raw workpiece tag', group: 'Comms' },
    isMachinedTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Machined mark tag', group: 'Comms' },
    clampedTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Clamps closed feedback', group: 'Comms' },
    headDownTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Spindle head down feedback', group: 'Comms' },
    busyTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Cycle busy tag', group: 'Comms' },
    cycleDoneTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Cycle done tag', group: 'Comms' },
    progressTag: { type: 'tag', dir: 'out', stType: 'REAL', default: '', label: 'Cycle progress (%)', group: 'Comms' },
    faultTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Fault tag', group: 'Comms' },
  },
  init() {
    stopPos = 0; clampPos = 0; headX = 0; headZ = 0; spindleAngle = 0
    cycleActive = false; cycleDone = false; elapsed = 0; transformed = false
  },
  step(ctx) {
    const p = ctx.params
    const enabled = !ctx.tagDriven(p.enableTag) || ctx.readTag(p.enableTag)
    const paused = p.pauseTag ? ctx.readTag(p.pauseTag) : false
    const stopCmd = p.stopCmdTag ? ctx.readTag(p.stopCmdTag) : false
    const clampCmd = p.clampCmdTag ? ctx.readTag(p.clampCmdTag) : false
    const cycleCmd = p.cycleCmdTag ? ctx.readTag(p.cycleCmdTag) : false

    const totalInZone = ctx.zone('workZone')
    const rawInZone = ctx.zone('workZone', { part: 'team07.workpiece-raw' })
    const machInZone = ctx.zone('workZone', { part: 'team07.workpiece-machined' })
    const markedM1 = ctx.marked('workZone', 'm1_machined') > 0
    const present = totalInZone > 0

    // Stopper blade responds when enabled & not paused
    if (enabled && !paused) {
      stopPos = ctx.approach(stopPos, stopCmd ? 0.16 : 0, 1.2 * ctx.dt)
      clampPos = ctx.approach(clampPos, (clampCmd && present) ? 0.13 : 0, 0.8 * ctx.dt)
    }

    const clamped = ctx.measured.joints.clampL >= 0.115 && ctx.measured.joints.clampR >= 0.115

    // Start cycle on command while part present and clamped
    if (!cycleCmd) {
      cycleActive = false
      cycleDone = false
      elapsed = 0
      transformed = false
    } else if (enabled && !paused && present && clamped && !cycleDone) {
      cycleActive = true
    }

    const T = Math.max(2.0, p.cycleTimeSec)
    const approachDur = Math.min(2.0, T * 0.12)
    const retractDur = Math.min(2.0, T * 0.12)
    const cutEnd = T - retractDur

    let fault = false
    if (cycleActive && !present) {
      fault = true
    }

    let tgtZ = 0
    let tgtX = 0
    let spinSpeed = 0

    if (cycleActive && !fault) {
      if (enabled && !paused) {
        elapsed = Math.min(T, elapsed + ctx.dt)
      }
      if (elapsed < approachDur) {
        // Plunge down onto datum bore
        tgtZ = 0.42
        tgtX = -0.14
        spinSpeed = 14
      } else if (elapsed < cutEnd) {
        // Active CNC facing & boring pass across housing
        tgtZ = 0.42
        const frac = (elapsed - approachDur) / Math.max(0.1, cutEnd - approachDur)
        tgtX = Math.sin(frac * Math.PI * 4) * 0.15
        spinSpeed = 24
        // Transform workpiece once cutting pass reaches 85% completion
        if (frac >= 0.85 && !transformed && present) {
          ctx.mark('workZone', 'm1_machined', true)
          if (rawInZone > 0) ctx.become('workZone', 'team07.workpiece-machined')
          transformed = true
        }
      } else if (elapsed < T) {
        // Ensure mark/become applied and retract cleanly
        if (!transformed && present) {
          ctx.mark('workZone', 'm1_machined', true)
          if (rawInZone > 0) ctx.become('workZone', 'team07.workpiece-machined')
          transformed = true
        }
        tgtZ = 0
        tgtX = 0
        spinSpeed = 6
      } else {
        if (!transformed && present) {
          ctx.mark('workZone', 'm1_machined', true)
          if (rawInZone > 0) ctx.become('workZone', 'team07.workpiece-machined')
          transformed = true
        }
        tgtZ = 0
        tgtX = 0
        spinSpeed = 0
        if (ctx.measured.joints.headZ <= 0.02) {
          cycleActive = false
          cycleDone = true
        }
      }
    } else if (!cycleActive && enabled && !paused) {
      tgtZ = 0
      tgtX = 0
      spinSpeed = 0
    }

    if (enabled && !paused) {
      headZ = ctx.approach(headZ, tgtZ, 0.35 * ctx.dt)
      headX = ctx.approach(headX, tgtX, 0.35 * ctx.dt)
      spindleAngle = wrapPi(spindleAngle + spinSpeed * ctx.dt)
    }

    ctx.setJoint('stopBlade', stopPos)
    ctx.setJoint('clampL', clampPos)
    ctx.setJoint('clampR', clampPos)
    ctx.setJoint('headX', headX)
    ctx.setJoint('headZ', headZ)
    ctx.setJoint('spindle', spindleAngle)

    const headDown = ctx.measured.joints.headZ >= 0.35
    const pct = Math.min(100, (elapsed / T) * 100)

    ctx.lamps.fault = fault || !enabled
    ctx.lamps.run = cycleActive && !paused && !fault && enabled
    ctx.lamps.wait = paused || (!cycleActive && !fault && enabled)

    const status = fault
      ? 'M1 FAULT'
      : !enabled
        ? 'M1 DISABLED'
        : paused
          ? 'M1 PAUSED ' + Math.round(pct) + '%'
          : cycleActive
            ? 'M1 MACHINING ' + Math.round(pct) + '%'
            : cycleDone
              ? 'M1 COMPLETE'
              : present
                ? 'M1 PART READY'
                : 'M1 IDLE'
    ctx.display('status', status)

    if (p.partPresentTag) ctx.writeTag(p.partPresentTag, present)
    if (p.isRawTag) ctx.writeTag(p.isRawTag, rawInZone > 0)
    if (p.isMachinedTag) ctx.writeTag(p.isMachinedTag, markedM1 || machInZone > 0)
    if (p.clampedTag) ctx.writeTag(p.clampedTag, clamped)
    if (p.headDownTag) ctx.writeTag(p.headDownTag, headDown)
    if (p.busyTag) ctx.writeTag(p.busyTag, cycleActive)
    if (p.cycleDoneTag) ctx.writeTag(p.cycleDoneTag, cycleDone)
    if (p.progressTag) ctx.writeNumber(p.progressTag, pct)
    if (p.faultTag) ctx.writeTag(p.faultTag, fault)
  },
})

