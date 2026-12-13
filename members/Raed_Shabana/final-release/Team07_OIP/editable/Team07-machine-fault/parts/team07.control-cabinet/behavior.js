definePart({
  lamps: ['power', 'alarm'],
  params: {
    powerTag: { type: 'tag', dir: 'in', stType: 'BOOL', onlyWhenDriven: true, default: '', label: 'Control power on', group: 'Comms' },
    alarmTag: { type: 'tag', dir: 'in', stType: 'BOOL', default: '', label: 'Cabinet alarm lamp', group: 'Comms' },
  },
  step(ctx) {
    const p = ctx.params
    ctx.lamps.power = !ctx.tagDriven(p.powerTag) || ctx.readTag(p.powerTag)
    ctx.lamps.alarm = p.alarmTag ? ctx.readTag(p.alarmTag) : false
  },
})

