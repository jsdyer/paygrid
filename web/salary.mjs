import {matchesJob} from './model.mjs';

export const periods={
  annual:'Annual salary',
  monthly:'Monthly average',
  biweekly:'Gross biweekly estimate'
};

// Divide whole-dollar annual rates as rational numbers. Round only at
// presentation, including when showing the dollar change between two dates.
export function perPeriod(annual,period) {
  const divisor=period==='biweekly'?26088:period==='monthly'?12000:1000;
  return Math.sign(annual)*Math.round(Math.abs(annual)*100000/divisor)/100;
}

export function formatPay(value,period='annual') {
  const digits=period==='annual'?0:2;
  return '$'+perPeriod(value,period).toLocaleString('en-CA',{
    minimumFractionDigits:digits,maximumFractionDigits:digits
  });
}

export function datePreset(table,action,day) {
  const dates=[...new Set(table.map(row=>row.date))];
  const to=dates.at(-1);
  if(action==='one')return {from:day,to:day};
  if(action==='all')return {from:dates[0],to};
  return {from:dates.at(-2)??to,to};
}

export function findLevels(groups,raw) {
  const matches=[];
  for(const group of groups) {
    const levels=Object.keys(group.levels);
    for(const level of levels) {
      if(!matchesJob(level,group.family,raw))continue;
      const row=group.levels[level].at(-1);
      matches.push({group,level,row});
    }
  }
  // Show each group's published example before its other matches.
  return matches.sort((a,b)=>Number(b.level===b.group.default.level)-Number(a.level===a.group.default.level));
}

export function comparisonCSV(rows) {
  const header=['Level','Step','As of','Rate effective','Annual CAD','Monthly average CAD','Gross biweekly estimate CAD','Agreement end','Source (English)','Source (French)','Checked UTC'];
  return [header,...rows.map(({level,step,date,effective,annual,group})=>
    [level,step,date,effective,annual,
      perPeriod(annual,'monthly').toFixed(2),perPeriod(annual,'biweekly').toFixed(2),
      group.expiry,group.sources.en.url,group.sources.fr.url,group.checked_at])]
    .map(row=>row.map(value=>'"'+String(value).replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n';
}
