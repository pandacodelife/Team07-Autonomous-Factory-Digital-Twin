// QC Optical & Process Verification Tunnel Behavior
// Reads actual physical cargo marks (m1_machined, assembled, m2_assembled) in inspectZone.

let stopPos = 0
let pushPos = 0

definePart({
  joints: ['stopBlade', 'rejectPusher'],
  lamps: ['light', 'pass', 'inspect', 'reject'],
  params: {
    stopCmdTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Stop blade raise tag', group: 'Comms' },
    approvePassTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Approve & mark QC Pass tag', group: 'Comms' },
    rejectPushTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Actuate quarantine reject pusher', group: 'Comms' },
    presentTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Workpiece in QC tunnel', group: 'Comms' },
    hasM1Tag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'M1 mark present', group: 'Comms' },
    hasCoverTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Physical cover assembled mark', group: 'Comms' },
    hasM2Tag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'M2 press mark present', group: 'Comms' },
    validProductTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'All QC checks passed', group: 'Comms' },
    pusherHomeTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Reject pusher retracted', group: 'Comms' },
    pusherOutTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Reject pusher extended', group: 'Comms' },
  },
  init() {
    stopPos = 0; pushPos = 0
  },
  step(ctx) {
    const p = ctx.params
    const stopCmd = p.stopCmdTag ? ctx.readTag(p.stopCmdTag) : false
    const approvePass = p.approvePassTag ? ctx.readTag(p.approvePassTag) : false
    const rejectPush = p.rejectPushTag ? ctx.readTag(p.rejectPushTag) : false

    const present = ctx.zone('inspectZone') > 0
    const hasM1 = ctx.marked('inspectZone', 'm1_machined') > 0
    const hasCover = ctx.marked('inspectZone', 'assembled') > 0
    const hasM2 = ctx.marked('inspectZone', 'm2_assembled') > 0
    const valid = present && hasM1 && hasCover && hasM2

    if (approvePass && valid) {
      ctx.mark('inspectZone', 'qc_passed', true)
    }

    stopPos = ctx.approach(stopPos, stopCmd ? 0.16 : 0, 1.2 * ctx.dt)
    pushPos = ctx.approach(pushPos, rejectPush ? 1.55 : 0, 1.1 * ctx.dt)
    ctx.setJoint('stopBlade', stopPos)
    ctx.setJoint('rejectPusher', pushPos)

    const pusherHome = ctx.measured.joints.rejectPusher <= 0.02
    const pusherOut = ctx.measured.joints.rejectPusher >= 1.48

    ctx.lamps.light = present
    ctx.lamps.pass = present && valid
    ctx.lamps.reject = (present && !valid) || rejectPush
    ctx.lamps.inspect = present && !approvePass && !rejectPush

    const status = rejectPush
      ? 'QC REJECT -> QUARANTINE'
      : !present
        ? 'QC READY'
        : valid
          ? 'QC PASS (M1+COV+M2)'
          : 'QC REJECT (MISSING EVID)'
    ctx.display('status', status)

    if (p.presentTag) ctx.writeTag(p.presentTag, present)
    if (p.hasM1Tag) ctx.writeTag(p.hasM1Tag, hasM1)
    if (p.hasCoverTag) ctx.writeTag(p.hasCoverTag, hasCover)
    if (p.hasM2Tag) ctx.writeTag(p.hasM2Tag, hasM2)
    if (p.validProductTag) ctx.writeTag(p.validProductTag, valid)
    if (p.pusherHomeTag) ctx.writeTag(p.pusherHomeTag, pusherHome)
    if (p.pusherOutTag) ctx.writeTag(p.pusherOutTag, pusherOut)
  },
})

