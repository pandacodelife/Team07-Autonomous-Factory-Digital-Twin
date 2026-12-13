// M2 Hydraulic Assembly Press Behavior
// Verifies real M1 mark + real native 'assembled' mark (physical TA-700 cover seated on housing),
// runs actuated press ram stroke + dwell (preserving remaining time across fault/pause!), and marks 'm2_assembled'.

let stopPos = 0
let clampPos = 0
let ramPos = 0
let pressActive = false
let pressDone = false
let dwellElapsed = 0
let markedM2 = false

definePart({
  joints: ['stopBlade', 'clampL', 'clampR', 'pressRam'],
  lamps: ['run', 'wait', 'fault'],
  params: {
    pressHoldSec: { type: 'number', default: 24, min: 0.5, max: 600, step: 0.5, label: 'Press seat & cure dwell (s)' },
    enableTag: { type: 'tag', dir: 'in', stType: 'BOOL', onlyWhenDriven: true, default: '', label: 'Enable tag', group: 'Comms' },
    pauseTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Pause/Hold tag', group: 'Comms' },
    faultInTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'External/Scheduled M2 Fault tag', group: 'Comms' },
    stopCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Stop blade raise tag', group: 'Comms' },
    clampCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Clamp close tag', group: 'Comms' },
    pressCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Start/hold press cycle tag', group: 'Comms' },
    partPresentTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Workpiece present tag', group: 'Comms' },
    hasM1Tag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'M1 machined mark verified', group: 'Comms' },
    hasCoverTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Physical cover seated (assembled mark)', group: 'Comms' },
    hasM2Tag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'M2 assembled mark verified', group: 'Comms' },
    clampedTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Clamps closed feedback', group: 'Comms' },
    ramDownTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Press ram seated feedback', group: 'Comms' },
    ramUpTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Press ram home/clear feedback', group: 'Comms' },
    busyTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Press cycle busy', group: 'Comms' },
    pressDoneTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Press cycle complete', group: 'Comms' },
    progressTag: { type: 'tag', dir: 'out', stType: 'REAL', default: '', label: 'Press cycle progress (%)', group: 'Comms' },
  },
  init() {
    stopPos = 0; clampPos = 0; ramPos = 0
    pressActive = false; pressDone = false; dwellElapsed = 0; markedM2 = false
  },
  step(ctx) {
    const p = ctx.params
    const enabled = !ctx.tagDriven(p.enableTag) || ctx.readTag(p.enableTag)
    const paused = p.pauseTag ? ctx.readTag(p.pauseTag) : false
    const faultIn = p.faultInTag ? ctx.readTag(p.faultInTag) : false
    const stopCmd = p.stopCmdTag ? ctx.readTag(p.stopCmdTag) : false
    const clampCmd = p.clampCmdTag ? ctx.readTag(p.clampCmdTag) : false
    const pressCmd = p.pressCmdTag ? ctx.readTag(p.pressCmdTag) : false

    const present = ctx.zone('workZone', { part: 'team07.workpiece-machined' }) > 0 || ctx.zone('workZone', { part: 'team07.workpiece-raw' }) > 0
    const hasM1 = ctx.marked('workZone', 'm1_machined') > 0
    const hasCover = ctx.marked('workZone', 'assembled') > 0
    const hasM2 = ctx.marked('workZone', 'm2_assembled') > 0

    const canAct = enabled && !paused && !faultIn
    if (canAct) {
      stopPos = ctx.approach(stopPos, stopCmd ? 0.16 : 0, 1.2 * ctx.dt)
      clampPos = ctx.approach(clampPos, (clampCmd && present) ? 0.13 : 0, 0.8 * ctx.dt)
    }

    const clamped = ctx.measured.joints.clampL >= 0.115 && ctx.measured.joints.clampR >= 0.115

    if (!pressCmd) {
      pressActive = false
      pressDone = false
      dwellElapsed = 0
      markedM2 = false
    } else if (canAct && present && clamped && hasCover && !pressDone) {
      pressActive = true
    }

    const holdT = Math.max(0.5, p.pressHoldSec)
    let tgtRam = 0

    if (pressActive) {
      if (canAct) {
        if (dwellElapsed < holdT) {
          tgtRam = 0.44
          if (ctx.measured.joints.pressRam >= 0.42) {
            dwellElapsed = Math.min(holdT, dwellElapsed + ctx.dt)
          }
        } else {
          if (!markedM2 && present && hasCover) {
            ctx.mark('workZone', 'm2_assembled', true)
            markedM2 = true
          }
          tgtRam = 0
          if (ctx.measured.joints.pressRam <= 0.02) {
            pressActive = false
            pressDone = true
          }
        }
        ramPos = ctx.approach(ramPos, tgtRam, 0.45 * ctx.dt)
      }
      // On faultIn or pause: freeze ramPos and dwellElapsed in place!
    } else if (canAct) {
      ramPos = ctx.approach(ramPos, 0, 0.45 * ctx.dt)
    }

    ctx.setJoint('stopBlade', stopPos)
    ctx.setJoint('clampL', clampPos)
    ctx.setJoint('clampR', clampPos)
    ctx.setJoint('pressRam', ramPos)

    const ramDown = ctx.measured.joints.pressRam >= 0.41
    const ramUp = ctx.measured.joints.pressRam <= 0.02
    const pct = Math.min(100, (dwellElapsed / holdT) * 100)

    ctx.lamps.fault = faultIn || !enabled
    ctx.lamps.run = pressActive && canAct
    ctx.lamps.wait = !faultIn && enabled && (paused || !pressActive)

    const status = faultIn
      ? 'M2 FAULT (HOLDING ' + Math.round(pct) + '%)'
      : !enabled
        ? 'M2 DISABLED'
        : paused
          ? 'M2 PAUSED ' + Math.round(pct) + '%'
          : pressActive
            ? 'M2 PRESSING ' + Math.round(pct) + '%'
            : pressDone
              ? 'M2 ASSEMBLED'
              : present
                ? (hasCover ? 'M2 COVER SEATED' : 'M2 AWAITING COVER')
                : 'M2 READY'
    ctx.display('status', status)

    if (p.partPresentTag) ctx.writeTag(p.partPresentTag, present)
    if (p.hasM1Tag) ctx.writeTag(p.hasM1Tag, hasM1)
    if (p.hasCoverTag) ctx.writeTag(p.hasCoverTag, hasCover)
    if (p.hasM2Tag) ctx.writeTag(p.hasM2Tag, hasM2)
    if (p.clampedTag) ctx.writeTag(p.clampedTag, clamped)
    if (p.ramDownTag) ctx.writeTag(p.ramDownTag, ramDown)
    if (p.ramUpTag) ctx.writeTag(p.ramUpTag, ramUp)
    if (p.busyTag) ctx.writeTag(p.busyTag, pressActive)
    if (p.pressDoneTag) ctx.writeTag(p.pressDoneTag, pressDone)
    if (p.progressTag) ctx.writeNumber(p.progressTag, pct)
  },
})

