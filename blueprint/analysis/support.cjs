/* Train and evaluate the support estimator on synthetic runs in memory. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict');
const file=name=>path.join(__dirname,name);
const physics=vm.runInNewContext(fs.readFileSync(file('physics.js'),'utf8')+'\nPhysics');
const classes=['center','outer','transfer'];

// The same two functions are embedded verbatim in the browser runtime.
function features(frames,index){
  if(!Array.isArray(frames)||!Number.isInteger(index)||index<10||index>=frames.length)return null;
  const history=[];
  for(let i=index;i>=index-10;i--){
    const f=frames[i];
    if(!f||f.length!==31||![0,6,9,12,13,14,15,16].every(j=>Number.isFinite(f[j])))return null;
    if(i<index&&Math.abs(frames[i+1][0]-f[0]-.01)>1e-7)return null;
    const x=f[6],y=f[9],z=f[12];
    if(Math.abs(x*x+y*y+z*z-1)>.001||z<.90||
       Math.abs(f[13])>.02||Math.abs(f[15])>.02||Math.abs(f[14])>.3||Math.abs(f[16])>.3)return null;
    // Relative side-to-center low corner height in millimeters, not an impulse.
    function relative(j,sign){
      const a=f[j+1],s=Math.sin(a),c=Math.cos(a);
      const up=x*c+z*s;
      const dz=1000*f[j]*z+212.97*(z-z*c+x*s);
      return dz+sign*88.9*y+22*Math.abs(y)+32.5*(Math.abs(x)-Math.abs(up));
    }
    const a=relative(13,1),b=relative(15,-1);
    history.push([(a+b)/2,Math.abs(a-b)/2]);
  }
  const [m,d]=history[0],f=frames[index];
  const out=[m/.10,d/.10,(m-d)/.10,(m+d)/.10,Math.abs(f[6])/.015,Math.abs(f[9])/.001];
  for(const k of [1,3,10]){
    const h=history[k];
    out.push((m-h[0])/(.025*k),(d-h[1])/(.025*k));
  }
  return out.map(v=>Math.asinh(v)*.5);
}
function runtime(model,extract){
  const {w,n,h,labels}=model;
  const unknown=()=>({label:'unknown',confidence:0,scores:[0,0,0]});
  function predict(frames,index){
    const x=extract(frames,index);
    if(!x)return unknown();
    let p=0;
    const hidden=[];
    for(let j=0;j<h;j++){
      let v=w[p++];
      for(let i=0;i<n;i++)v+=w[p++]*x[i];
      hidden.push(Math.tanh(v));
    }
    const logits=[];
    for(let j=0;j<3;j++){
      let v=w[p++];
      for(let i=0;i<h;i++)v+=w[p++]*hidden[i];
      logits.push(v);
    }
    const high=Math.max(...logits),e=logits.map(z=>Math.exp(z-high));
    const sum=e[0]+e[1]+e[2],scores=e.map(v=>v/sum);
    const best=logits.indexOf(high);
    return {label:labels[best],confidence:scores[best],scores};
  }
  return Object.freeze({predict});
}

function random(seed){
  return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
}
function dataset(names,count,seed){
  const rng=random(seed),range=(lo,hi)=>lo+(hi-lo)*rng();
  const runs=[];
  for(const profile of names)for(const direction of ['walk','reverse'])for(let trial=0;trial<count;trial++){
    const options={profile,direction,cycles:trial%2+1};
    if(trial)Object.assign(options,{
      mass:range(1.45,1.78),mu:range(.38,.86),slope:range(-1.4,1.4),
      skew:range(-.025,.025),offset:range(-.003,.003),derate:range(.56,.79),
      kground:range(34000,57000),delay:range(.008,.034),lash:range(.06,.22),
      pattern:['zmmmm','amppm','bpmpm'][trial%3],err:range(-.07,.07)
    });
    const {frames,stats}=physics.simulate(options);
    assert.equal(stats.abort,0,'Aborted case needs explicit disposition');
    const run={profile,direction,trial,frames,rows:[],excluded:0};
    for(let i=10;i<frames.length;i++){
      const f=frames[i],total=f[21]+f[22]+f[23];
      if(!(total>1)){run.excluded++;continue;}
      const ratio=f[22]/total;
      const y=ratio>.8?0:ratio<.2?1:2;
      const x=features(frames,i);
      assert.ok(x&&x.every(Number.isFinite));
      run.rows.push({x,y,i});
    }
    assert.ok(run.rows.length>0);runs.push(run);
  }
  return runs;
}
function train(rows){
  const rng=random(84022026),n=rows[0].x.length,h=12,batch=64;
  const out=(n+1)*h,size=out+3*(h+1);
  const w=Float64Array.from({length:size},()=>.45*(2*rng()-1));
  const grad=new Float64Array(size),m=new Float64Array(size),v=new Float64Array(size);
  const hidden=new Float64Array(h),back=new Float64Array(h),pred=new Float64Array(3);
  let step=0;
  for(let epoch=0;epoch<20;epoch++){
    for(let i=rows.length-1;i>0;i--){
      const j=Math.floor(rng()*(i+1));[rows[i],rows[j]]=[rows[j],rows[i]];
    }
    for(let start=0;start<rows.length;start+=batch){
      const stop=Math.min(start+batch,rows.length);
      grad.fill(0);
      for(let k=start;k<stop;k++){
        const {x,y}=rows[k];let p=0;
        for(let j=0;j<h;j++){
          let z=w[p++];
          for(let i=0;i<n;i++)z+=w[p++]*x[i];
          hidden[j]=Math.tanh(z);
        }
        let norm=0;
        for(let j=0;j<3;j++){
          let z=w[p++];
          for(let i=0;i<h;i++)z+=w[p++]*hidden[i];
          pred[j]=Math.exp(z);norm+=pred[j];
        }
        back.fill(0);p=out;
        for(let j=0;j<3;j++){
          const d=pred[j]/norm-(y===j?1:0);
          grad[p++]+=d;
          for(let i=0;i<h;i++){back[i]+=d*w[p];grad[p++]+=d*hidden[i];}
        }
        p=0;
        for(let j=0;j<h;j++){
          const d=back[j]*(1-hidden[j]*hidden[j]);
          grad[p++]+=d;
          for(let i=0;i<n;i++)grad[p++]+=d*x[i];
        }
      }
      step++;
      const lr=(epoch<15?.006:.0015)*Math.sqrt(1-.999**step)/(1-.9**step);
      for(let i=0;i<size;i++){
        const g=grad[i]/(stop-start);
        m[i]=.9*m[i]+.1*g;
        v[i]=.999*v[i]+.001*g*g;
        w[i]-=lr*m[i]/(Math.sqrt(v[i])+1e-8);
      }
    }
  }
  assert.ok(w.every(Number.isFinite));
  return {n,h,labels:classes,w:Array.from(w,q=>Number(q.toFixed(8)))};
}
function score(runs,classifier){
  const counts=classes.map(()=>[0,0,0]);
  let n=0,right=0,worst=1,runMean=0,excluded=0,boundary=0,boundRight=0;
  for(const run of runs){
    let hit=0,prev=null;
    excluded+=run.excluded;
    for(const row of run.rows){
      const label=classifier(row,run),correct=Number(row.y===label);
      assert.ok([0,1,2].includes(label));
      counts[row.y][label]++;n++;right+=correct;hit+=correct;
      if(prev&&row.i===prev.i+1&&prev.y!==row.y){boundary++;boundRight+=correct;}
      prev=row;
    }
    const accuracy=hit/run.rows.length;
    runMean+=accuracy;worst=Math.min(worst,accuracy);
  }
  const pct=x=>+(100*x).toFixed(3);
  const recall=counts.map((row,k)=>pct(row[k]/row.reduce((a,b)=>a+b,0)));
  const macroF1=pct(counts.reduce((s,r,k)=>s+2*r[k]/(r.reduce((a,b)=>a+b,0)+counts.reduce((a,b)=>a+b[k],0)),0)/3);
  return {runs:runs.length,frames:n,excludedLowLoad:excluded,right,accuracy:pct(right/n),runMean:pct(runMean/runs.length),
    worstRun:pct(worst),macroF1,recall,transitionRight:boundRight,transitions:boundary,counts};
}
const training=dataset(['old','soft5','tap3','pivot1'],5,32006);
const fit=training.flatMap(r=>r.rows);
const model=train(fit);
const output='/* gpTARS R4 · synthetic support classifier. Generated by monitor-train.cjs. */\nconst Monitor = ('+runtime.toString()+')('+JSON.stringify(model)+',\n'+features.toString()+');\n';
const monitor=vm.runInNewContext(output+'\nMonitor');
const predict=(row,run)=>classes.indexOf(monitor.predict(run.frames,row.i).label);
const totals=classes.map((_,i)=>fit.filter(r=>r.y===i).length);
const majority=totals.indexOf(Math.max(...totals));
// Independent one-feature baseline. Fit both ordered cut points on training runs only.
let rule={right:-1};
for(let ai=-50;ai<=0;ai++)for(let bi=1;bi<=50;bi++){
  const a=ai/50,b=bi/50;
  const right=fit.reduce((hits,r)=>hits+Number(r.y===(r.x[0]<a?1:r.x[0]>b?0:2)),0);
  if(right>rule.right)rule={a,b,right};
}
const baseline=r=>r.x[0]<rule.a?1:r.x[0]>rule.b?0:2;
const describe=(tag,group)=>console.log(tag,JSON.stringify(score(group,predict)));
console.log('Runtime',process.version,'· parameters',model.w.length,'· bytes',Buffer.byteLength(output));
console.log('Training labels',totals.join(' / '),'· geometric baseline thresholds in transformed feature units',rule.a.toFixed(3),rule.b.toFixed(3));
describe('Train',training);
const dev=dataset(['soft8'],3,77003);
describe('Development',dev);
const held=dataset(['steady','soft7','pivot4'],4,98007);
describe('Held-out',held);
console.log('Held-out majority baseline',JSON.stringify(score(held,()=>majority)));
console.log('Held-out geometric baseline',JSON.stringify(score(held,baseline)));
for(const profile of ['steady','soft7','pivot4'])describe(profile,held.filter(r=>r.profile===profile));
describe('Held-out nominal',held.filter(r=>!r.trial));
describe('Held-out perturbed',held.filter(r=>r.trial));
