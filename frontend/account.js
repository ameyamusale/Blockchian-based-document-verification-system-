const el = id => document.getElementById(id);
let token = '';
function form(fields) {
  const body = new FormData();
  for (const [name,value] of Object.entries(fields)) {
    if (!value) throw Error('Choose the required file first.');
    body.append(name,value);
  }
  return body;
}
async function api(path, body, json=false) {
  const headers = {};
  if (token) headers.Authorization = 'Bearer '+token;
  if (json) headers['Content-Type']='application/json';
  const res=await fetch('/api/'+path,{method:body?'POST':'GET',headers,body});
  if (!res.ok) throw Error((await res.json()).detail || res.statusText);
  return res.headers.get('content-type')?.includes('application/pdf') ? res.blob() : res.json();
}
async function photo() {
  const video=el('preview');
  const stream=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480},audio:false});
  try {
    video.srcObject=stream;
    await video.play();
    el('status').textContent='Look at the camera. Capturing in two seconds.';
    await new Promise(r=>setTimeout(r,2000));
    const canvas=document.createElement('canvas');
    canvas.width=video.videoWidth; canvas.height=video.videoHeight;
    canvas.getContext('2d').drawImage(video,0,0);
    return await new Promise(r=>canvas.toBlob(r,'image/jpeg'));
  } finally { stream.getTracks().forEach(t=>t.stop()); video.srcObject=null; }
}
const selected=()=>el('pdf').files[0];
const credentials=()=>JSON.stringify({email:el('email').value,password:el('password').value});
const actions={
  signup:()=>api('signup',credentials(),true),
  login:async()=>{token=(await api('login',credentials(),true)).access_token;el('password').value=''; return api('me');},
  me:()=>api('me'), logout:async()=>{const result=await api('logout',form({}));token='';sessionStorage.removeItem('veritrust_result');return result;},
  enroll:async()=>{if (!el('consent').checked) throw Error('Consent is required.');return api('face',form({file:await photo(),consent:'true'}));},
  save:()=>api('signature',form({file:el('ink').files[0]})),
  register:()=>api('registry/register',form({file:selected()})),
  lookup:()=>api('registry/lookup',form({file:selected()})),
  verify:()=>api('signature/verify',form({file:selected()})),
  records:()=>api('records'),
  sign:async()=>{
    const file=selected();
    const {challenge}=await api('challenge',form({file}));
    const blob=await api('sign',form({file,challenge,capture:await photo()}));
    const url=URL.createObjectURL(blob);
    const link=document.createElement('a');link.href=url;link.download='VeriTrust-signed.pdf';link.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
    return 'Signed PDF downloaded.';
  }
};
for (const [id,action] of Object.entries(actions)) {
  el(id).onclick=async()=>{
    el(id).disabled=true;
    try { el('status').textContent=JSON.stringify(await action(),null,2); }
    catch(e) { el('status').textContent=String(e.message); }
    finally { el(id).disabled=false; }
  };
}
