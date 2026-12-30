"""More extra numbers, NOT PLANNED."""
from step2_recompute import *
c=cuts('min');H=J('recheck/numbers.json')['hidden'];T=J('results/results.json')['exploratory']
tot=z=0
for k in K:
    f='hide_'+k;I=np.where((kt==k)&~ok[f,'filters']&(SC[f,'test','min']>=c[f]))[0];n0=sum(FS[S[f,'test'][i]['pred']][2]==0 for i in I);tot+=len(I);z+=n0;print(f'  {k:20s} wrong and kept {len(I):3d}, of these no file found or invalid {n0}')
print('sum',tot,'no file',z,'| kinds with 0 files when the model is right by files rule: 0 by construction')
print('right answers seen by nine models with 0 files: impossible, all references find files')
print('own-threshold accuracy below plain cascade (filters):',[(k,round(100*H['filters'][k]['cut20'],1),round(100*H['filters'][k]['cascade'],1)) for k in K if H['filters'][k]['cut20']<H['filters'][k]['cascade']])
R=[s for s in T['streams'] if s['right_means']=='filters'];r=[s['running_rate'] for s in R];print('running rate min/max',min(r),max(r),max(R,key=lambda s:s['running_rate'])['hidden']);fr=[s['fixed_rate'] for s in R];print('fixed rate min/max',min(fr),max(fr))
print('streams where running beats fixed accuracy (filters)',[(m,sum(s['running_accuracy']>s['fixed_accuracy'] for s in R if s['mix']==m)) for m in(.1,.3,.6)])
A=[(k,H['files'][k]['auroc']['min']) for k in K if H['files'][k]['auroc']['min'] is not None];print('files-rule AUROC when hidden',[(k,round(v,3)) for k,v in A],'mean',np.mean([v for _,v in A]))
fa=[auroc(SC['hide_'+k,'test','min'][kt!=k],ok['hide_'+k,'files'][kt!=k]) for k in K];print('files-rule AUROC on the kinds each hide model saw',min(fa),max(fa),np.mean(fa))
fa=[auroc(SC['hide_'+k,'test','min'][kt!=k],ok['hide_'+k,'filters'][kt!=k]) for k in K];print('main-rule same',min(fa),max(fa),np.mean(fa))
