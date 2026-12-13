// M2 Cover Feeder Magazine Behavior
// Dispenses one real team07.actuator-cover onto the pick nest on rising edge of dispenseTag when nest is clear.

let pusherPos = 0
let phase = 0 // 0=idle, 1=extending, 2=retracting
let dispensed = 0
let spawnedThisCycle = false

definePart({
  joints: ['pusher'],
  lamps: ['ready'],
  params: {
    enableTag: { type: 'tag', dir: 'in', stType: 'BOOL', onlyWhenDriven: true, default: '', label: 'Enable tag', group: 'Comms' },
    dispenseTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Dispense cover (rising edge)', group: 'Comms' },
    coverReadyTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Cover ready on nest', group: 'Comms' },
    busyTag: { type: 'tag', dir: 'out', stType: 'BOOL', default: '', label: 'Feeder busy', group: 'Comms' },
    dispensedCountTag: { type: 'tag', dir: 'out', stType: 'DINT', default: '', label: 'Covers dispensed count', group: 'Comms' },
  },
  init() {
    pusherPos = 0; phase = 0; dispensed = 0; spawnedThisCycle = false
  },
  step(ctx) {
    const p = ctx.params
    const enabled = !ctx.tagDriven(p.enableTag) || ctx.readTag(p.enableTag)
    const coverInNest = ctx.zone('nestZone', { part: 'team07.actuator-cover' }) > 0

    if (enabled && ctx.rising(p.dispenseTag) && phase === 0 && !coverInNest) {
      phase = 1
      spawnedThisCycle = false
    }

    if (phase === 1) {
      pusherPos = ctx.approach(pusherPos, 0.16, 0.65 * ctx.dt)
      if (pusherPos >= 0.155) {
        if (!spawnedThisCycle && !coverInNest) {
          ctx.spawn({ part: 'team07.actuator-cover', offset: [0, 0.055, 0] })
          dispensed++
          spawnedThisCycle = true
        }
        phase = 2
      }
    } else if (phase === 2) {
      pusherPos = ctx.approach(pusherPos, 0, 0.65 * ctx.dt)
      if (pusherPos <= 0.005) phase = 0
    }

    ctx.setJoint('pusher', pusherPos)
    const ready = coverInNest && phase === 0
    ctx.lamps.ready = ready
    ctx.display('status', phase > 0 ? 'FEEDING COVER' : ready ? 'COVER READY (' + dispensed + ')' : 'MAGAZINE STANDBY')

    if (p.coverReadyTag) ctx.writeTag(p.coverReadyTag, ready)
    if (p.busyTag) ctx.writeTag(p.busyTag, phase > 0)
    if (p.dispensedCountTag) ctx.writeNumber(p.dispensedCountTag, dispensed)
  },
})

