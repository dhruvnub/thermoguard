const el = id => document.getElementById(id);
const group=el('group'), slider=el('position'), canvas=el('heat'), original=el('original');
const ctx=canvas.getContext('2d');
const width=160,height=120;
const colours=[[20,12,43],[65,23,112],[144,36,118],[223,68,73],[250,150,45],[255,243,166]];
const memory=new Map();
let sets,timer=0,request=0,current=null;
const showPhoto=on=>{
 original.hidden=!on; canvas.hidden=on;
 el('mapBtn').setAttribute('aria-pressed',String(!on));
 el('photoBtn').setAttribute('aria-pressed',String(on));
};
function colour(v){
 const p=Math.max(0,Math.min(4.999,(v-20)/20)),i=Math.floor(p);
 return colours[i].map((c,j)=>Math.round(c+(p-i)*(colours[i+1][j]-c)));
}
function draw(data,x,y){
 const small=document.createElement('canvas');small.width=width;small.height=height;
 const g=small.getContext('2d'), image=g.createImageData(width,height);
 data.forEach((v,i)=>image.data.set([...colour(v),255],i*4));
 g.putImageData(image,0,0);ctx.drawImage(small,0,0,640,480);
 if(el('region').value==='center'){
  ctx.fillStyle='#0007';ctx.fillRect(0,0,212,480);ctx.fillRect(424,0,216,480);
 }
 const px=x*4+2,py=y*4+2;
 for(const [stroke,w] of [['#16262a',5],['#fff',2]]){
  ctx.beginPath();ctx.arc(px,py,12,0,2*Math.PI);ctx.strokeStyle=stroke;ctx.lineWidth=w;ctx.stroke();
 }
}
function stats(data){
 const center=el('region').value==='center';
 let peak=-Infinity,index=0,sum=0;const region=[];
 data.forEach((v,i)=>{
  const x=i%width;
  if(center&&(x<53||x>=106))return;
  if(v>peak){peak=v;index=i;}
  region.push(v);sum+=v;
 });
 region.sort((a,b)=>a-b);
 const at=(region.length-1)*.75,i=Math.floor(at);
 const contrast=peak-(region[i]+(region[Math.ceil(at)]-region[i])*(at-i));
 return {peak,mean:sum/region.length,contrast,index};
}
function render(){
 if(!current)return;
 const {data}=current, {peak,mean,contrast,index}=stats(data);
 draw(data,index%width,Math.floor(index/width));
 const format=n=>n.toFixed(2)+' °C';
 for(const [key,value] of Object.entries({peak,mean,contrast}))el(key).textContent=format(value);
 const warning=el('warning').valueAsNumber, critical=el('critical').valueAsNumber;
 const invalid=!Number.isFinite(warning)||!Number.isFinite(critical)||critical<=warning;
 const status=invalid?'Set a critical threshold above warning':peak>=critical?'Critical':peak>=warning||contrast>=20?'Warning':'Normal';
 el('status').textContent=status;
 el('status').className=invalid?'warning':status.toLowerCase();
}
function trend(list,at){
 const values=list.map(x=>x.peak), min=Math.min(...values)-3,max=Math.max(...values)+3;
 const x=i=>8+i*304/Math.max(1,values.length-1),y=v=>85-(v-min)*75/(max-min);
 const points=values.map((v,i)=>x(i)+','+y(v)).join(' ');
 el('plot').innerHTML='<polyline points="'+points+'" fill="none" stroke="#146758" stroke-width="3"/><circle cx="'+x(at)+'" cy="'+y(values[at])+'" r="5" fill="#bd4d29"/>';
}
async function load(){
 const id=++request,list=sets[group.value].frames,at=Number(slider.value),f=list[at];
 current=null;
 try{
  if(!memory.has(f.id)){
   const res=await fetch('./frames/'+f.id+'.csv');if(!res.ok)throw Error('Frame missing');
   const data=(await res.text()).trim().split(/[,\s]+/).map(Number);
   if(data.length!==width*height||!data.every(Number.isFinite))throw Error('Invalid temperature grid');
   memory.set(f.id,data);
  }
  if(id!==request)return;
  current={id:f.id,data:memory.get(f.id)};
  original.src='./frames/'+f.id+'.jpg';
  el('frameId').textContent=f.id+' · Frame '+(at+1)+' / '+list.length;
  render();trend(list,at);
 }catch{if(id===request)el('status').textContent='Could not load frame. Try a different recording.';}
}
function stop(){clearInterval(timer);timer=0;el('play').textContent='Play recording';}
function select(at=0){stop();slider.max=sets[group.value].frames.length-1;slider.value=at;load();}
el('play').onclick=()=>{
 if(timer){stop();return;}
 el('play').textContent='Pause';
 timer=setInterval(()=>{if(current){slider.value=(Number(slider.value)+1)%(Number(slider.max)+1);load();}},750);
};
group.onchange=()=>select();
slider.oninput=load;
el('mapBtn').onclick=()=>showPhoto(false);el('photoBtn').onclick=()=>showPhoto(true);
for(const id of ['region','warning','critical'])el(id).oninput=render;
el('download').onclick=()=>{if(!current)return;const a=document.createElement('a');a.href='./frames/'+current.id+'.csv';a.download=current.id+'.csv';a.click();};
fetch('./catalog.json').then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{
 sets=data;
 for(const [key,value] of Object.entries(sets))group.add(new Option(value.label,key));
 group.value='CML';
 select(sets.CML.frames.findIndex(f=>f.id==='FLIR0510'));
}).catch(()=>el('status').textContent='The study library could not be loaded.');
