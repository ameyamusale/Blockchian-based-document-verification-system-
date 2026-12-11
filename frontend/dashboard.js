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
  if (!res.ok) {
    const data=await res.json().catch(()=>({}));
    if (res.status===401 && token) clearAccount();
    const detail=Array.isArray(data.detail) ? data.detail.map(e=>e.msg).join('. ') : data.detail;
    throw Error(detail || ('Request failed ('+res.status+')'));
  }
  return res.headers.get('content-type')?.includes('application/pdf') ? res.blob() : res.json();
}
async function photo() {
  const video=el('preview');
  const stream=await navigator.mediaDevices.getUserMedia({video:{width:640,height:480},audio:false});
  try {
    video.srcObject=stream;
    await video.play();
    video.hidden=false; video.scrollIntoView({block:'center'});
    await new Promise(r=>setTimeout(r,2000));
    const canvas=document.createElement('canvas');
    canvas.width=video.videoWidth; canvas.height=video.videoHeight;
    canvas.getContext('2d').drawImage(video,0,0);
    return await new Promise(r=>canvas.toBlob(r,'image/jpeg'));
  } finally { stream.getTracks().forEach(t=>t.stop()); video.srcObject=null; video.hidden=true; }
}
let user=null;
let busy=false;
const file=()=>el('pdf').files[0];
const isPDF=()=>file()?.name.toLowerCase().endsWith('.pdf');
function write(id,text){el(id).textContent=text;}
function line(id,text){const p=document.createElement('p');p.textContent=text;el(id).append(p);}
function controls(){
  document.querySelectorAll('button,input').forEach(n=>n.disabled=busy);
  if(busy)return;
  el('analyze').disabled=!file();
  el('register').disabled=!file() || !user;
  el('sign').disabled=!isPDF() || !user?.face_enrolled || !user?.signature_saved;
  el('records').disabled=!user;
  el('credentials').hidden=!!user;
  el('profile').hidden=!user;
  write('who',user?.email || 'Signed out');
  write('assets',user ? [
    user.face_enrolled?(user.face_photo_saved?'Face photo and template enrolled':'Face template enrolled'):'Face enrollment needed',
    user.signature_saved?'Signature saved':'Signature image needed',
  ].join(' · ') : '');
  write('docHint',user?'Signing requires a PDF, face enrollment and a saved signature. VeriTrust’s demo certificate signs the approved file.':'Sign in to register or sign a file.');
}
function clearAccount(){
  token='';user=null;
  write('recordList','Sign in to view your approvals and registrations.');
  el('consent').checked=false;el('ink').value='';el('password').value='';
}
function chainText(r){
  if(!r.available)return 'Local chain unavailable';
  return r.verified?'Registered by '+r.registrar+' · '+new Date(r.timestamp*1000).toLocaleString():'No registration found';
}
function resetResults(){
  el('results').hidden=true;
  for(const id of ['fields','verdict','chain','crypto','forensic','documentMessage','filename'])write(id,'');
}
el('pdf').onchange=()=>{resetResults();controls();};
async function analyze(){
  const chosen=file();
  if(chosen.size>10*1024*1024)throw Error('Select a document of 10 MB or less.');
  resetResults();el('results').hidden=false;write('filename',chosen.name);
  const payload=()=>form({file:chosen});
  const analysis=api('upload',payload()).then(r=>{
    line('verdict',r.status+' · checklist score '+r.trust_score+'%');
    line('verdict',r.reference.matches_reference ? 'Exact reference match · '+r.reference.reference_type : 'No exact reference match');
    for(const c of r.checks)line('verdict',c.label+' · '+(c.label==='Blockchain hash matched'&&!r.blockchain.available?'Unavailable':c.passed?'Passed':'Failed'));
    line('fields','Extraction method · '+r.extraction.method);
    if(r.extraction.warning)line('fields',r.extraction.warning);
    for(const [key,label] of Object.entries({name:'Name',roll_number:'Enrollment',university:'University',semester:'Semester',cgpa:'CGPA',total_marks:'Total marks'}))line('fields',label+' · '+(r.document[key]??'Unavailable'));
    for(const subject of r.document.subjects || [])line('fields',[subject.code,subject.name,subject.marks].filter(v=>v!=null).join(' · '));
    line('fields','SHA-256 · '+r.hash);
    window.renderTamperingPanel(el('forensic'),r);
  }).catch(e=>{write('verdict',e.message);write('forensic','Forensic analysis unavailable for this upload.');});
  const chain=api('registry/lookup',payload()).then(r=>write('chain',chainText(r))).catch(e=>write('chain',e.message));
  const signature=isPDF()?api('signature/verify',payload()).then(r=>write('crypto',r.valid?'Valid VeriTrust signature covering the entire PDF':'No valid VeriTrust signature')).catch(e=>write('crypto',e.message)):write('crypto','PDF files only');
  await Promise.all([analysis,chain,signature]);
}
async function profile(){user=await api('me');}
async function history(){
  const rows=await api('records');write('recordList',rows.length?'':'No document records yet.');
  for(const r of rows.reverse()){
    line('recordList',r.kind==='registration'?'Registration · '+r.hash+' · Transaction '+r.transaction:'Signing approval · '+r.approved+' · Original '+r.original_hash+' · Signed '+r.signed_hash);
  }
}
async function login(){
  token=(await api('login',credentials(),true)).access_token;el('password').value='';
  await profile();await history();
}
function credentials(){return JSON.stringify({email:el('email').value,password:el('password').value});}
function action(id,message,work){
  el(id).onclick=async()=>{
    if(busy)return;
    busy=true;controls();write(message,'Working…');
    try {const result=await work();write(message,result || '');}
    catch(e){write(message,e.message);}
    finally{busy=false;controls();}
  };
}
action('analyze','documentMessage',analyze);
action('search','hashMessage',async()=>{
  const hash=el('digest').value.trim();
  if(!/^[a-f0-9]{64}$/i.test(hash))throw Error('Enter a 64-character hexadecimal hash.');
  return chainText(await api('document/'+hash));
});
action('signup','accountMessage',async()=>{await api('signup',credentials(),true);await login();return 'Account created.';});
action('login','accountMessage',login);
action('logout','accountMessage',async()=>{await api('logout',form({}));clearAccount();resetResults();el('pdf').value='';return 'Logged out.';});
action('records','accountMessage',history);
action('enroll','accountMessage',async()=>{
  if(!el('consent').checked)throw Error('Confirm your consent before enrollment.');
  await api('face',form({file:await photo(),consent:'true'}));await profile();return 'Face enrolled.';
});
action('save','accountMessage',async()=>{await api('signature',form({file:el('ink').files[0]}));await profile();return 'Signature saved.';});
action('register','documentMessage',async()=>{
  const r=await api('registry/register',form({file:file()}));
  await analyze();return 'Confirmed transaction · '+r.transaction;
});
action('sign','documentMessage',async()=>{
  const input=file();
  const {challenge}=await api('challenge',form({file:input}));
  const signed=await api('sign',form({challenge,file:input,capture:await photo()}));
  const url=URL.createObjectURL(signed);
  const link=document.createElement('a');link.href=url;link.download='VeriTrust-signed.pdf';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
  return 'Approval recorded. Select the downloaded signed PDF to verify or register its new hash.';
});
controls();
fetch('/health').then(r=>{if(!r.ok)throw Error();write('health','Service online');}).catch(()=>write('health','Service offline'));
