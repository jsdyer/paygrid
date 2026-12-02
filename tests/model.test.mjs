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
