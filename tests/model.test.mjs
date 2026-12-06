import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {compareRates,validDate} from '../web/model.mjs';
const d=JSON.parse(readFileSync(new URL('../web/data/rates.json',import.meta.url),'utf-8'));
test('compares final source rows and displays intermediate same-day adjustments',()=>{
  const r=compareRates(d,d.default);
  assert.deepEqual([r.first,r.second,r.difference],[83961,85854,1893]);
  assert.deepEqual(r.rows.map(row=>row.code),['C','Y','D','Z']);
  assert.deepEqual(r.rows.slice(-2).map(row=>row.annual),[85640,85854]);
});
test('retains a fixed step on arbitrary in-range as-of dates including same-day',()=>{
  const r=compareRates(d,{level:'IT-05',step:9,from:'2021-12-23',to:'2022-10-01'});
  assert.equal(r.first,156933);assert.equal(r.difference,0);
  assert.deepEqual(r.rows.map(row=>row.code),['A','W2']);
  assert.equal(compareRates(d,{...d.default,from:d.expiry,to:d.expiry}).second,85854);
});
test('bounds, levels, steps, and real dates are validated',()=>{
  for(const patch of [{step:9},{step:0},{step:1.5},{from:'2024-12-23'},{to:'2025-12-22'},{from:'2020-01-01'},{from:'a'},{level:'constructor'}]) assert.throws(()=>compareRates(d,{...d.default,...patch}));
  assert.equal(validDate('2024-02-29'),true);assert.equal(validDate('2023-02-29'),false);
});
test('works on an added reviewed level with fewer steps',()=>{
  const v={...d,levels:{...d.levels,'IT-06':[{date:'2020-12-22',code:'A',label:'Initial',amounts:[90000]}]}};
  assert.equal(compareRates(v,{...d.default,level:'IT-06'}).first,90000);
});
import {ranges} from '../web/model.mjs';
test('the same date respects expiry, adjustment order and an inclusive target',()=>{
  const groups=[d,...d.also];
  const rows=ranges(groups,'2025-06-20',102335);
  assert.equal(rows.length,33);
  const it=rows.find(r=>r.level==='IT-02');
  assert.equal(it.first,6);
  assert.equal(it.amounts[0],85854);
  assert.equal(rows.find(r=>r.level==='CR-04').first,-1);
  assert.equal(ranges(groups,'2025-06-21').length,13);
  assert.equal(ranges(groups,'2025-06-22').find(r=>r.level==='EC-05').amounts[0],100265);
  assert.equal(ranges(groups,'2026-06-22').length,0);
  assert.throws(()=>ranges(groups,'2025-02-30'));
  assert.throws(()=>ranges(groups,'2025-01-01',-1));
});
