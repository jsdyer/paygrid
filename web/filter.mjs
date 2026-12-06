import {matchesJob} from './model.mjs';
const input=document.getElementById('lookup');
const groups=[...document.querySelectorAll('.level-set')];
function filter() {
  let count=0;
  for(const group of groups){
    const family=group.querySelector('strong').textContent;
    let found=0;
    for(const a of group.querySelectorAll('a')){
      a.hidden=!matchesJob(a.textContent,family,input.value);
      if(!a.hidden)found++;
    }
    group.hidden=!found;
    count+=found;
  }
  document.getElementById('found').textContent=count===0?'No matching level in the saved tables. Try a broader term.':count+' matching '+(count===1?'level':'levels')+'.';
}
input.parentElement.hidden=false;
input.oninput=filter;
filter();
