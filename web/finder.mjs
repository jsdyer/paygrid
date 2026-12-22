import {findLevels,formatPay} from './salary.mjs';
const $=id=>document.getElementById(id);

export function installFinder(groups,choose) {
  const form=$('finder'), input=$('job'), menu=$('suggestions'), list=$('options');
  let index=-1, results=[];
  function close() {
    menu.hidden=true;
    input.setAttribute('aria-expanded','false');
    input.removeAttribute('aria-activedescendant');
    index=-1;
  }
  function select(i) {
    if(!results[i])return;
    close();
    input.value='';
    choose(results[i]);
  }
  function show() {
    const query=input.value.trim();
    results=findLevels(groups,query);
    index=-1;
    input.removeAttribute('aria-activedescendant');
    $('result-count').textContent=results.length
      ? results.length+(results.length===1?' level':' levels')+' · final annual rates in each agreement'
      : 'No saved level matches. Try a job such as customs or a code like IT-02.';
    list.replaceChildren(...results.map(({level,group,row},i)=>{
      const option=document.createElement('li');
      option.setAttribute('role','option');
      option.setAttribute('aria-selected','false');
      option.id='match-'+i;
      const heading=document.createElement('b');
      heading.textContent=level;
      const text=document.createElement('small');
      text.textContent=group.family;
      const band=document.createElement('span');
      band.textContent=formatPay(row.amounts[0])+' – '+formatPay(row.amounts.at(-1));
      const date=document.createElement('small');
      date.textContent='Effective '+row.date;
      option.append(heading,text,band,date);
      option.onclick=()=>select(i);
      return option;
    }));
    menu.hidden=false;
    list.scrollTop=0;
    input.setAttribute('aria-expanded','true');
  }
  form.hidden=false;
  input.oninput=show;
  input.onclick=()=>{if(menu.hidden)show();};
  input.onkeydown=event=>{
    if(event.key==='Escape'){event.preventDefault();close();return;}
    if(!['ArrowDown','ArrowUp'].includes(event.key))return;
    event.preventDefault();
    if(menu.hidden)show();
    if(!results.length)return;
    list.children[index]?.setAttribute('aria-selected','false');
    index=event.key==='ArrowDown'?Math.min(results.length-1,index+1):index<0?results.length-1:Math.max(0,index-1);
    const item=list.children[index];
    item.setAttribute('aria-selected','true');
    input.setAttribute('aria-activedescendant',item.id);
    item.scrollIntoView({block:'nearest'});
  };
  form.onsubmit=event=>{
    event.preventDefault();
    input.focus();
    if(menu.hidden)show();
    if(index>=0 || results.length===1)select(Math.max(0,index));
  };
  for(const example of form.querySelectorAll('.try button'))example.onclick=()=>{
    input.value=example.textContent;
    show();
    if(results.length===1)select(0);
    else input.focus();
  };
  document.addEventListener('pointerdown',event=>{if(!form.contains(event.target))close();});
  document.addEventListener('focusin',event=>{if(event.target!==input&&!event.target.closest('.find-field'))close();});
}
