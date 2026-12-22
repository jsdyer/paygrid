import {compareRates} from './model.mjs';
import {datePreset,periods,formatPay,comparisonCSV} from './salary.mjs';
import {installFinder} from './finder.mjs';
import {copyLink,saveFile} from './share.mjs';

const $=id=>document.getElementById(id);
const root=JSON.parse($('rate-data').textContent);
const params=new URL(location.href).searchParams;
const groups=[root,...root.also];
let period=Object.hasOwn(periods,params.get('period'))?params.get('period'):'annual';
let current,data;
const displayDate=iso=>new Date(iso+'T00:00:00Z').toLocaleDateString('en-CA',{timeZone:'UTC',month:'short',day:'numeric',year:'numeric'});

function limits() {
  const first=(data.levels[$('level').value]??data.levels[data.default.level])[0].date;
  $('bounds').textContent=first+' to '+data.expiry;
  for(const key of ['from','to']) {
    $(key).min=first;
    $(key).max=data.expiry;
  }
}
function chooseGroup(group,pick={}) {
  data=group;
  $('group').value=group.default.level;
  $('level').replaceChildren(...Object.keys(group.levels).map(k=>new Option(k,k)));
  $('level').value=pick.level??data.default.level;
  populateSteps(pick.step??data.default.step);
  limits();
  for(const key of ['from','to'])$(key).value=pick[key]??data.default[key];
}
function populateSteps(value) {
  const last=data.levels[$('level').value]?.[0].amounts.length??0;
  $('step').replaceChildren(...Array.from({length:last},(_,i)=>new Option(String(i+1),String(i+1))));
  $('step').value=String(value);
}
function selectionUrl() {
  const url=new URL(location.href);
  for(const key of ['level','step','from','to'])url.searchParams.set(key,$(key).value);
  if(period==='annual')url.searchParams.delete('period');
  else url.searchParams.set('period',period);
  return url;
}
function showResults() {
  if(!current)return;
  const panel=$('comparison');
  panel.focus({preventScroll:true});
  panel.scrollIntoView({block:'start'});
}

// Mirror the native selector. Every step comes from the same final adjustment
// on or before the selected date, even for tables with same-day adjustments.
const strip=document.createElement('section');
strip.className='step-strip';
const stripLabel=document.createElement('h3');
stripLabel.id='step-label';
const choices=document.createElement('div');
choices.setAttribute('role','group');
choices.setAttribute('aria-labelledby',stripLabel.id);
const note=document.createElement('small');
strip.append(stripLabel,choices,note);
$('formula').after(strip);
function displaySteps(pick) {
  stripLabel.textContent='Choose a step on '+displayDate(current.to);
  const focus=choices.contains(document.activeElement);
  const values=Array.from($('step').options,opt=>compareRates(data,{...pick,step:opt.value}).second);
  const selected=Number(pick.step)-1;
  const distance=values.at(-1)-values[selected];
  const next=values[selected+1]-values[selected];
  note.textContent=distance===0?'Highest step for '+current.level+'.':
    'Next step +'+formatPay(next,period)+' · Top step +'+formatPay(distance,period)+' from here';
  const buttons=values.map((amount,i)=>{
    const step=String(i+1);
    const button=document.createElement('button');
    const caption=document.createElement('span');
    caption.textContent='Step '+step;
    const salary=document.createElement('strong');
    salary.textContent=formatPay(amount,period);
    button.append(caption,salary);
    button.type='button';
    button.setAttribute('aria-pressed',String(step===pick.step));
    button.addEventListener('click',()=>{
      $('step').value=step;
      render(true);
    });
    return button;
  });
  choices.replaceChildren(...buttons);
  if(focus)choices.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
}
function showPeriod() {
  $('basis').textContent=periods[period]+' · CAD';
  $('pay-form').querySelector('[type=submit]').firstChild.textContent='Compare '+period+' rates ';
  for(const button of $('period').children)button.setAttribute('aria-pressed',String(button.dataset.period===period));
  for(const [key,amount,effective] of [['from',current.first,current.firstEffective],['to',current.second,current.secondEffective]]) {
    $(key+'-label').textContent=displayDate(current[key]);
    $(key+'-amount').textContent=formatPay(amount,period);
    $(key+'-effective').textContent='Effective '+effective;
  }
  const sign=current.difference>0?'+':current.difference<0?'−':'';
  $('change').textContent=current.difference===0?'No change in the published rate':
    sign+formatPay(Math.abs(current.difference),period)+' ('+sign+Math.abs(current.percent).toFixed(2)+'%) '+
    ({annual:'per year',monthly:'per month on average',biweekly:'per pay period'}[period]);
  $('formula').hidden=period==='annual';
  $('formula').firstElementChild.textContent='Annual rate ÷ '+(period==='monthly'?'12':'26.088')+
    ' before deductions. Changes use unrounded rates.';
}

function render(updateUrl) {
  const pick=Object.fromEntries(['level','step','from','to'].map(k=>[k,$(k).value]));
  $('action-status').textContent='';
  $('copy-link').hidden=true;
  try {
    current=compareRates(data,pick);
  } catch(error) {
    current=null;
    $('error').textContent=error.message;
    $('error').hidden=false;
    $('comparison').hidden=true;
    return;
  }
  $('comparison').hidden=false;
  $('error').hidden=true;
  $('selected-source').href=data.sources.en.url;
  $('selected-source').textContent=data.family+' pay table';
  $('selected-fr').href=data.sources.fr.url;
  $('selected-guide').href='./'+current.level.toLowerCase()+'/';
  $('selected-guide').textContent=current.level+' schedule';
  $('selected-range').href='./ranges/?a='+current.level+'&sa='+current.step+'&date='+current.to+'#pair';
  $('result-title').textContent=current.level+' · Step '+current.step;
  showPeriod();
  displaySteps(pick);
  const rows=current.rows.map(row=>{
    const tr=document.createElement('tr');
    for(const [i,val] of [row.date,row.code,row.label,formatPay(row.annual)].entries()) {
      const td=tr.insertCell();td.textContent=val;
      if(i===1)td.className='source-code';
      if(i===3)td.className='money';
    }
    return tr;
  });
  $('rows').replaceChildren(...rows);
  if(updateUrl)history.replaceState(null,'',selectionUrl());
}
chooseGroup(groups.find(g=>Object.hasOwn(g.levels,params.get('level')))??root,
  Object.fromEntries(['level','step','from','to'].map(k=>[k,params.get(k)])));
$('group').onchange=()=>{
  chooseGroup(groups.find(g=>g.default.level===$('group').value));
  render(true);
};
$('level').onchange=()=>{
  const last=data.levels[$('level').value][0].amounts.length;
  populateSteps(Math.min(last,Math.max(1,Number($('step').value))));
  limits();
  render(true);
};
for(const key of ['step','from','to'])$(key).onchange=()=>render(true);
$('pay-form').onsubmit=event=>{
  event.preventDefault();
  render(true);
  if(matchMedia('(max-width:840px)').matches)showResults();
};
for(const button of $('period').children)button.onclick=()=>{
  period=button.dataset.period;
  render(true);
};
$('reset').onclick=()=>{
  chooseGroup(root);
  period='annual';
  render(true);
};
for(const button of document.querySelectorAll('.presets button'))button.onclick=()=>{
  const table=data.levels[$('level').value];
  if(!table)return;
  const day=$('to').validity.valid?$('to').value:table.at(-1).date;
  const dates=datePreset(table,button.id,day);
  $('from').value=dates.from;
  $('to').value=dates.to;
  render(true);
};
$('copy').onclick=()=>{
  if(!current)return;
  const url=selectionUrl();
  url.hash='comparison';
  copyLink(url.href,$('action-status'),$('copy-link'));
};
$('download').onclick=()=>{
  if(!current)return;
  const content={agreement:data.agreement,expiry:data.expiry,checked_at:data.checked_at,currency:data.currency,unit:data.unit,sources:data.sources,comparison:current};
  saveFile(JSON.stringify(content,null,2),current.level+'-step-'+current.step+'-'+current.from+'-'+current.to+'.json','application/json');
};
$('csv').onclick=()=>{
  if(!current)return;
  const {level,step,from,to,first,second,firstEffective,secondEffective}=current;
  saveFile(comparisonCSV([
    {group:data,level,step,date:from,effective:firstEffective,annual:first},
    {group:data,level,step,date:to,effective:secondEffective,annual:second}
  ]),level+'-step-'+step+'-'+from+'-'+to+'.csv');
};
installFinder(groups,({group,level})=>{
  chooseGroup(group,{level,step:1});
  render(true);
  if(matchMedia('(max-width:840px)').matches)showResults();
  else {
    $('level').focus({preventScroll:true});
    $('pay-form').scrollIntoView({block:'start'});
  }
});
$('period').hidden=$('reset').hidden=document.querySelector('.presets').hidden=false;
for(const button of [$('copy'),$('download'),$('csv'),$('pay-form').querySelector('[type=submit]')])button.disabled=false;
render(false);
