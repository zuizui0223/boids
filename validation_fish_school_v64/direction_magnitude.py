"""v64 same-state direction/magnitude hybrids of two fixed fitted velocity proposals."""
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
from validation_fish_school_v32.moment_loo import file_moment

PINS={'Bright':('b690c8cf92c7d22b702ea1ab4388abed7a38e96053a6c25f2306e0bbb6a22352','48b4067e35f61ac2b76b0962b50999cf4f99bd010e50f027dce689bcfadd32d5'),
'Dark':('98a77d4ce630b03600431a00e3f95a5fc9923763ce5b664c354775175da24d9e','502f78ca5bf08825194674b728f178cdf15c5f42300743d027224aae644ef177')}
LIGHTS=v63.LIGHTS;MASKS=v63.MASKS;REGS=v63.REGS;H=v63.H
MODES=('original_free','shared_E_free','turn_only_free','speed_only_free')
RTOL=1e-7;ATOL=1e-10
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(path,light):
    z,j=PINS[light];assert sha(path.read_bytes())==z
    with zipfile.ZipFile(path) as f:
        assert f.namelist()==[light+'.json'];raw=f.read(light+'.json')
    assert sha(raw)==j
    x=json.loads(raw);assert x['status']=='V63_ORIGINAL_BOUNDARY_RESPONSE_SCORED' and x['light']==light and x['safety_stops']==0
    return x
def combine(u,w,mode):
    if mode=='original_free':return u,0
    if mode=='shared_E_free':return w,0
    if mode=='turn_only_free':mag,vec=u,w
    elif mode=='speed_only_free':mag,vec=w,u
    else:raise ValueError(mode)
    a=np.linalg.norm(mag,axis=-1,keepdims=True);b=np.linalg.norm(vec,axis=-1,keepdims=True)
    fallback=(a>0)&(b==0)
    v=np.divide(vec,b,out=np.zeros_like(vec),where=b>0)*a
    return np.where(fallback,mag,v),int(fallback.sum())
def fixtures():
    v63.fixtures()
    u=np.array([[3.,4.],[0.,0.],[2.,0.],[0.,0.]])
    w=np.array([[0.,2.],[1.,0.],[0.,0.],[0.,0.]])
    t,n=combine(u,w,'turn_only_free');s,m=combine(u,w,'speed_only_free')
    np.testing.assert_allclose(t,[[0,5],[0,0],[2,0],[0,0]])
    np.testing.assert_allclose(s,[[1.2,1.6],[1,0],[0,0],[0,0]])
    assert n==m==1
    rng=np.random.default_rng(64);u=rng.normal(size=(500,2));w=rng.normal(size=(500,2))
    for mode,a,b in [('turn_only_free',u,w),('speed_only_free',w,u)]:
        z,k=combine(u,w,mode);assert k==0
        np.testing.assert_allclose(np.linalg.norm(z,axis=-1),np.linalg.norm(a,axis=-1),rtol=1e-12)
        np.testing.assert_allclose(z/np.linalg.norm(z,axis=-1,keepdims=True),b/np.linalg.norm(b,axis=-1,keepdims=True),atol=1e-12)
    print('v64 direction/magnitude and exact-zero fallback fixtures PASS',flush=True)

def evaluate(p,starts,c0,c1,scale,env,noise,mode):
    n=len(starts);reps=8
    older=np.repeat(p[starts-12],reps,axis=0);prev=np.repeat(p[starts-6],reps,axis=0);now=np.repeat(p[starts],reps,axis=0)
    init=v62.occupancy(np.stack((older,prev,now)),env)
    total=np.zeros((reps,3));obs=np.zeros(3);poserr=np.zeros(reps);outside=np.zeros(reps);obsout=0.
    pred_rows=[];obs_rows=[];cent=[];ocent=[];result={}
    occ=np.zeros(4);oocc=np.zeros(4);corr_speed=0.
    mag_change=0.;angle=0.;angle_n=0;fallbacks=0;nsamples=0
    lo,hi,_,_=env
    for k in range(1,151):
        x=v59.features(now,prev,older);z=v63.augmented(x,env)
        e=noise[k-1].reshape(n*reps,3,2)
        u=x@c0[:-1]+c0[-1]+e;w=z@c1[:-1]+c1[-1]+e
        if not np.isfinite(u).all() or not np.isfinite(w).all() or max(np.abs(u).max(),np.abs(w).max())>1e9:
            return {'status':'DIVERGED_SAFETY_STOP','failed_step':k,'horizons':result}
        v,fb=combine(u,w,mode);fallbacks+=fb
        a=np.linalg.norm(u,axis=-1);b=np.linalg.norm(w,axis=-1);mag_change+=float((b-a).sum());nsamples+=a.size
        ok=(a>0)&(b>0)
        if ok.any():
            cos=np.sum(u[ok]*w[ok],axis=-1)/(a[ok]*b[ok]);angle+=float(np.arccos(np.clip(cos,-1,1)).sum());angle_n+=int(ok.sum())
        new=now+.2*v
        if not np.isfinite(new).all() or not np.isfinite(v).all() or max(np.abs(new).max(),np.abs(v).max())>1e9:
            return {'status':'DIVERGED_SAFETY_STOP','failed_step':k,'horizons':result}
        real=p[starts+6*k];realv=(real-p[starts+6*(k-1)])/.2
        d=v59.descriptors(new,v).reshape(n,reps,3);o=v59.descriptors(real,realv)
        total+=d.mean(0);obs+=o.mean(0);pred_rows.append(d);obs_rows.append(o)
        cent.append(new.reshape(n,reps,3,2).mean(2));ocent.append(real.mean(1))
        poserr+=np.linalg.norm(new.reshape(n,reps,3,2)-real[:,None,:,:],axis=-1).mean((0,2))
        outside+=(((new<lo)|(new>hi)).any(-1)).reshape(n,reps,3).mean((0,2))
        obsout+=float(((real<lo)|(real>hi)).any(-1).mean())
        occ+=v62.occupancy(new,env);oocc+=v62.occupancy(real,env)
        corr_speed+=float(np.mean(np.linalg.norm(v,axis=-1)-np.linalg.norm((new-now)/.2,axis=-1)))
        older,prev,now=prev,now,new
        if k in H:
            mean=total.mean(0)/k;ob=obs/k;err=(mean-ob)/scale
            qp=np.quantile(np.concatenate([r.reshape(-1,3) for r in pred_rows]),v60.QUANTILES,axis=0)
            qo=np.quantile(np.concatenate(obs_rows),v60.QUANTILES,axis=0);qe=(qp-qo)/scale
            result[str(k)]={'simulated_mean':mean.tolist(),'observed_mean':ob.tolist(),'standardized_signed_error':err.tolist(),
              'loss':float(np.mean(err**2)),'replicate_descriptor_means':(total/k).tolist(),'mean_position_error_native':float(poserr.mean()/k),
              'outside_training_rectangle_fraction':float(outside.mean()/k),'observed_outside_training_rectangle_fraction':obsout/k,
              'simulated_quantiles':qp.tolist(),'observed_quantiles':qo.tolist(),'standardized_quantile_errors':qe.tolist(),'quantile_loss':float(np.mean(qe**2)),
              **v61.dynamic(np.array(pred_rows),np.array(obs_rows),np.array(cent),np.array(ocent),scale),
              'simulated_occupancy_diagnostics':(occ/k).tolist(),'observed_occupancy_diagnostics':(oocc/k).tolist(),
              'corrected_proposal_fraction':0.,'correction_rms_native':0.,
              'mean_realized_minus_proposed_speed_native':corr_speed/k,'initial_history_occupancy_diagnostics':init.tolist(),
              'same_state_proposal_diagnostics':{'E_minus_original_mean_speed':mag_change/nsamples,'mean_angle_radians':angle/max(1,angle_n),'angle_defined_samples':angle_n,'n_velocity_samples':nsamples,'zero_direction_fallbacks':fallbacks}}
    return {'status':'COMPLETE','horizons':result}

def direct_scores(x,y,z,c0,c1,mode):
    u=x@c0[:-1]+c0[-1];w=z@c1[:-1]+c1[-1];out={}
    for h,ix in [('short',slice(0,2)),('delayed',slice(2,4))]:
        v,fb=combine(u[:,ix],w[:,ix],mode)
        out[h]=float(np.mean((v-y[:,ix])**2));out[h+'_fallbacks']=fb
    return out

def summarize(rows,ids):
    old=v63.MODES;v63.MODES=MODES
    try:s=v63.summary(rows,ids)
    finally:v63.MODES=old
    for h in map(str,H):
        for reg in REGS:
            g=s[h][reg]
            for mode in MODES:
                for m in map(str,MASKS):
                    z=g[mode][m]
                    if z['status']!='ADMITTED':continue
                    rr=[[r['rollout'][m][reg][mode]['horizons'][h]['same_state_proposal_diagnostics'] for r in rows[i]] for i in ids]
                    z['same_state_proposal_diagnostics']={}
                    for k in rr[0][0]:
                        a=np.array([np.mean([q[k] for q in r]) for r in rr])
                        z['same_state_proposal_diagnostics'][k]={'mean':float(a.mean()),'per_trial':a.tolist()}
                    if g['shared_E_free'][m]['status']=='ADMITTED':
                        for k in ('quantile_loss','temporal_loss','circle_excursion'):
                            z[k+'_improvement_vs_shared_E']=v63.stat(np.array(g['shared_E_free'][m][k]['per_trial'])-z[k]['per_trial'],len(ids))
    return s

def run(a,out):
    fixtures();old=ref(a.v63,a.light);j55=v56.ref(a.v55);prior=v60.ref(a.v59);qc={}
    data=v55.admit(a.source,v55.reference(a.diagnostic),qc);assert qc==j55['source_QC']
    ids={l:sorted(data['Triads-'+l]) for l in LIGHTS};assert ids==prior['trial_order'] and ids[a.light]==old['trial_order']
    allids=ids['Bright']+ids['Dark'];lights={i:l for l in LIGHTS for i in ids[l]}
    rec={};orig={};times={}
    for i in allids:
        f,p=data['Triads-'+lights[i]][i];X,Y,t=v56.native_panels(f,p,i);x=X['base']['NEAR']
        assert len(t)==j55['windows']['full_archive']['window_group_times'][i]
        np.testing.assert_array_equal(v59.features(p[t],p[t-6],p[t-12]).reshape(-1,18),x)
        s=v61.long_starts(p,t)
        if i in ids[a.light]:assert len(s)==old['long_starts'][i] and len(s)>=15
        rec[i]={'p':p,'x':x,'y':Y,'z':v59.descriptors(p[t],(p[t]-p[t-6])/.2),'starts':s}
        orig[i]=file_moment(x,Y);times[i]=t
    combos=[b+d for b in itertools.combinations(ids['Bright'],8) for d in itertools.combinations(ids['Dark'],8)]
    chosen={i:sorted([tr for tr in combos if i not in tr],key=lambda tr:sha(('v59|'+i+'|'+'|'.join(tr)).encode()))[:3] for i in allids}
    for i in allids:assert [list(tr) for tr in chosen[i]]==[r['training_ids'] for r in prior['source_safe_rollout_scores'][i]]
    rows={i:[] for i in ids[a.light]};prep=[];checks=0;maxerr=0.;stops=0
    for i in ids[a.light]:
        r=rec[i];l=lights[i]
        for j,tr in enumerate(chosen[i]):
            assert i not in tr and len(tr)==16
            before=old['source_safe_scores'][i][j];assert list(tr)==before['training_ids']
            fit={m:v63.fit_original(orig,tr,lights,m) for m in MASKS}
            res={q:(rec[q]['y'][:,:2]-(rec[q]['x']@fit[0][lights[q]][:-1,:2]+fit[0][lights[q]][-1,:2])).reshape(-1,3,2) for q in tr}
            chunks=[v60.make_noises(res,times,tr,lights,l,'v61-long|'+i+'|'+str(k),len(r['starts']))[0] for k in range(3)]
            noise={reg:np.concatenate([c[reg] for c in chunks],axis=0) for reg in REGS}
            env=v62.envelope(np.concatenate([rec[q]['x'][:,:2] for q in tr]));scale=np.concatenate([rec[q]['z'] for q in tr]).std(0)
            np.testing.assert_allclose(scale,prior['source_safe_rollout_scores'][i][j]['training_descriptor_sd'],rtol=RTOL,atol=ATOL)
            mom={q:file_moment(v63.augmented(rec[q]['x'],env),rec[q]['y']) for q in (*tr,i)}
            aug={m:v63.fit_extra(mom,tr,lights,m,False)[l] for m in MASKS}
            row={'rollout':{},'one_step':{},'training_ids':list(tr)}
            for m in MASKS:
                row['rollout'][str(m)]={};row['one_step'][str(m)]={}
                for mode,label,mm,coef in [('original_free','original',orig[i],fit[m][l]),('shared_E_free','shared_E',mom[i],aug[m])]:
                    sc=v63.score(mm,coef);n,e=v62.replay(sc,before['one_step'][str(m)][label]);checks+=n;maxerr=max(maxerr,e)
                    row['one_step'][str(m)][mode]=sc
                for reg in REGS:
                    row['rollout'][str(m)][reg]={}
                    for mode in MODES[:2]:
                        z=evaluate(r['p'],r['starts'],fit[m][l][:,:2],aug[m][:,:2],scale,env,noise[reg],mode)
                        prev=before['rollout'][str(m)][reg][mode];assert z['status']==prev['status']=='COMPLETE'
                        n,e=v62.replay(z['horizons'],prev['horizons']);checks+=n;maxerr=max(maxerr,e)
                        row['rollout'][str(m)][reg][mode]=z
            rows[i].append(row);prep.append((i,j,fit,aug,noise,env,scale))
        print('v64 original and learned full endpoint replay',a.light,i,flush=True)
    print('ALL v63 endpoint fields replayed before new hybrid scores',checks,maxerr,flush=True)
    for i,j,fit,aug,noise,env,scale in prep:
        r=rec[i];l=lights[i];row=rows[i][j];z=v63.augmented(r['x'],env)
        for m in MASKS:
            for mode in MODES:
                v=direct_scores(r['x'],r['y'],z,fit[m][l],aug[m],mode)
                if mode in MODES[:2]:
                    for h in ('short','delayed'):np.testing.assert_allclose(v[h],row['one_step'][str(m)][mode][h],rtol=RTOL,atol=ATOL)
                row['one_step'][str(m)][mode]=v
            for reg in REGS:
                for mode in MODES[2:]:
                    v=evaluate(r['p'],r['starts'],fit[m][l][:,:2],aug[m][:,:2],scale,env,noise[reg],mode)
                    stops+=v['status']!='COMPLETE';row['rollout'][str(m)][reg][mode]=v
        print('v64 direction/magnitude hybrid rollout',a.light,i,j,flush=True)
    s=summarize(rows,ids[a.light]);n=len(ids[a.light])
    one={m:{mode:{h:v63.stat(np.array([np.mean([100*(q['one_step'][m]['original_free'][h]-q['one_step'][m][mode][h])/q['one_step'][m]['original_free'][h] for q in rows[i]]) for i in ids[a.light]]),n) for h in ('short','delayed')} for mode in MODES} for m in map(str,MASKS)}
    p=s['150']['light_block_centered']['turn_only_free']['3']
    verdict='SECONDARY_BRIGHT' if a.light=='Bright' else ('PRIMARY_STOP' if p['status']!='ADMITTED' else ('TURN_ONLY_JOINT_DIRECTION_SUPPORTED_DESCRIPTIVE' if all(p[k+'_improvement_vs_original_free']['direction_gate_pass'] for k in ('quantile_loss','circle_excursion')) else 'TURN_ONLY_JOINT_DIRECTION_NOT_SUPPORTED'))
    out.update(status='V64_ORIGINAL_DIRECTION_MAGNITUDE_SCORED',scientific_status=verdict,light=a.light,prior_v63_scientific_status=old['scientific_status'],
      prior_v63_zip_sha256=PINS[a.light][0],prior_v63_json_sha256=PINS[a.light][1],source_58_reauthenticated=True,trial_order=ids[a.light],
      replay_checks=checks,max_v63_replay_abs=maxerr,safety_stops=stops,long_starts=old['long_starts'],summary=s,one_step_improvement_percent=one,source_safe_scores=rows,physical_tank_calibrated=False,raw_positions_or_coefficients_exported=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--light',choices=LIGHTS,required=True)
    for k in ('source','diagnostic','v55','v59','v63','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();o={'status':'SOURCE_OR_MODEL_STOP'}
    try:run(a,o)
    except Exception as e:o.update(status='SOURCE_OR_MODEL_STOP',error_type=type(e).__name__,reason=str(e)[:800])
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
    sm={k:v for k,v in o.items() if k not in ('summary','source_safe_scores','trial_order')}
    if 'summary' in o:
        sm['30s']={r:{mode:{m:{k:v[k]['mean'] for k in ('loss','quantile_loss','temporal_loss','circle_excursion','simulated_mean') if k in v} for m,v in g.items()} for mode,g in z.items()} for r,z in o['summary']['150'].items()}
        sm['primary']={k:v for k,v in o['summary']['150']['light_block_centered']['turn_only_free']['3'].items() if k.endswith('_improvement_vs_original_free')}
    print(json.dumps(sm,sort_keys=True),flush=True)
    if o['status']!='V64_ORIGINAL_DIRECTION_MAGNITUDE_SCORED':raise SystemExit(1)
if __name__=='__main__':main()
