import {compareRates} from './model.mjs';

const root = JSON.parse(document.querySelector('#rate-data').textContent);
const $ = id => document.getElementById(id);
const money = value => '$'+value.toLocaleString('en-CA');
const params = new URL(location.href).searchParams;
const groups = [root,...root.also];
let current, data;
function chooseGroup(group, initial) {
  data=group;
  const first=data.levels[data.default.level][0].date;
  $('group').value=data.default.level;
  $('level').replaceChildren(...Object.keys(data.levels).map(k=>new Option(k,k)));
  $('level').value=(initial && params.get('level')) || data.default.level;
  populateSteps(initial ? params.get('step') ?? data.default.step : data.default.step);
  $('bounds').textContent=first+' to '+data.expiry;
  for (const key of ['from','to']) {
    $(key).min=first; $(key).max=data.expiry;
    $(key).value=initial ? params.get(key) ?? data.default[key] : data.default[key];
  }
}

function populateSteps(value) {
  const last = data.levels[$('level').value]?.[0].amounts.length ?? 0;
  $('step').replaceChildren(...Array.from({length:last},(_,i)=>new Option(String(i+1),String(i+1))));
  $('step').value = String(value);
}
function selectionUrl() {
  const url = new URL(location.href);
  for (const key of ['level','step','from','to']) url.searchParams.set(key,$(key).value);
  return url;
}
// Mirror the native pay step selector with a strip of rates on the second date.
// The same comparison function resolves rows with multiple adjustments on a day.
const strip = document.createElement('section');
strip.className='step-strip';
const stripLabel = document.createElement('h3');
stripLabel.id='step-label';
const choices = document.createElement('div');
choices.setAttribute('role','group');
choices.setAttribute('aria-labelledby',stripLabel.id);
strip.append(stripLabel,choices);
$('change').after(strip);
function displaySteps(pick) {
  stripLabel.textContent='Choose a step · '+current.level+' on '+current.to;
  const focus = choices.contains(document.activeElement);
  const buttons=Array.from($('step').options, opt=>{
    const step=opt.value;
    const button=document.createElement('button');
    const caption=document.createElement('span');
    caption.textContent='Step '+step;
    const amount=document.createElement('strong');
    amount.textContent=money(compareRates(data,{...pick,step}).second);
    button.append(caption,amount);
    button.type='button';
    button.setAttribute('aria-pressed',String(step===pick.step));
    button.addEventListener('click',()=>{
      $('step').value=step;
      render(true);
    });
    return button;
  });
  choices.replaceChildren(...buttons);
  if(focus) choices.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
}

function render(updateUrl) {
  try {
    const pick = Object.fromEntries(['level','step','from','to'].map(k=>[k,$(k).value]));
    current = compareRates(data,pick);
    $('comparison').hidden = false;
    $('error').hidden = true;
    $('selected-source').href=data.sources.en.url;
    $('selected-source').textContent=data.family+' pay table · agreement expires '+data.expiry;
    $('selected-guide').href='./'+current.level.toLowerCase()+'/';
    $('selected-range').href='./ranges/?a='+current.level+'&sa='+current.step+'&date='+current.to;
    $('result-title').textContent = current.level+' · Step '+current.step;
    for (const [key,amount,effective] of [['from',current.first,current.firstEffective],['to',current.second,current.secondEffective]]) {
      $(key+'-label').textContent = current[key]; $(key+'-amount').textContent = money(amount);
      $(key+'-effective').textContent = 'Effective '+effective;
    }
    const sign = current.difference > 0 ? '+' : current.difference < 0 ? '−' : '';
    $('change').textContent = 'Change in annual rate: '+sign+money(Math.abs(current.difference))+' ('+sign+Math.abs(current.percent).toFixed(2)+'%)';
    const rows = current.rows.map(row => {
      const tr = document.createElement('tr');
      for (const [i,val] of [row.date,row.code,row.label,money(row.annual)].entries()) {
        const td = tr.insertCell(); td.textContent = val;
        if (i===1) td.className='source-code';
        if (i===3) td.className='money';
      }
      return tr;
    });
    $('rows').replaceChildren(...rows);
    displaySteps(pick);
    $('action-status').textContent = '';
    $('copy').disabled = $('download').disabled = false;
    if (updateUrl) history.replaceState(null,'',selectionUrl());
  } catch (error) {
    current = null;
    $('error').textContent = error.message; $('error').hidden = false;
    $('comparison').hidden = true;
    $('copy').disabled = $('download').disabled = true;
  }
}
chooseGroup(groups.find(g=>Object.hasOwn(g.levels,params.get('level'))) ?? root,true);
$('group').onchange=()=>{chooseGroup(groups.find(g=>g.default.level===$('group').value),false);render(true);};
$('level').onchange = () => {
  const last = data.levels[$('level').value][0].amounts.length;
  populateSteps(Math.min(last,Math.max(1,Number($('step').value))));
  render(true);
};
for (const key of ['step','from','to']) $(key).onchange = () => render(true);
$('pay-form').onsubmit = event => {
  event.preventDefault();
  render(true);
  if (current && matchMedia('(max-width:780px)').matches) {
    $('comparison').focus({preventScroll:true});
    $('comparison').scrollIntoView({block:'start'});
  }
};
$('copy').onclick = async () => {
  if (!current) return;
  const url=selectionUrl();
  try { await navigator.clipboard.writeText(url.href); $('action-status').textContent='Comparison link copied.'; }
  catch { history.replaceState(null,'',url); $('action-status').textContent='Copy the link from your address bar.'; }
};
$('download').onclick = () => {
  if (!current) return;
  const link = document.createElement('a');
  const content = {agreement:data.agreement,expiry:data.expiry,checked_at:data.checked_at,currency:data.currency,unit:data.unit,sources:data.sources,comparison:current};
  link.href=URL.createObjectURL(new Blob([JSON.stringify(content,null,2)],{type:'application/json'}));
  link.download=current.level+'-step-'+current.step+'-'+current.from+'-'+current.to+'.json';
  link.click(); setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
render(false);
