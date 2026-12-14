import {useState,useEffect,useRef} from 'react'
import {ArrowLeft,ArrowRight,Upload,Download} from 'lucide-react'
import {get} from './model'
import './faultlab.css'

type Item={label:number,group:string,path:string,predicted:number,fold:number}
type Study={labels:string[],counts:number[],items:Item[],accuracy:number,balanced:number,macro_f1:number,confusion:number[][]}
type Result={index:number,prediction:number,runner:number,prob:number[],image:string}
const pct=(v:number)=>(100*v).toFixed(1)+'%'
export default function FaultLab(){
 const [data,setData]=useState<Study>(),[idx,setIdx]=useState(0),[result,setResult]=useState<Result>(),[error,setError]=useState('')
 const [overlay,show]=useState(false),[onlyMiss,filter]=useState(false)
 const pending=useRef(0),file=useRef<HTMLInputElement>(null)
 async function run(index:number,upload?:File){
  const token=++pending.current
  setResult(undefined);setError('');setIdx(index)
  try{
   const body=new FormData()
   body.append('file',upload||await (await fetch('/api/lab/frame/'+index)).blob(),'sample.bmp')
   const r=await fetch('/api/lab/predict',{method:'POST',body})
   const j=await r.json()
   if(token!==pending.current)return
   if(!r.ok)throw Error(j.detail||'Unable to classify')
   if(upload){setIdx(j.index);filter(false)}
   setResult(j)
  }catch(e){if(token===pending.current)setError(String(e))}
 }
 useEffect(()=>{let active=true;get('lab').then((d:Study)=>{if(active){setData(d);run(d.items.findIndex(i=>i.label===1))}}).catch(()=>setError('Study unavailable. Check the local server.'));return()=>{active=false;pending.current++}},[])
 if(!data)return <p>{error||'Opening study…'}</p>
 const {items,labels}=data, item=items[idx], eligible=items.map((_,i)=>i).filter(i=>!onlyMiss||items[i].label!==items[i].predicted)
 const next=(n:number)=>run(eligible[(eligible.indexOf(idx)+n+eligible.length)%eligible.length])
 return <div className="faultlab">
 <div className="fltools"><strong>BNUT study · 369 images</strong>
 <select aria-label="Condition folder" value={item.group} onChange={e=>{filter(false);run(items.findIndex(i=>i.group===e.target.value))}}>
 {[...new Set(items.map(i=>i.group))].map(g=><option key={g} value={g}>{labels[items.find(i=>i.group===g)!.label]} · {g}</option>)}</select>
 <button aria-pressed={onlyMiss} onClick={()=>{filter(!onlyMiss);if(!onlyMiss)run(items.findIndex(i=>i.label!==i.predicted))}}>Errors only</button>
 <input hidden type="file" ref={file} accept=".bmp" onChange={e=>{const f=e.target.files?.[0];if(f)run(idx,f);e.target.value=''}}/>
 <button className="primary" onClick={()=>file.current?.click()}><Upload size={16}/>Study BMP</button></div>
 <div className="flgrid"><article className="card">
 <div className="fltools"><strong>{item.path.split('/').pop()}</strong><button aria-pressed={overlay} onClick={()=>show(!overlay)}>Explain prediction</button><a href={'/api/lab/frame/'+idx} download={item.path.split('/').pop()} aria-label="Download BMP"><Download size={18}/></a></div>
 <img src={overlay&&result?result.image:'/api/lab/frame/'+idx} alt="Motor study frame"/>
 <div className="fltools"><button onClick={()=>next(-1)} aria-label="Previous frame"><ArrowLeft/></button><input aria-label="Frame" type="range" min={0} max={eligible.length-1} value={eligible.indexOf(idx)} onChange={e=>run(eligible[+e.target.value])}/><span>{eligible.indexOf(idx)+1} / {eligible.length}</span><button onClick={()=>next(1)} aria-label="Next frame"><ArrowRight/></button></div>
 <p>{overlay&&result?'Amber supports the top class. Blue supports the runner-up ('+labels[result.runner]+'). The colors show linear model contributions, not temperature.':'The study uses false-color images. The original files contain no Celsius grid.'}</p>
 </article>
 <article className="card"><small>HELD-OUT PREDICTION · FOLD {item.fold+1}</small>
 {error?<p role="alert">{error} <button onClick={()=>run(idx)}>Retry frame</button></p>:!result?<p>Scoring frame…</p>:<>
 <h2>{labels[result.prediction]}</h2>
 <div className={'fltag '+(result.prediction!==item.label?'flmiss':'')}>{result.prediction===item.label?'Matched':'Missed'} · Reference label is {labels[item.label].toLowerCase()}</div>
 {labels.map((l,i)=><div className="flbar" key={l}><div>{l}<b>{pct(result.prob[i])}</b></div><div><i style={{width:pct(result.prob[i]),background:i===result.prediction?'#8263dd':'#b9b2c9'}}/></div></div>)}
 <p>These scores are uncalibrated. Only original study frames are accepted. The selected model excluded this block during training.</p></>}
 </article></div>
 <div className="flgrid"><article className="card"><h3>Where the model gets confused</h3><p>Rows show reference labels. Columns show predictions.</p>
 <div style={{overflowX:'auto'}}><table><thead><tr><th>Reference</th>{['Healthy','Fan','Rotor','Stator'].map(l=><th key={l}>{l}</th>)}</tr></thead><tbody>
 {data.confusion.map((r,i)=><tr key={i}><th>{labels[i]}</th>{r.map((v,j)=><td key={j} style={{background:v?i===j?'#e6f7ef':'#ffebe2':'transparent'}}>{v}</td>)}</tr>)}</tbody></table></div></article>
 <article className="card"><small>FOUR BLOCKED FOLDS</small><h2>{pct(data.balanced)} balanced accuracy</h2>
 <p>Accuracy {pct(data.accuracy)} · Macro F1 {pct(data.macro_f1)}. Always predicting stator earns 77.5% accuracy but only 25% balanced accuracy.</p>
 <p>95 winding-fault images were classified as healthy. Adjacent frames can resemble one another. These results do not establish performance on new motors.</p>
 </article></div>
 <p>Najafi, Baleghi & Mirimani · <a href="https://doi.org/10.17632/m4sbt8hbvk.3">BNUT dataset v3</a> · CC BY 4.0 · <a href="https://doi.org/10.1109/ICSPIS51611.2020.9349599">Related paper</a></p>
 </div>
}
