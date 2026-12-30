/*
MIT License

Copyright (c) 2026 gpTARS contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
R4 offline JavaScript port of the gpTARS R3 fixed-sole solver. All quantities SI
unless specified by a column name. No rendering, file access or device interface.
*/
const Physics = (() => {
  "use strict";
  const {sin,cos,asin,acos,atan2,hypot,abs,min,max,sqrt,floor}=Math;
  const D=Math.PI/180, L=.21297,H=.25357,B=.0325;
  const profiles={old:[3.5,3,2,3],steady:[3.25,2.75,2,3],soft5:[2.55,2,1.55,3],
    soft7:[2.5,2,1.75,3],soft8:[2.3,1.85,1.6,3],tap3:[1.75,1.8,1.8,1],
    pivot1:[1.15,1.9,1.8,1],pivot4:[.85,1.7,1.7,1]};
  const columns=Object.freeze("t x y z xx xy xz yx yy yz zx zy zz liftL swingL liftR swingR refL refSwingL refR refSwingR forceL forceC forceR TL SL TR SR tilt slip work".split(" "));
  const defaults={profile:'soft5',direction:'walk',mass:1.60646,mu:.65,slope:0,offset:0,h0:.105,
    skew:0,derate:.70,kground:45000,delay:.015,lash:.125,err:0,kservo:1,tilt:0,
    cut:-1,iterations:14,pattern:'zmmmm'};
  const clamp=(x,a,b)=>min(b,max(a,x));
  const ease=x=>{x=clamp(x,0,1);return x*x*x*(10+x*(-15+6*x));};
  const rod=hypot(.0572,.01755-.023);
  function crank(q){
    const r=.0572+q,d=.01755,c=.023,l=hypot(r,d);
    return atan2(r,d)-acos(clamp((l*l+c*c-rod*rod)/(2*l*c),-1,1));
  }
  function desired(u,x,n,ang,h,classic,pivot){
    const p=x>=n?1:max(0,x-floor(max(x,0)));
    let a,l,cy;
    if(classic){
      a=ang*(ease((p-.15)/.2)-ease((p-.56)/.27));
      l=h*(ease(p/.15)-ease((p-.35)/.11));
      cy=h*(ease((p-.46)/.10)-ease((p-.83)/.12));
    }else{
      a=ang*(ease((p-.14)/.2)-ease((p-.60)/.23));
      l=h*(ease(p/.14)-ease((p-.34)/.13));
      cy=h*(ease((p-.47)/.13)-ease((p-.83)/.14));
    }
    u[6]=u[8]=L*(cos(a)-1)+B*abs(sin(a))+l-cy;
    u[7]=pivot?-a:a;u[9]=a;
  }
  // Persistent workspace per simulation. Rotation matrices are stored by columns.
  const vec=()=>[0.,0.,0.], rows=(n,make)=>Array.from({length:n},make);
  const tri=()=>rows(3,vec),ten=()=>new Float64Array(10);
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  function set(v,x,y,z){v[0]=x;v[1]=y;v[2]=z;return v;}
  function cross(o,a,b){
    return set(o,a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]);
  }
  function transform(o,R,x,y,z){
    for(let i=0;i<3;i++)o[i]=R[0][i]*x+R[1][i]*y+R[2][i]*z;
  }
  function rotY(o,R,a){
    const c=cos(a),s=sin(a);
    for(let i=0;i<3;i++){
      o[0][i]=R[0][i]*c+R[2][i]*s;
      o[1][i]=R[1][i];
      o[2][i]=R[2][i]*c-R[0][i]*s;
    }
  }
  function advance(R,v,dt,n,t){
    set(n,v[3]*dt,v[4]*dt,v[5]*dt);
    const a=sqrt(dot(n,n));if(a<1e-15)return;
    const c=cos(a),s=sin(a);
    for(let k=0;k<3;k++)n[k]*=1/a;
    for(let k=0;k<3;k++){
      const b=R[k],d=(1-c)*dot(n,b);
      cross(t,n,b);
      for(let i=0;i<3;i++)b[i]=b[i]*c+t[i]*s+n[i]*d;
    }
  }
  function inertia(out,rot,d,v){
    transform(out,rot,d[0]*dot(v,rot[0]),d[1]*dot(v,rot[1]),d[2]*dot(v,rot[2]));
  }
  function dot10(a,b){
    let s=0;for(let i=0;i<10;i++)s+=a[i]*b[i];return s;
  }
  function add(a,b,k){for(let i=0;i<10;i++)a[i]+=b[i]*k;}
  function invert(M,I){
    for(let i=0;i<10;i++){I[i].fill(0);I[i][i]=1;}
    for(let i=0;i<10;i++){
      const k=M[i][i];if(!(k>0))throw Error("Singular mass matrix");
      for(let j=0;j<10;j++){M[i][j]/=k;I[i][j]/=k;}
      for(let j=0;j<10;j++)if(i!==j){
        const v=-M[j][i];add(M[j],M[i],v);add(I[j],I[i],v);
      }
    }
  }
  // Translation and rotation Jacobians for a rigid point on the free base or one pod.
  function point(){return {lin:rows(10,vec),ang:rows(10,vec),arm:vec(),r:vec(),j:-1};}
  function init(p,R,j,pivot,arm){
    const lin=p.lin,ang=p.ang,r=p.r;p.j=j;
    for(let i=0;i<3;i++){
      r[i]=pivot[i]+arm[i];p.arm[i]=arm[i];
      lin[i][i]=ang[i+3][i]=1;
    }
    set(lin[3],0,-r[2],r[1]);set(lin[4],r[2],0,-r[0]);set(lin[5],-r[1],r[0],0);
    if(j>=0){
      for(let i=0;i<3;i++){lin[j][i]=R[2][i];ang[j+1][i]=-R[1][i];}
      cross(lin[j+1],arm,R[1]);
    }
  }
  function body(p,R,rot,m,wid,depth,M,F,v,w,gravity,tmp){
    const [d,u,vel,da,force,gyro,c0,c1,c2,c3]=tmp, j=p.j;
    set(d,m*(depth*depth+H*H)/12,m*(wid*wid+H*H)/12,m*(wid*wid+depth*depth)/12);
    if(j>=0){
      for(let k=0;k<3;k++)u[k]=-v[j+1]*R[1][k];
      cross(c0,u,p.arm);cross(da,u,c0);
      for(let k=0;k<3;k++)vel[k]=R[2][k]*v[j]+c0[k];
    }else{u.fill(0);vel.fill(0);da.fill(0);}
    cross(c0,w,p.r);cross(c1,w,c0);cross(c2,w,vel);
    for(let k=0;k<3;k++)force[k]=(gravity[k]-c1[k]-c2[k]*2-da[k])*m;
    cross(c0,w,u);inertia(c1,rot,d,c0);
    for(let k=0;k<3;k++)c0[k]=w[k]+u[k];
    inertia(c2,rot,d,c0);cross(c3,c0,c2);
    for(let k=0;k<3;k++)gyro[k]=c1[k]+c3[k];
    for(let i=0;i<10;i++){
      F[i]+=dot(p.lin[i],force)-dot(p.ang[i],gyro);
      inertia(c0,rot,d,p.ang[i]);
      for(let k=0;k<10;k++)M[i][k]+=m*dot(p.lin[i],p.lin[k])+dot(c0,p.ang[k]);
    }
  }
  function contact(){return {J:rows(3,ten),P:rows(3,ten),diag:vec(),l:vec(),side:0,bias:0};}
  function prepare(c,foot,inv,side,bias){
    c.side=side;c.l.fill(0);c.bias=bias;
    for(let j=0;j<3;j++){
      const J=c.J[j],P=c.P[j],axis=(j+2)%3;
      for(let i=0;i<10;i++)J[i]=foot.lin[i][axis];
      for(let i=0;i<10;i++)P[i]=dot10(inv[i],J);
      c.diag[j]=dot10(J,P);
    }
  }
  function project(c,v,compliance,mu){
    const J=c.J,P=c.P,l=c.l,d=c.diag;
    const n=max(0,l[0]-(dot10(J[0],v)+c.bias+compliance*l[0])/(d[0]+compliance));
    add(v,P[0],n-l[0]);l[0]=n;
    const div=d[1]+d[2];
    let x=l[1]-dot10(J[1],v)/div,y=l[2]-dot10(J[2],v)/div;
    const length=hypot(x,y);
    if(length>mu*n){const scale=mu*n/length;x*=scale;y*=scale;}
    add(v,P[1],x-l[1]);add(v,P[2],y-l[2]);l[1]=x;l[2]=y;
  }
  // The R3 ARM build contracts cycles * T + .4. Recover its single rounding
  // using a split product (cycles is a small integer) and compensated sum.
  function settledDuration(cycles,T){
    const split=134217729*T,hi=split-(split-T),lo=T-hi;
    const prod=cycles*T,err=(cycles*hi-prod)+cycles*lo;
    const sum=prod+.4,residual=.4-(sum-prod);
    return (sum+(err+residual))+.55;
  }
  function simulate(options={}){
    const s={...defaults,...options};
    if(!Object.prototype.hasOwnProperty.call(profiles,s.profile)||!['walk','reverse'].includes(s.direction))
      throw Error('Unknown movement profile or direction');
    const [angle,lift,T,cycles0]=profiles[s.profile];
    const cycles=s.cycles===undefined?cycles0:s.cycles;
    if(!Number.isInteger(cycles)||cycles<1||cycles>20||!Number.isInteger(s.iterations)||s.iterations<1||s.iterations>80)
      throw RangeError('Invalid cycle or iteration count');
    for(const key of Object.keys(defaults))if(typeof defaults[key]==='number'&&!Number.isFinite(s[key]))throw RangeError('Nonfinite '+key);
    if(!(s.mass>0&&s.mu>=0&&s.kground>0&&s.kservo>=0&&s.lash>=0&&s.delay>=0&&s.derate>=0&&
        s.h0>0&&abs(s.skew)<.23&&(s.cut===-1||s.cut>=0)&&/^[zab][mp]{4}$/.test(s.pattern)))throw RangeError('Invalid dynamics options');
    const dir=s.direction==='reverse'?-1:1,classic=s.profile==='old'||s.profile==='steady';
    const pivoting=s.profile.startsWith('pivot'),dt=.001,runTime=settledDuration(cycles,T);
    const frames=[],q=ten(),v=ten(),target=ten(),F=ten(),M=rows(10,ten),I=rows(10,ten);
    const R=tri(),rot=tri(),identity=tri();
    for(let i=0;i<3;i++)identity[i][i]=1;
    rotY(R,identity,s.tilt*D);
    const p=[0,0,s.h0+B*abs(sin(s.tilt*D))],w=vec(),zero=vec(),pivot=vec(),arm=vec();
    const gravity=[-9.80665*sin(s.slope*D),0,-9.80665*cos(s.slope*D)];
    const torso=point(),pods=rows(2,point),feet=rows(12,point),contacts=rows(12,contact);
    init(torso,R,-1,zero,zero);
    const tmp=rows(10,vec),fz=vec(),tor=ten(),rms=ten(),pkT=vec(),pkV=vec();
    const den=75*sqrt(s.kground/45000)+dt*s.kground,compliance=1/(dt*den);
    const kp=s.kservo*30,kd=s.kservo*.19,tick=360*D/4096,freeSpeed=77*D*6;
    const phase=ten(),factor=ten(),perturbed=s.pattern[0]==='b';
    for(let j=6;j<10;j++){
      phase[j]=s.pattern[0]==='z'?0:(s.pattern[j-5]==='m'?-1:1)*(perturbed?.49:.25);
      factor[j]=perturbed?((s.pattern[1]==='m')===(j<8)?1.25:.75):1;
    }
    let x0=0,y0=0,t=0,nt=0,abort=false,maxTilt=0,maxRoll=0,peakForce=0,depth=0,slip=0,
        sat=0,work=0,flight=0,tracking=0,low=0,high=0,absSwing=0;
    for(let k=0;k*dt<runTime;k++){
      t=k*dt;
      if(k===400){x0=p[0];y0=p[1];}
      const ctl=floor((t-s.delay-.4+1e-9)/.01)*.01/T;
      desired(target,ctl,cycles,dir*angle*D,lift/1000,classic,pivoting);
      set(w,v[3],v[4],v[5]);F.fill(0);
      for(let i=0;i<10;i++)M[i].fill(0);
      body(torso,R,R,s.mass*.54,.065,.110,M,F,v,w,gravity,tmp);
      let nf=0;
      for(let f=-1;f<=1;f+=2)for(let h=-1;h<=1;h+=2){
        transform(arm,R,B*f-s.offset,h*.053,-s.h0);
        init(feet[nf++],R,-1,zero,arm);
      }
      for(let side=0;side<2;side++){
        const j=6+2*side,m=s.mass*(.23+(side?-s.skew:s.skew));
        rotY(rot,R,q[j+1]);transform(pivot,R,-s.offset,side?-.0889:.0889,L-s.h0+q[j]);
        transform(arm,rot,0,0,H/2-L);
        init(pods[side],R,j,pivot,arm);
        body(pods[side],R,rot,m,.065,.065,M,F,v,w,gravity,tmp);
        const err=perturbed?s.err*D*(side?-1:1):0;
        for(let f=-1;f<=1;f+=2)for(let h=-1;h<=1;h+=2){
          transform(arm,rot,cos(err)*B*f,.031*h,-L+sin(err)*B*f);
          init(feet[nf++],R,j,pivot,arm);
        }
      }
      // Current configuration maps joint speed to motor speed. Quantize goals
      // after nonlinear crank conversion. Half-count ties round away from zero.
      for(let j=6;j<10;j++){
        const a=j%2,lifting=a===0,x=q[j],ratio=lifting?(crank(x+1e-6)-crank(x-1e-6))/2e-6:1;
        const goal=lifting?crank(target[j]):target[j],rate=ratio*v[j];
        const z=goal/tick+phase[j],count=(z<0?-1:1)*floor(abs(z)+.5);
        const e=(count-phase[j])*tick-(lifting?crank(x):x);
        const error=(e<0?-1:1)*max(0,abs(e)-s.lash*factor[j]*D);
        const request=kp*error-kd*rate,cap=3*s.derate*(factor[j]>1?.9:1);
        const torque=s.cut>=0&&t>=.4+s.cut?0:clamp(request,-cap*clamp(1+rate/freeSpeed,0,1),cap*clamp(1-rate/freeSpeed,0,1));
        F[j]+=(lifting?.72:.90)*torque*ratio-(lifting?5:.009)*v[j];
        M[j][j]+=lifting?.19:.00013;
        tor[j-6]=torque;
        if(t>=.4){
          if(lifting){tracking=max(tracking,abs(target[j]-x));low=min(x,low);high=max(x,high);}
          else absSwing=max(absSwing,abs(x)/D);
          pkT[a]=max(pkT[a],abs(torque));pkV[a]=max(pkV[a],abs(rate));
          work+=max(0,torque*rate)*dt;
          if(abs(request-torque)>1e-6)sat+=dt/4;
          rms[j-6]+=dt*torque*torque;
        }
      }
      invert(M,I);
      for(let i=0;i<10;i++)v[i]+=dt*dot10(I[i],F);
      let nc=0;
      fz.fill(0);
      for(let i=0;i<12;i++){
        const gap=p[2]+feet[i].r[2];
        depth=max(depth,-gap);
        if(gap<=.0025)prepare(contacts[nc++],feet[i],I,i>>2,gap>0?gap/dt:gap*s.kground/den);
      }
      for(let it=0;it<s.iterations;it++)for(let ic=0;ic<nc;ic++)
        project(contacts[it%2?nc-ic-1:ic],v,compliance,s.mu);
      let fn=0,sliding=0;
      for(let i=0;i<nc;i++){
        const c=contacts[i],force=c.l[0]/dt;
        fz[c.side]+=force;fn+=force;
        sliding+=force*hypot(dot10(c.J[1],v),dot10(c.J[2],v));
      }
      if(fn>1&&t>=.4)slip+=sliding/fn*dt;
      else if(t>.4)flight+=dt;
      if(t>=.4)peakForce=max(fn,peakForce);
      const tilt=acos(clamp(R[2][2],-1,1))/D;
      maxTilt=max(maxTilt,tilt);maxRoll=max(maxRoll,abs(asin(clamp(R[1][2],-1,1))/D));
      if(!Number.isFinite(tilt+p[2]+fn+work))throw Error("Numerical failure");
      abort=tilt>=25||abs(q[6])>.020||abs(q[8])>.020||p[2]<.05;
      if(k>=400&&(k%10===0||abort)){
        frames.push([(k-400)/1000,...p,...R[0],...R[1],...R[2],q[6],q[7],q[8],q[9],
          target[6],target[7],target[8],target[9],fz[1],fz[0],fz[2],tor[0],tor[1],tor[2],tor[3],tilt,slip,work]);
      }
      nt=k+1;
      if(abort)break;
      for(let i=0;i<3;i++)p[i]+=v[i]*dt;
      advance(R,v,dt,arm,pivot);
      for(let j=6;j<10;j++)q[j]+=dt*v[j];
    }
    const duration=max(dt,nt*dt-.4);
    const stats={abort:Number(abort),t_end:t-.4,goal_mm:pivoting?0:dir*(L*sin(angle*D)+B*(1-cos(angle*D)))*cycles*1000,
      x_mm:(p[0]-x0)*1000,y_mm:(p[1]-y0)*1000,tilt_deg:maxTilt,roll_deg:maxRoll,yaw_deg:atan2(R[0][1],R[0][0])/D,
      lift_Nm:pkT[0],swing_Nm:pkT[1],rms_Nm:sqrt(max(rms[0],rms[1],rms[2],rms[3])/duration),
      lift_rads:pkV[0],swing_rads:pkV[1],ground_N:peakForce,slip_mm:slip*1000,penetration_mm:depth*1000,
      saturated:sat/duration,work_J:work,tracking_mm:tracking*1000,min_slide_mm:low*1000,max_slide_mm:high*1000,
      flight_s:flight,abs_swing_deg:absSwing};
    return {frames,stats};
  }
  return Object.freeze({simulate,columns,defaults:Object.freeze(defaults)});
})();
