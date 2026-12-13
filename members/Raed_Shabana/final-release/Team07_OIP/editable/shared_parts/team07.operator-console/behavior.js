definePart({
  lamps: ['run', 'hold', 'fault'],
  params: {
    stateTag: { type: 'tag', dir: 'in', stType: 'INT', default: '', label: 'Factory state code (0..5)', group: 'Comms' },
    completedTag: { type: 'tag', dir: 'in', stType: 'DINT', default: '', label: 'Completed count tag', group: 'Comms' },
    wipTag: { type: 'tag', dir: 'in', stType: 'DINT', default: '', label: 'Active WIP count tag', group: 'Comms' },
    faultTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Any fault active tag', group: 'Comms' },
  },
  step(ctx) {
    const p = ctx.params
    const st = p.stateTag ? Math.round(ctx.readNumber(p.stateTag)) : 0
    const comp = p.completedTag ? Math.round(ctx.readNumber(p.completedTag)) : 0
    const wip = p.wipTag ? Math.round(ctx.readNumber(p.wipTag)) : 0
    const flt = p.faultTag ? ctx.readTag(p.faultTag) : false

    const names = ['STANDBY', 'RUNNING', 'PAUSED', 'M2 FAULT', 'STOPPED', 'SHIFT DONE']
    const label = (names[st] || 'STATE ' + st) + ' | DONE:' + comp + ' WIP:' + wip
    ctx.display('hmi', label)
    ctx.lamps.run = st === 1 && !flt
    ctx.lamps.hold = st === 2 || st === 0
    ctx.lamps.fault = flt || st === 3
  },
})

