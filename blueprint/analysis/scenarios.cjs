/* R4 offline sensitivity study. Inputs are synthetic. Use --csv to print full results to stdout. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const engine=vm.runInThisContext(fs.readFileSync(path.join(__dirname,'physics.js'),'utf8')+'\nPhysics;');
const table=[];
function assess(s,cut){
 const issues=[];
 if(cut>=0)issues.push('cut');
 if(s.abort)issues.push('abort');
 if(s.flight_s>0)issues.push('load');
 if(s.saturated>0)issues.push('clipping');
 if(s.tilt_deg>=5)issues.push('tilt');
 if(s.max_slide_mm>4.35||s.abs_swing_deg>3.60||s.min_slide_mm< -2.75)issues.push('travel');
 if(s.min_slide_mm< -1.98)issues.push('loom');
 if(s.slip_mm>1)issues.push('slip');
 if(Math.abs(s.yaw_deg)>=5||Math.abs(s.y_mm)>=10)issues.push('drift');
 if(Math.abs(s.x_mm/s.goal_mm-1)>.20)issues.push('progress');
 return issues.join('|')||'within_screen';
}
const heavy={mass:1.767106,mu:.50};
const extreme={mass:1.767106,mu:.25,delay:.050,lash:.35,derate:.45};
const cases=[
 ['nominal20',{cycles:20}],['loaded_up20',{...heavy,slope:.45,cycles:20}],['loaded_down20',{...heavy,slope:-.45,cycles:20}],
 ['nominal',{}],['mass_only',{mass:1.767106}],['friction_only',{mu:.50}],['combined',heavy],
 ['stress_up',{...extreme,slope:2}],['stress_down',{...extreme,slope:-2}],
 ['iter7',{iterations:7}],['iter28',{iterations:28}],
 ...[.11,.37,.61,.81,1.09,1.40].map((q,i)=>['loss'+(i+1),{cut:Math.round((1.55+q)*100)/100}])];
for(const [id,opts] of cases) for(const direction of ['walk','reverse']){
 const cfg={...engine.defaults,cycles:3,...opts,direction};
 const {stats:s,frames:f}=engine.simulate(cfg);
 assert.ok(Object.values(s).every(Number.isFinite)&&f.length);
 const {cycles,mass,mu,slope,delay,lash,derate,iterations,cut}=cfg;
 const start=cut>=0?f.findIndex(r=>r[0]>=cut):-1;
 let move='',drift='',minLoad='',lossTime='';
 if(cut>=0){
  assert.ok(start>=0);
  // Allow one 1 ms step for a floating-point comparison at the cut boundary.
  const tail=f.slice(start+1);
  assert.ok(tail.length&&tail.every(r=>r.slice(24,28).every(x=>x===0)));
  move=Math.max(...tail.map(r=>Math.hypot(r[1]-f[start][1],r[2]-f[start][2])*1000));
  drift=Math.abs(1000*(f.at(-1)[1]-f[start][1]));
  minLoad=Math.min(...tail.map(r=>r[21]+r[22]+r[23]));
  lossTime=f.at(-1)[0]-f[start][0];
 }
 const hit=f.find(r=>r[29]>.001);
 const data={id,direction,cycles,mass,mu,slope,delay,lash,derate,iterations,cut,
   screen:assess(s,cut),...s,progress_ratio:s.x_mm/s.goal_mm,loom_reserve_mm:s.min_slide_mm+1.98,
   first_saved_slip_over_1mm_s:hit?hit[0]:'',post_loss_window_s:lossTime,
   peak_planar_excursion_after_loss_mm:move,net_abs_x_after_loss_mm:drift,min_sampled_after_loss_N:minLoad};
 table.push(data);
 if(!process.argv.includes('--csv')) console.log(id,direction,data.screen,s.x_mm.toFixed(3),s.slip_mm.toFixed(4),s.min_slide_mm.toFixed(4),move);
}
assert.equal(table.length,34);
if (process.argv.includes('--csv')) {
  console.log([Object.keys(table[0]).join(','),...table.map(r=>Object.values(r).map(x=>typeof x==='number'?+x.toFixed(9):x).join(','))].join('\n'));
}
