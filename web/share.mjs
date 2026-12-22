export function saveFile(content,name,type='text/csv;charset=utf-8') {
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([content],{type}));
  link.download=name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}

export async function copyLink(url,status,input) {
  input.hidden=true;
  try {
    await navigator.clipboard.writeText(url);
    status.textContent='Comparison link copied.';
  } catch {
    input.hidden=false;
    input.value=url;
    input.select();
    status.textContent='Copy the selected link.';
  }
}
