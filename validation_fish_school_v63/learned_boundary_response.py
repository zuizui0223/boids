"""v63 learned continuous occupancy response; exact v62 baseline replay first."""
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
from validation_fish_school_v32.moment_loo import file_moment,sum_moments,train_only_standardized_ridge,score_file_moment
PINS={
 'Bright':('31be0524033ba24e4130edf8f3f61550e46ff5345f79344fe4ab945a034d5c7b','8f641804436240728954895a0c97059c8bffbad4a7dc073257eb536b1cec56bb'),
 'Dark':('2d4b73a8787e94f65acd137d4023e85bd54117bac792b2b55db0f0c291121fc8','44e72aeef9a462667eaa5a8f6b611ebc85322d142c402f774798304f4b842fae')}
LIGHTS=('Bright','Dark');MASKS=(0,3);REGS=v62.REGS;H=v62.H
MODES=('original_free','original_circle','shared_E_free','light_E_free','shared_E_circle')
RTOL=1e-7;ATOL=1e-10
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(path,light):
    zp,jp=PINS[light];assert sha(path.read_bytes())==zp
    with zipfile.ZipFile(path) as z:
        assert z.namelist()==[light+'.json'];raw=z.read(light+'.json')
    assert sha(raw)==jp
    j=json.loads(raw)
    assert j['status']=='V62_ORIGINAL_CONFINEMENT_SCORED' and j['light']==light and j['safety_stops']==0
    return j
def extra(x,env):
    assert x.shape[-1]==18
    _,_,center,R=env
    p=x[...,:2]-center;v=x[...,2:4]
    rho=np.linalg.norm(p,axis=-1,keepdims=True)
    u=np.divide(p,rho,out=np.zeros_like(p),where=rho>0)
    h=np.maximum(0.,(rho/R-.7)/.3)
    w=np.maximum(0.,np.sum(v*u,axis=-1,keepdims=True))
    return np.concatenate((-h*u,-h*w*u),axis=-1)
def augmented(x,env):
    return np.concatenate((x,extra(x,env)),axis=-1)
def transform(c,mask,specific):
    base=v58.transform_matrix(18,c,mask)
    k=base.shape[1]
    T=np.zeros((23,k+4+4*int(specific)))
    T[:18,:k]=base[:18];T[22,:k]=base[18]
    T[18:22,k:k+4]=np.eye(4)
    if specific:T[18:22,k+4:]=c*np.eye(4)
    return T
def fixtures():
    v62.fixture()
    env=(np.array([-1.,-1.]),np.array([1.,1.]),np.zeros(2),1.)
    x=np.zeros((4,18));x[:,0]=[0,.5,1.,1.3];x[:,2]=[0.,2.,2.,-2.]
    np.testing.assert_allclose(extra(x,env),[[0,0,0,0],[0,0,0,0],[-1,0,-2,0],[-2,0,0,0]],atol=1e-12)
    rng=np.random.default_rng(63);X=rng.normal(size=(2000,18));Y=rng.normal(size=(2000,4));Z=augmented(X,env)
    for mask in MASKS:
        for c in (1,-1):
            for specific in (False,True):
                T=transform(c,mask,specific)
                base=np.c_[X,np.ones(len(X))]@v58.transform_matrix(18,c,mask)
                direct=np.c_[base,Z[:,18:]]
                if specific:direct=np.c_[direct,c*Z[:,18:]]
                np.testing.assert_allclose(np.c_[Z,np.ones(len(Z))]@T,direct,atol=1e-12)
                m=v58.transform(file_moment(Z,Y),T)
                n=file_moment(direct,Y)
                for k in n:np.testing.assert_allclose(m[k],n[k],rtol=1e-10,atol=1e-8)
    print('v63 fixed radial feature and design transform fixtures PASS',flush=True)
def fit_original(orig,train,lights,mask):
    T={l:v58.transform_matrix(18,1 if l=='Bright' else -1,mask) for l in LIGHTS}
    m=sum_moments([v58.transform(orig[i],T[lights[i]]) for i in train])
    beta,bias=train_only_standardized_ridge(m)
    return {l:T[l]@beta+np.vstack((np.zeros((18,4)),bias[None,:])) for l in LIGHTS}
def fit_extra(mom,train,lights,mask,specific):
    T={l:transform(1 if l=='Bright' else -1,mask,specific) for l in LIGHTS}
    beta,bias=train_only_standardized_ridge(sum_moments([v58.transform(mom[i],T[lights[i]]) for i in train]))
    return {l:T[l]@beta+np.vstack((np.zeros((22,4)),bias[None,:])) for l in LIGHTS}
def score(m,c):
    return score_file_moment(m,c[:-1],c[-1])
def eval_extra(p,starts,c,scale,env,noise,mode):
    original=v59.features
    def f(now,prev,older):return augmented(original(now,prev,older),env)
    v59.features=f
    try:return v62.evaluate(p,starts,c[:,:2],scale,env,noise,mode)
    finally:v59.features=original
def stat(a,n):
    q=v58.stat(a);q['direction_gate_pass']=v58.gate(q,n);return q
def summary(rows,ids):
    fields=('loss','quantile_loss','temporal_loss','outside_training_rectangle_fraction','observed_outside_training_rectangle_fraction',
      'simulated_occupancy_diagnostics','observed_occupancy_diagnostics','corrected_proposal_fraction','correction_rms_native',
      'mean_position_error_native','simulated_mean','observed_mean','simulated_lag_rms','observed_lag_rms','simulated_quantiles','observed_quantiles')
    out={};n=len(ids)
    for h in map(str,H):
        out[h]={}
        for reg in REGS:
            g={}
            for mode in MODES:
                g[mode]={}
                for m in map(str,MASKS):
                    rr=[[q['rollout'][m][reg][mode] for q in rows[i]] for i in ids]
                    bad=[i for i,q in zip(ids,rr) if any(x['status']!='COMPLETE' for x in q)]
                    if bad:g[mode][m]={'status':'STOP','failed_trials':bad};continue
                    vals=[[x['horizons'][h] for x in r] for r in rr]
                    z={'status':'ADMITTED'}
                    for k in fields:
                        a=np.array([np.mean([x[k] for x in r],axis=0) for r in vals]);z[k]={'mean':a.mean(0).tolist(),'per_trial':a.tolist()}
                    z['circle_excursion']={'mean':z['simulated_occupancy_diagnostics']['mean'][1],'per_trial':np.array(z['simulated_occupancy_diagnostics']['per_trial'])[:,1].tolist()}
                    g[mode][m]=z
            for mode in MODES:
                for m in map(str,MASKS):
                    z=g[mode][m];b=g['original_free'][m]
                    if z['status']==b['status']=='ADMITTED':
                        for k in ('loss','quantile_loss','temporal_loss','circle_excursion','mean_position_error_native'):
                            z[k+'_improvement_vs_original_free']=stat(np.array(b[k]['per_trial'])-z[k]['per_trial'],n)
                if g[mode]['0']['status']==g[mode]['3']['status']=='ADMITTED':
                    for k in ('loss','quantile_loss','temporal_loss','circle_excursion'):
                        g[mode]['3'][k+'_improvement_vs_M0']=stat(np.array(g[mode]['0'][k]['per_trial'])-g[mode]['3'][k]['per_trial'],n)
            out[h][reg]=g
    return out
def run(a,out):
    fixtures();old=ref(a.v62,a.light);j55=v56.ref(a.v55);prior=v60.ref(a.v59);qc={}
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
            fit={m:fit_original(orig,tr,lights,m) for m in MASKS}
            res={q:(rec[q]['y'][:,:2]-(rec[q]['x']@fit[0][lights[q]][:-1,:2]+fit[0][lights[q]][-1,:2])).reshape(-1,3,2) for q in tr}
            chunks=[v60.make_noises(res,times,tr,lights,l,'v61-long|'+i+'|'+str(k),len(r['starts']))[0] for k in range(3)]
            noise={reg:np.concatenate([c[reg] for c in chunks],axis=0) for reg in REGS}
            env=v62.envelope(np.concatenate([rec[q]['x'][:,:2] for q in tr]));scale=np.concatenate([rec[q]['z'] for q in tr]).std(0)
            np.testing.assert_allclose(scale,prior['source_safe_rollout_scores'][i][j]['training_descriptor_sd'],rtol=RTOL,atol=ATOL)
            row={'rollout':{},'one_step':{},'training_ids':list(tr)}
            for m in MASKS:
                row['rollout'][str(m)]={};row['one_step'][str(m)]={'original':score(orig[i],fit[m][l])}
                for reg in REGS:
                    z=v62.evaluate(r['p'],r['starts'],fit[m][l][:,:2],scale,env,noise[reg],'free')
                    before=old['source_safe_scores'][i][j][str(m)][reg]
                    assert z['status']==before['free']['status']=='COMPLETE'
                    n,e=v62.replay(z['horizons'],before['free']['horizons']);checks+=n;maxerr=max(maxerr,e)
                    row['rollout'][str(m)][reg]={'original_free':z,'original_circle':before['circle']}
            rows[i].append(row);prep.append((i,j,tr,noise,env,scale))
        print('v63 exact v62 free replay',a.light,i,flush=True)
    print('ALL v62 free score fields reproduced before new fits',checks,maxerr,flush=True)
    for i,j,tr,noise,env,scale in prep:
        r=rec[i];l=lights[i];row=rows[i][j]
        mom={q:file_moment(augmented(rec[q]['x'],env),rec[q]['y']) for q in (*tr,i)}
        for m in MASKS:
            for specific,label in [(False,'shared_E'),(True,'light_E')]:
                c=fit_extra(mom,tr,lights,m,specific)[l]
                row['one_step'][str(m)][label]=score(mom[i],c)
                for reg in REGS:
                    for mode in (('free','circle') if not specific else ('free',)):
                        z=eval_extra(r['p'],r['starts'],c,scale,env,noise[reg],mode)
                        stops+=z['status']!='COMPLETE'
                        row['rollout'][str(m)][reg][label+'_'+mode]=z
        print('v63 new boundary-response forecasts and rollouts',a.light,i,j,flush=True)
    s=summary(rows,ids[a.light]);n=len(ids[a.light])
    one={}
    for m in map(str,MASKS):
        one[m]={}
        for label in ('shared_E','light_E'):
            one[m][label]={h:stat(np.array([np.mean([100*(q['one_step'][m]['original'][h]-q['one_step'][m][label][h])/q['one_step'][m]['original'][h] for q in rows[i]]) for i in ids[a.light]]),n) for h in ('short','delayed')}
    p=s['150']['light_block_centered']['shared_E_free']['3']
    verdict='SECONDARY_BRIGHT' if a.light=='Bright' else ('PRIMARY_STOP' if p['status']!='ADMITTED' else ('CONTINUOUS_RESPONSE_JOINT_DIRECTION_SUPPORTED_DESCRIPTIVE' if all(p[k+'_improvement_vs_original_free']['direction_gate_pass'] for k in ('quantile_loss','circle_excursion')) else 'CONTINUOUS_RESPONSE_JOINT_DIRECTION_NOT_SUPPORTED'))
    out.update(status='V63_ORIGINAL_BOUNDARY_RESPONSE_SCORED',scientific_status=verdict,light=a.light,
      prior_v62_scientific_status=old['scientific_status'],source_58_reauthenticated=True,trial_order=ids[a.light],long_starts=old['long_starts'],
      prior_v62_zip_sha256=PINS[a.light][0],prior_v62_json_sha256=PINS[a.light][1],replay_checks=checks,max_v62_replay_abs=maxerr,
      safety_stops=stops,summary=s,one_step_improvement_percent=one,source_safe_scores=rows,physical_tank_calibrated=False,raw_positions_or_coefficients_exported=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--light',choices=LIGHTS,required=True)
    for k in ('source','diagnostic','v55','v59','v62','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();o={'status':'SOURCE_OR_MODEL_STOP'}
    try:run(a,o)
    except Exception as e:o.update(status='SOURCE_OR_MODEL_STOP',error_type=type(e).__name__,reason=str(e)[:800])
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(o,indent=2,sort_keys=True)+'\n')
    sm={k:v for k,v in o.items() if k not in ('summary','source_safe_scores','trial_order')}
    if 'summary' in o:
        sm['30s']={r:{m:{k:{q:v[q]['mean'] for q in ('loss','quantile_loss','temporal_loss','circle_excursion') if q in v} for k,v in ms.items()} for m,ms in g.items()} for r,g in o['summary']['150'].items()}
        sm['primary']= {k:v for k,v in o['summary']['150']['light_block_centered']['shared_E_free']['3'].items() if k.endswith('_improvement_vs_original_free')}
    print(json.dumps(sm,sort_keys=True),flush=True)
    if o['status']!='V63_ORIGINAL_BOUNDARY_RESPONSE_SCORED':raise SystemExit(1)
if __name__=='__main__':main()
