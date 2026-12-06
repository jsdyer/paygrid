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

// Match everyday occupations as well as codes, including FB3, FB-03 and NU-CHN.
const words = {
  IT:'computer computers software developer programmer technology support',
  EC:'economist economics analyst policy', AS:'admin assistant', PM:'program officer',
  CR:'clerk clerks', FB:'CBSA customs border officer', CX:'prison corrections guard officer',
  IS:'communications media public affairs', AG:'agronomist farming', BI:'biologist biology wildlife',
  CH:'chemist', PC:'physicist physics', 'EN-ENG':'engineer engineering',
  'NU-HOS':'nurse nurses hospital community health', 'MD-MOF':'doctor physician medicine',
  'MD-MSP':'doctor physician specialist medicine', PS:'psychologist'
};
const normalized=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,'').replace(/0+(?=\d)/g,'');
export function matchesJob(level,family,query) {
  const prefix=level.slice(0,-3);
  const q=normalized(query);
  const plainCodes=['it','ec','as','pm','cr','fb','cx','is','ag','bi','ch','pc','en','nu','md','ps'];
  if(plainCodes.includes(q))return normalized(prefix).startsWith(q);
  const text=[level,family,words[prefix]||'',level.replace('NU-HOS','NU-CHN')].map(normalized);
  return query.trim().split(/\s+/).every(part=>text.some(s=>s.includes(normalized(part))));
}

// Rank the nearest actual step in each level. Preserve equally close steps.
export function nearby(rows,target) {
  if(!Number.isFinite(target)||target<0)return [];
  return rows.flatMap(row=>{
    const distances=row.amounts.map(x=>Math.abs(x-target));
    const best=Math.min(...distances);
    return row.amounts.flatMap((annual,i)=>distances[i]===best ?
      [{...row,annual,step:i+1,gap:annual-target}]:[]);
  }).sort((a,b)=>Math.abs(a.gap)-Math.abs(b.gap)||a.annual-b.annual||a.level.localeCompare(b.level));
}
