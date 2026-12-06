export function validDate(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(value+'T12:00:00Z');
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0,10) === value;
}

export function compareRates(data, selection) {
  const {level,from,to} = selection;
  const steps = Number(selection.step);
  const table = Object.hasOwn(data.levels, level) ? data.levels[level] : null;
  if (!table || !Number.isInteger(steps) || steps < 1 || steps > table[0].amounts.length) throw Error('Choose a published level and step.');
  if (!validDate(from) || !validDate(to)) throw Error('Enter both dates in year-month-day format.');
  if (from > to) throw Error('The second date must be on or after the first date.');
  if (from < table[0].date || to > data.expiry) throw Error('Choose dates between '+table[0].date+' and '+data.expiry+' for this agreement.');
  const latest = date => table.filter(r => r.date <= date).at(-1);
  const start = latest(from), end = latest(to), rate = row => row.amounts[steps-1];
  const rows = table.filter(r => r.date >= start.date && r.date <= to).map(r => ({date:r.date,code:r.code,label:r.label,annual:rate(r)}));
  return {level,step:steps,from,to,first:rate(start),second:rate(end),firstEffective:start.date,secondEffective:end.date,
    difference:rate(end)-rate(start),percent:(rate(end)-rate(start))*100/rate(start),rows};
}

// Select one final effective row per level. Exclude agreements outside their dates.
export function ranges(groups,date,target=null) {
  if (!validDate(date)) throw Error('Choose a valid date.');
  if (target!==null && (!Number.isFinite(target)||target<0)) throw Error('Enter a non-negative salary target.');
  return groups.flatMap(group => date>group.expiry ? [] :
    Object.entries(group.levels).flatMap(([level,history])=>{
      const row=history.filter(r=>r.date<=date).at(-1);
      if (!row) return [];
      const first=target===null ? -1 : row.amounts.findIndex(x=>x>=target);
      return [{level, family:group.family, effective:row.date, amounts:row.amounts, first}];
    }));
}
