import {ranges,nearby,matchesJob} from './model.mjs';
const $=id=>document.getElementById(id);
const root=JSON.parse($('rate-data').textContent), groups=[root,...root.also];
const params=new URL(location.href).searchParams;
const money=x=>'$'+x.toLocaleString('en-CA',{maximumFractionDigits:2});
const node=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n;};
const link=(level,text)=>{const a=node('a',text);a.href='../'+level.toLowerCase()+'/';return a;};
const ends=groups.map(g=>g.expiry).sort(), common=ends[0];
const day=$('day'),target=$('target');
day.min=groups.flatMap(g=>Object.values(g.levels).map(rows=>rows[0].date)).sort()[0];
day.max=ends.at(-1);
day.value=params.get('date')??common;
target.value=params.get('target')??'';
const occupation=$('occupation');
occupation.value=params.get('q')??'';
const picks={a:params.get('a')??root.default.level,b:params.get('b')??root.also[0].default.level,
             sa:params.get('sa')??'1',sb:params.get('sb')??'1'};
function select(id,options,preferred) {
  $(id).replaceChildren(...options.map(k=>new Option(k,k)));
  $(id).value=options.includes(preferred)?preferred:options[0];
  picks[id]=$(id).value;
}
function figure(id,rows) {
  select(id,rows.map(r=>r.level),picks[id]);
  const r=rows.find(r=>r.level===picks[id]);
  select('s'+id,r.amounts.map((_,i)=>String(i+1)),picks['s'+id]);
  const amount=r.amounts[Number(picks['s'+id])-1];
  const box=node('div','');
  box.append(node('strong',money(amount)),link(r.level,r.family+' · '+r.level),node('small','Effective '+r.effective));
  $('figures').append(box);
  return amount;
}
function chooseSecond(row,step,label) {
  const choose=node('a',label);choose.href='#pair';
  choose.setAttribute('aria-label','Compare '+row.level+' step '+step+' as the second salary');
  choose.onclick=()=>{picks.b=row.level;picks.sb=String(step);draw();$('b').focus();};
  return choose;
}
function closest(rows,goal) {
  $('near').hidden=goal===null||!rows.length;
  $('nearest').replaceChildren();
  if($('near').hidden)return;
  const ranked=nearby(rows,goal);
  const cutoff=Math.abs(ranked[Math.min(4,ranked.length-1)].gap);
  const top=ranked.filter(r=>Math.abs(r.gap)<=cutoff);
  $('near-note').textContent='Closest published steps to '+money(goal)+' on '+day.value+
    '. Each level contributes its nearest step. We show the five closest and keep ties. Amounts are annual base pay before deductions.';
  for(const row of top){
    const li=node('li',''), title=node('div',''), value=node('div','');
    title.append(link(row.level,row.level+' · Step '+row.step),node('small',row.family));
    value.append(node('strong',money(row.annual)),node('small',row.gap===0?'Exact match':money(Math.abs(row.gap))+(row.gap>0?' above':' below')));
    li.append(title,value,chooseSecond(row,row.step,'Compare ↓'));
    $('nearest').append(li);
  }
}
function chart(rows,goal) {
  const all=rows.flatMap(r=>r.amounts);
  const low=Math.floor(Math.min(...all)/10000)*10000, high=Math.ceil(Math.max(...all)/10000)*10000;
  const pos=x=>100*(x-low)/(high-low||1)+'%';
  const visible=rows.filter(r=>goal===null||r.first>=0);
  $('matches').textContent=visible.length+' of '+rows.length+' levels on '+day.value+
    (rows.length===0?'. Try another job, clear the search or change the date.':goal===null?'.':' reach '+money(goal)+' or more. '+(visible.length?'':'Lower or clear the target.'));
  $('jump').textContent='See salary chart · '+visible.length+' matching levels ↓';
  const out=$('chart');out.replaceChildren();
  if(!visible.length)return;
  const axis=node('div','');axis.className='axis';
  axis.append(node('span',money(low)),node('span',money(high)));out.append(axis);
  let family;
  for(const r of visible){
    if(family!==r.family){family=r.family;out.append(node('h3',family));}
    const item=node('div','');item.className='band';
    const lo=r.amounts[0],hi=r.amounts.at(-1);
    const title=node('div','');title.append(link(r.level,r.level),node('span',money(lo)+' – '+money(hi)));
    const track=node('div','');track.className='track';track.setAttribute('aria-hidden','true');
    const line=node('i','');line.style.left=pos(lo);line.style.width=100*(hi-lo)/(high-low||1)+'%';track.append(line);
    r.amounts.forEach((x,i)=>{
      const dot=node('b','');dot.style.left=pos(x);dot.title='Step '+(i+1)+' · '+money(x);
      if(i===r.first)dot.className='hit';track.append(dot);
    });
    item.append(title,track);
    const note=node('div','');
    note.append(node('small',goal===null?r.amounts.length+' steps · effective '+r.effective:
      'Step '+(r.first+1)+' reaches '+money(r.amounts[r.first])+' · effective '+r.effective));
    const choose=chooseSecond(r,Math.max(0,r.first)+1,goal===null?'Compare step 1 ↑':'Compare this step ↑');
    note.append(choose);item.append(note);out.append(item);
  }
}
function draw() {
  $('to-near').hidden=$('jump').hidden=$('results').hidden=true;
  if(!day.validity.valid||!target.validity.valid){
    $('coverage').textContent='Choose a date from '+day.min+' to '+day.max+' and a non-negative target, or leave the target blank.';return;
  }
  const goal=target.value===''?null:target.valueAsNumber;
  const rows=ranges(groups,day.value,goal);
  const omitted=groups.filter(g=>!rows.some(r=>r.family===g.family)).map(g=>g.family);
  $('coverage').textContent=rows.length+' levels covered on '+day.value+'. '+(omitted.length?'Outside this date: '+omitted.join(', ')+'.':'All saved groups overlap here.');
  if(!rows.length)return;
  $('jump').hidden=$('results').hidden=false;
  $('figures').replaceChildren();
  const first=figure('a',rows);
  const gap=figure('b',rows)-first;
  $('gap').textContent=gap===0?'The two annual rates are equal.':'The second rate is '+money(Math.abs(gap))+(gap>0?' higher':' lower')+' per year ('+money(Math.abs(gap)/12)+' per month on average).';
  const filtered=rows.filter(r=>matchesJob(r.level,r.family,occupation.value));
  closest(filtered,goal);
  $('to-near').hidden=$('near').hidden;
  chart(filtered,goal);
  const url=new URL(location.href);
  for(const [k,v] of Object.entries({...picks,date:day.value,target:target.value,q:occupation.value.trim()}))v?url.searchParams.set(k,v):url.searchParams.delete(k);
  history.replaceState(null,'',url);
}
for(const k of Object.keys(picks))$(k).onchange=()=>{picks[k]=$(k).value;draw();};
occupation.oninput=draw;
$('reset').onclick=()=>{occupation.value='';draw();};
day.onchange=draw;target.oninput=draw;
$('common').onclick=()=>{day.value=common;draw();};
$('six').onclick=()=>{target.value='100000';draw();if(!$('near').hidden)$('near').scrollIntoView();};
$('clear').onclick=()=>{target.value='';draw();};
$('latest').open=false;$('interactive').hidden=false;draw();
