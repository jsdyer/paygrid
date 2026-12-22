import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {comparisonCSV,datePreset,findLevels,formatPay,perPeriod} from '../web/salary.mjs';

const data=JSON.parse(readFileSync(new URL('../web/data/rates.json',import.meta.url),'utf8'));
const groups=[data,...data.also];

test('salary periods agree with the government example and EC guide',()=>{
  assert.equal(perPeriod(50000,'biweekly'),1916.59);
  assert.equal(perPeriod(100265,'biweekly'),3843.34);
  assert.equal(formatPay(100265,'monthly'),'$8,355.42');
  assert.equal(formatPay(85854,'annual'),'$85,854');
  assert.equal(perPeriod(-100265,'monthly'),-8355.42);
  assert.equal(perPeriod(0,'biweekly'),0);
});
test('presets return distinct rate dates even when a date has two adjustments',()=>{
  const table=data.levels['IT-02'];
  assert.deepEqual(datePreset(table,'recent'),{from:'2023-12-22',to:'2024-12-22'});
  assert.deepEqual(datePreset(table,'all'),{from:'2020-12-22',to:'2024-12-22'});
  assert.deepEqual(datePreset(table,'one','2024-03-03'),{from:'2024-03-03',to:'2024-03-03'});
  assert.deepEqual(datePreset(table.slice(0,1),'recent'),{from:'2020-12-22',to:'2020-12-22'});
});
test('level search uses local schedules and includes a newly added family',()=>{
  const extra={family:'Logistics',default:{level:'LG-07'},levels:{'LG-07':[{date:'2021-01-01',amounts:[50000]}]}};
  assert.equal(findLevels([...groups,extra],'logistics')[0].level,'LG-07');
  assert.equal(findLevels(groups,'FB3')[0].level,'FB-03');
  assert.equal(findLevels(groups,'nu-chn-04')[0].level,'NU-HOS-04');
  assert.equal(findLevels(groups,'programmer')[0].level,'IT-02');
  assert.equal(findLevels(groups,'unlisted').length,0);
  assert.equal(findLevels(groups,'').length,groups.reduce((n,g)=>n+Object.keys(g.levels).length,0));
});
test('CSV records exact source and as-of dates plus gross estimates',()=>{
  const csv=comparisonCSV([{group:data,level:'IT-02',step:1,date:'2025-01-04',effective:'2024-12-22',annual:85854}]);
  assert.match(csv,/"IT-02","1","2025-01-04","2024-12-22","85854","7154.50"/);
  assert.ok(csv.includes(data.sources.en.url)&&csv.includes(data.sources.fr.url));
  assert.ok(csv.includes(data.checked_at));
});
