"""v65 train-only bounded-speed / relative-heading generative diagnostics."""
import argparse,hashlib,itertools,json,zipfile
from pathlib import Path
import numpy as np
from validation_fish_school_v55 import native_illumination as v55
from validation_fish_school_v56 import common_state_transfer as v56
from validation_fish_school_v58 import selective_rules as v58
from validation_fish_school_v59 import closed_loop_rollout as v59
from validation_fish_school_v60 import residual_dependence as v60
from validation_fish_school_v61 import temporal_fidelity as v61
from validation_fish_school_v62 import empirical_confinement as v62
from validation_fish_school_v63 import learned_boundary_response as v63
from validation_fish_school_v64 import direction_magnitude as v64
from validation_fish_school_v32.moment_loo import file_moment,sum_moments,train_only_standardized_ridge
LIGHTS=v64.LIGHTS;MASKS=v64.MASKS;REGS=v64.REGS;H=v64.H
MODES=('polar_base','polar_turn_E','polar_both_E')
RTOL=1e-7;ATOL=1e-10
def sha(b):return hashlib.sha256(b).hexdigest()
V64_PINS={
    'Bright':('8ccf4d0804192254843b3c9ee51d0dc6d4f0c0d3510ab6b6e2547e5afa60a690','bd779ff38244041106aa0cf92218ec9d32729978c5b7196f17f2af99a28ee923'),
    'Dark':('2e64703ff86f64dc41e96a7f9b78465f0745f9af2bc2fdd3f503b69be71b8d9f','5e1523a9b5ca8e2d86678e40bd772e28a05f3633f31a8657eaef5cf2d9c56896')}
def reference_v64(path,light):
    zp,jp=V64_PINS[light]
    if sha(path.read_bytes())!=zp:raise ValueError('V64_ZIP_DIGEST_MISMATCH')
    with zipfile.ZipFile(path) as z:
        if z.namelist()!=[light+'.json']:raise ValueError('V64_MEMBER_MISMATCH')
        raw=z.read(light+'.json')
    if sha(raw)!=jp:raise ValueError('V64_JSON_DIGEST_MISMATCH')
    j=json.loads(raw)
    if j['status']!='V64_ORIGINAL_DIRECTION_MAGNITUDE_SCORED' or j['light']!=light:raise ValueError('V64_STATUS_MISMATCH')
    # Speed-only failures are part of the authenticated receipt; never require zero total stops.
    if j['safety_stops']!=(108 if light=='Bright' else 120):raise ValueError('V64_SAFETY_LEDGER_DRIFT')
    for rows in j['source_safe_scores'].values():
        for row in rows:
            for mode in ('original_free','turn_only_free'):
                if row['rollout']['3']['light_block_centered'][mode]['status']!='COMPLETE':
                    raise ValueError('V64_PRESCRIBED_BASELINE_NOT_COMPLETE')
    return j
def wrap(a):return np.arctan2(np.sin(a),np.cos(a))
def unit(v):
    r=np.linalg.norm(v,axis=-1,keepdims=True)
    return np.divide(v,r,out=np.zeros_like(v),where=r>0),r
def axes(v,h):
    return np.stack((np.sum(v*h,axis=-1),h[...,0]*v[...,1]-h[...,1]*v[...,0]),axis=-1)
def heading(x,env):
    h,s=unit(x[...,2:4]);old,t=unit(x[...,4:6]);inward,r=unit(env[2]-x[...,:2])
    fallback=np.zeros_like(h);fallback[...,0]=1.
    h=np.where(s>0,h,np.where(t>0,old,np.where(r>0,inward,fallback)))
    return h,int((s==0).sum())
def body(x,env,s0):
    h,n=heading(x,env);R=env[3]
    z=np.empty_like(x)
    z[...,:2]=axes(x[...,:2]-env[2],h)/R
    z[...,2]=np.linalg.norm(x[...,2:4],axis=-1)/s0;z[...,3]=0.
    for j in (4,6,14,16):z[...,j:j+2]=axes(x[...,j:j+2],h)/s0
    z[...,8]=x[...,8]/s0
    for j in (9,11):z[...,j:j+2]=axes(x[...,j:j+2],h)/R
    z[...,13]=x[...,13]/R
    radial,rho=unit(x[...,:2]-env[2])
    eta=np.maximum(0.,(rho/R-.7)/.3)
    w=np.maximum(0.,np.sum(x[...,2:4]*radial,axis=-1,keepdims=True)/s0)
    e=axes(-eta*radial,h);e=np.concatenate((e,w*e),axis=-1)
    return z,e,h,n
def targets(y,h,cap):
    speed=np.linalg.norm(y,axis=-1)
    a=axes(y,h);turn=np.arctan2(a[...,1],a[...,0]);turn=np.where(speed>0,turn,0.)
    p=np.clip(speed/cap,1e-6,1-1e-6)
    logit=np.log(p)-np.log1p(-p)
    return np.stack((logit,np.cos(turn),np.sin(turn),np.zeros_like(turn)),axis=-1),turn,speed
def sigmoid(a):
    e=np.exp(-np.abs(a))
    return np.where(a>=0,1/(1+e),e/(1+e))
def design(z,e,c,mask,extra):
    x=np.concatenate((z,e),axis=-1) if extra else z
    T=v63.transform(c,mask,False) if extra else v58.transform_matrix(18,c,mask)
    return x,T
def fit_polar(rec,train,lights,env,s0,cap):
    moments={False:{},True:{}};base={}
    for q in train:
        z,e,h,_=body(rec[q]['x'],env,s0);y,theta,speed=targets(rec[q]['y'][:,:2],h,cap)
        base[q]=(z,e,y,theta,speed)
        moments[False][q]=file_moment(z,y);moments[True][q]=file_moment(np.c_[z,e],y)
    fits={}
    for m in MASKS:
        fits[m]={}
        for extra in (False,True):
            Ts={l:(v63.transform(1 if l=='Bright' else -1,m,False) if extra else v58.transform_matrix(18,1 if l=='Bright' else -1,m)) for l in LIGHTS}
            beta,bias=train_only_standardized_ridge(sum_moments([v58.transform(moments[extra][q],Ts[lights[q]]) for q in train]))
            fits[m][extra]={l:(T@beta+np.vstack((np.zeros((22 if extra else 18,4)),bias[None,:])))[:,:3] for l,T in Ts.items()}
    residuals={}
    for q in train:
        z,e,y,theta,_=base[q];coef=fits[0][False][lights[q]]
        pred=z@coef[:-1]+coef[-1]
        ang=np.arctan2(pred[:,2],pred[:,1]);residuals[q]=np.column_stack((y[:,0]-pred[:,0],wrap(theta-ang))).reshape(-1,3,2)
    return fits,residuals
def proposal(x,env,s0,cap,c0,c1,mode,noise):
    z,e,h,n=body(x,env,s0)
    u=z@c0[:-1]+c0[-1];w=np.concatenate((z,e),axis=-1)@c1[:-1]+c1[-1]
    if not np.isfinite(u).all() or not np.isfinite(w).all():raise FloatingPointError('NONFINITE_LINK_PREDICTION')
    ss=w[...,0] if mode=='polar_both_E' else u[...,0]
    b=u if mode=='polar_base' else w
    theta=np.arctan2(b[...,2],b[...,1]);resultant=(b[...,1]==0)&(b[...,2]==0)
    speed=cap*sigmoid(ss+noise[...,0]);theta=wrap(theta+noise[...,1])
    perp=np.stack((-h[...,1],h[...,0]),axis=-1)
    v=speed[...,None]*(np.cos(theta)[...,None]*h+np.sin(theta)[...,None]*perp)
    return v,{'heading_fallbacks':n,'zero_resultant':int(resultant.sum()),'near_cap':int((speed>=.99*cap).sum()),'near_zero':int((speed<=1e-6*cap).sum()),'n':speed.size}
def fixtures():
    v64.fixtures()
    rng=np.random.default_rng(65);x=rng.normal(size=(2000,18));env=(np.array([-3.,-3.]),np.array([3.,3.]),np.array([.2,.3]),4.)
    z,e,h,_=body(x,env,2.)
    theta=.73;Q=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
    xr=x.copy()
    for j in (0,2,4,6,9,11,14,16):xr[:,j:j+2]=x[:,j:j+2]@Q.T
    env2=(env[0],env[1],env[2]@Q.T,env[3]);zr,er,_,_=body(xr,env2,2.)
    np.testing.assert_allclose(z,zr,atol=1e-12);np.testing.assert_allclose(e,er,atol=1e-12)
    y=rng.normal(size=(len(x),2));tar,_,_=targets(y,h,20.)
    for m in MASKS:
        for ex in (False,True):
            b,T=design(z,e,1,m,ex)
            mom=v58.transform(file_moment(b,tar),T);direct=file_moment(np.c_[b,np.ones(len(b))]@T,tar)
            for k in mom:np.testing.assert_allclose(mom[k],direct[k],rtol=1e-10,atol=1e-8)
    c0=rng.normal(size=(19,3));c1=rng.normal(size=(23,3));noise=np.zeros((len(x),2))
    for mode in MODES:
        a,_=proposal(x,env,2.,20.,c0,c1,mode,noise);b,_=proposal(xr,env2,2.,20.,c0,c1,mode,noise)
        assert np.linalg.norm(a,axis=-1).max()<=20.+1e-10
        np.testing.assert_allclose(a@Q.T,b,atol=1e-10)
    np.testing.assert_allclose(sigmoid(np.array([-1000.,0.,1000.])),[0,.5,1])
    print('v65 rotation, bounded speed, circular link, moment parity fixtures PASS',flush=True)
def evaluate(p,starts,c0,c1,scale,env,s0,cap,noise,mode):
    n=len(starts);reps=8
    older=np.repeat(p[starts-12],reps,axis=0);prev=np.repeat(p[starts-6],reps,axis=0);now=np.repeat(p[starts],reps,axis=0)
    total=np.zeros((reps,3));obs=np.zeros(3);poserr=np.zeros(reps)
    pred_rows=[];obs_rows=[];cent=[];ocent=[];result={}
    occ=np.zeros(4);oocc=np.zeros(4);diag={k:0 for k in ('heading_fallbacks','zero_resultant','near_cap','near_zero','n')}
    init=v62.occupancy(np.stack((older,prev,now)),env)
    for k in range(1,151):
        try:v,q=proposal(v59.features(now,prev,older),env,s0,cap,c0,c1,mode,noise[k-1].reshape(n*reps,3,2))
        except FloatingPointError:return {'status':'DIVERGED_SAFETY_STOP','failed_step':k,'horizons':result}
        new=now+.2*v
        if not np.isfinite(new).all() or not np.isfinite(v).all() or max(np.abs(new).max(),np.abs(v).max())>1e9:return {'status':'DIVERGED_SAFETY_STOP','failed_step':k,'horizons':result}
        assert np.linalg.norm(v,axis=-1).max()<=cap*(1+1e-12)
        for key in diag:diag[key]+=q[key]
        real=p[starts+6*k];realv=(real-p[starts+6*(k-1)])/.2
        d=v59.descriptors(new,v).reshape(n,reps,3);o=v59.descriptors(real,realv)
        total+=d.mean(0);obs+=o.mean(0);pred_rows.append(d);obs_rows.append(o)
        cent.append(new.reshape(n,reps,3,2).mean(2));ocent.append(real.mean(1))
        poserr+=np.linalg.norm(new.reshape(n,reps,3,2)-real[:,None,:,:],axis=-1).mean((0,2))
        occ+=v62.occupancy(new,env);oocc+=v62.occupancy(real,env)
        older,prev,now=prev,now,new
        if k in H:
            mean=total.mean(0)/k;ob=obs/k;err=(mean-ob)/scale
            qp=np.quantile(np.concatenate([r.reshape(-1,3) for r in pred_rows]),v60.QUANTILES,axis=0)
            qo=np.quantile(np.concatenate(obs_rows),v60.QUANTILES,axis=0);qe=(qp-qo)/scale
            result[str(k)]={'simulated_mean':mean.tolist(),'observed_mean':ob.tolist(),'standardized_signed_error':err.tolist(),
            'loss':float(np.mean(err**2)),'replicate_descriptor_means':(total/k).tolist(),'mean_position_error_native':float(poserr.mean()/k),
            'outside_training_rectangle_fraction':float(occ[0]/k),'observed_outside_training_rectangle_fraction':float(oocc[0]/k),
            'simulated_quantiles':qp.tolist(),'observed_quantiles':qo.tolist(),'standardized_quantile_errors':qe.tolist(),'quantile_loss':float(np.mean(qe**2)),
            **v61.dynamic(np.array(pred_rows),np.array(obs_rows),np.array(cent),np.array(ocent),scale),
            'simulated_occupancy_diagnostics':(occ/k).tolist(),'observed_occupancy_diagnostics':(oocc/k).tolist(),
            'initial_history_occupancy_diagnostics':init.tolist(),'link_diagnostics':diag.copy()}
    return {'status':'COMPLETE','horizons':result}
def direct(x,y,env,s0,cap,c0,c1,mode):
    v,d=proposal(x,env,s0,cap,c0,c1,mode,np.zeros((len(x),2)))
    a=np.linalg.norm(v,axis=-1);b=np.linalg.norm(y,axis=-1);ok=(a>0)&(b>0)
    ang=np.arctan2(v[ok,0]*y[ok,1]-v[ok,1]*y[ok,0],np.sum(v[ok]*y[ok],axis=-1))
    return {'vector_MSE':float(np.mean((v-y)**2)),'speed_MSE':float(np.mean((a-b)**2)),'angle_MSE_rad2':float(np.mean(ang**2)) if ok.any() else None,'angle_defined_n':int(ok.sum()),'target_zero_count':int((b==0).sum()),'target_over_cap_count':int((b>cap).sum()),'diagnostics':d}
def summarize(rows,ids):
    fields=('loss','quantile_loss','temporal_loss','mean_position_error_native','simulated_mean','observed_mean','simulated_quantiles','observed_quantiles','simulated_lag_rms','observed_lag_rms','simulated_occupancy_diagnostics','observed_occupancy_diagnostics')
    out={}
    n=len(ids)
    for h in map(str,H):
        out[h]={}
        for reg in REGS:
            g={}
            for mode in ('original_free','turn_only_free')+MODES:
                g[mode]={}
                for m in map(str,MASKS):
                    if mode in ('original_free','turn_only_free') and (m!='3' or reg!='light_block_centered'):continue
                    rr=[[q['rollout'][m][reg][mode] for q in rows[i]] for i in ids]
                    bad=[i for i,q in zip(ids,rr) if any(x['status']!='COMPLETE' for x in q)]
                    if bad:g[mode][m]={'status':'STOP','failed_trials':bad};continue
                    vals=[[x['horizons'][h] for x in r] for r in rr];z={'status':'ADMITTED'}
                    for k in fields:
                        a=np.array([np.mean([x[k] for x in r],axis=0) for r in vals]);z[k]={'mean':a.mean(0).tolist(),'per_trial':a.tolist()}
                    a=np.array(z['simulated_occupancy_diagnostics']['per_trial'])[:,1]
                    z['circle_excursion']={'mean':float(a.mean()),'per_trial':a.tolist()}
                    if mode in MODES:
                        for k in ('heading_fallbacks','zero_resultant','near_cap','near_zero'):
                            a=np.array([np.mean([q['link_diagnostics'][k]/q['link_diagnostics']['n'] for q in r]) for r in vals]);z[k+'_fraction']={'mean':float(a.mean()),'per_trial':a.tolist()}
                    g[mode][m]=z
            for mode in MODES:
                for m in map(str,MASKS):
                    z=g[mode][m]
                    for label in ('polar_base','original_free','turn_only_free'):
                        b=g[label].get(m,{})
                        if z['status']==b.get('status')=='ADMITTED':
                            for k in ('loss','quantile_loss','temporal_loss','circle_excursion','mean_position_error_native'):
                                z[k+'_improvement_vs_'+label]=v63.stat(np.array(b[k]['per_trial'])-z[k]['per_trial'],n)
                if g[mode]['0']['status']==g[mode]['3']['status']=='ADMITTED':
                    for k in ('loss','quantile_loss','temporal_loss','circle_excursion'):
                        g[mode]['3'][k+'_improvement_vs_M0']=v63.stat(np.array(g[mode]['0'][k]['per_trial'])-g[mode]['3'][k]['per_trial'],n)
            out[h][reg]=g
    return out
def run(a,out):
    fixtures();old=reference_v64(a.v64,a.light);j55=v56.ref(a.v55);prior=v60.ref(a.v59);qc={}
    data=v55.admit(a.source,v55.reference(a.diagnostic),qc);assert qc==j55['source_QC']
    ids={l:sorted(data['Triads-'+l]) for l in LIGHTS};assert ids==prior['trial_order'] and ids[a.light]==old['trial_order']
    allids=ids['Bright']+ids['Dark'];lights={i:l for l in LIGHTS for i in ids[l]};rec={};orig={};times={}
    for i in allids:
        f,p=data['Triads-'+lights[i]][i];X,Y,t=v56.native_panels(f,p,i);x=X['base']['NEAR']
        assert len(t)==j55['windows']['full_archive']['window_group_times'][i]
        np.testing.assert_array_equal(v59.features(p[t],p[t-6],p[t-12]).reshape(-1,18),x)
        s=v61.long_starts(p,t)
        if i in ids[a.light]:assert len(s)==old['long_starts'][i] and len(s)>=15
        rec[i]={'p':p,'x':x,'y':Y,'z':v59.descriptors(p[t],(p[t]-p[t-6])/.2),'starts':s};orig[i]=file_moment(x,Y);times[i]=t
    combos=[b+d for b in itertools.combinations(ids['Bright'],8) for d in itertools.combinations(ids['Dark'],8)]
    chosen={i:sorted([tr for tr in combos if i not in tr],key=lambda tr:sha(('v59|'+i+'|'+'|'.join(tr)).encode()))[:3] for i in allids}
    for i in allids:assert [list(tr) for tr in chosen[i]]==[r['training_ids'] for r in prior['source_safe_rollout_scores'][i]]
    rows={i:[] for i in ids[a.light]};prep=[];checks=0;maxerr=0.;stops=0
    for i in ids[a.light]:
        r=rec[i];l=lights[i]
        for j,tr in enumerate(chosen[i]):
            assert i not in tr and len(tr)==16
            before=old['source_safe_scores'][i][j];assert list(tr)==before['training_ids']
            env=v62.envelope(np.concatenate([rec[q]['x'][:,:2] for q in tr]));scale=np.concatenate([rec[q]['z'] for q in tr]).std(0)
            np.testing.assert_allclose(scale,prior['source_safe_rollout_scores'][i][j]['training_descriptor_sd'],rtol=RTOL,atol=ATOL)
            f0=v63.fit_original(orig,tr,lights,0);f3=v63.fit_original(orig,tr,lights,3)[l]
            res={q:(rec[q]['y'][:,:2]-(rec[q]['x']@f0[lights[q]][:-1,:2]+f0[lights[q]][-1,:2])).reshape(-1,3,2) for q in tr}
            chunks=[v60.make_noises(res,times,tr,lights,l,'v61-long|'+i+'|'+str(k),len(r['starts']))[0] for k in range(3)]
            noise=np.concatenate([c['light_block_centered'] for c in chunks],axis=0)
            mom={q:file_moment(v63.augmented(rec[q]['x'],env),rec[q]['y']) for q in tr};aug=v63.fit_extra(mom,tr,lights,3,False)[l]
            row={'training_ids':list(tr),'rollout':{'0':{reg:{} for reg in REGS},'3':{reg:{} for reg in REGS}},'direct':{}}
            for mode in ('original_free','turn_only_free'):
                z=v64.evaluate(r['p'],r['starts'],f3[:,:2],aug[:,:2],scale,env,noise,mode)
                prev=before['rollout']['3']['light_block_centered'][mode]
                assert z['status']==prev['status']=='COMPLETE'
                n,e=v62.replay(z['horizons'],prev['horizons']);checks+=n;maxerr=max(maxerr,e)
                row['rollout']['3']['light_block_centered'][mode]=z
            rows[i].append(row);prep.append((i,j,tr,env,scale))
        print('v65 matched Cartesian baseline replay',a.light,i,flush=True)
    print('ALL prescribed v64 baseline fields replayed',checks,maxerr,flush=True)
    for i,j,tr,env,scale in prep:
        r=rec[i];l=lights[i];row=rows[i][j]
        speeds=np.concatenate([rec[q]['x'][:,8] for q in tr]);s0=float(np.median(speeds[speeds>0]))
        target=np.concatenate([np.linalg.norm(rec[q]['y'][:,:2],axis=-1) for q in tr]);cap=1.25*float(target.max())
        assert np.isfinite([s0,cap]).all() and s0>0 and cap>0
        row['speed_link_QC']={'s0':s0,'cap':cap,'train_target_zero_count':int((target==0).sum()),'train_target_count':len(target),'train_cap_to_median_speed':cap/s0}
        fits,res=fit_polar(rec,tr,lights,env,s0,cap)
        chunks=[v60.make_noises(res,times,tr,lights,l,'v61-long|'+i+'|'+str(k),len(r['starts']))[0] for k in range(3)]
        noise={reg:np.concatenate([c[reg] for c in chunks],axis=0) for reg in REGS}
        for m in MASKS:
            c0=fits[m][False][l];c1=fits[m][True][l];row['direct'][str(m)]={}
            for mode in MODES:
                row['direct'][str(m)][mode]=direct(r['x'],r['y'][:,:2],env,s0,cap,c0,c1,mode)
                for reg in REGS:
                    z=evaluate(r['p'],r['starts'],c0,c1,scale,env,s0,cap,noise[reg],mode)
                    stops+=z['status']!='COMPLETE';row['rollout'][str(m)][reg][mode]=z
        print('v65 polar fit and paired rollout',a.light,i,j,flush=True)
    s=summarize(rows,ids[a.light])
    p=s['150']['light_block_centered']['polar_turn_E']['3'];keys=('quantile_loss','circle_excursion')
    verdict='SECONDARY_BRIGHT' if a.light=='Bright' else ('PRIMARY_STOP' if any(k+'_improvement_vs_polar_base' not in p for k in keys) else ('POLAR_TURN_JOINT_SUPPORTED_DESCRIPTIVE' if all(p[k+'_improvement_vs_polar_base']['direction_gate_pass'] for k in keys) else 'POLAR_TURN_JOINT_NOT_SUPPORTED'))
    out.update(status='V65_ORIGINAL_POLAR_DYNAMICS_SCORED',scientific_status=verdict,light=a.light,prior_v64_scientific_status=old['scientific_status'],
       prior_v64_zip_sha256=V64_PINS[a.light][0],prior_v64_json_sha256=V64_PINS[a.light][1],source_58_reauthenticated=True,trial_order=ids[a.light],
       replay_checks=checks,max_v64_replay_abs=maxerr,safety_stops=stops,long_starts=old['long_starts'],summary=s,source_safe_scores=rows,
       physical_tank_calibrated=False,raw_positions_or_coefficients_exported=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--light',choices=LIGHTS,required=True)
    for k in ('source','diagnostic','v55','v59','v64','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();o={'status':'SOURCE_OR_MODEL_STOP'}
    try:run(a,o)
    except Exception as e:o.update(status='SOURCE_OR_MODEL_STOP',error_type=type(e).__name__,reason=str(e)[:1000])
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
    sm={k:v for k,v in o.items() if k not in ('summary','source_safe_scores','trial_order')}
    if 'summary'in o:
        sm['30s']={r:{mode:{m:{k:v[k]['mean'] for k in ('loss','quantile_loss','temporal_loss','circle_excursion','simulated_mean','near_cap_fraction') if k in v} for m,v in g.items()} for mode,g in z.items()} for r,z in o['summary']['150'].items()}
        sm['primary']={k:v for k,v in o['summary']['150']['light_block_centered']['polar_turn_E']['3'].items() if k.endswith('_improvement_vs_polar_base')}
    print(json.dumps(sm,sort_keys=True),flush=True)
    if o['status']!='V65_ORIGINAL_POLAR_DYNAMICS_SCORED':raise SystemExit(1)
if __name__=='__main__':main()
