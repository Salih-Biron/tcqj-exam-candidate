from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path('.')
runs=json.loads((root/'evidence/official-runs.json').read_text())
lookup={r['run_id']:r for r in runs}
old=lookup['20261128T073553Z_5041f7e12b4b']; new=lookup['20261128T074611Z_fbc42d0078df']
fig,ax=plt.subplots(figsize=(10,4.4),layout='constrained')
for r,label,color in [(old,'Original chain / subsample 4','#b54c40'),(new,'Final complete / subsample 8','#1a7189')]:
 ps=r['quality']['pairwise'];ax.plot(range(len(ps)),[p['median_sampson_px'] for p in ps],marker='o',ms=4,label=label,color=color)
ax.set_xticks(range(21),['-'.join(p['pair']).replace('.png','') for p in old['quality']['pairwise']],rotation=60)
ax.set(ylabel='Median sqrt Sampson error (processed pixels)',xlabel='Independent SIFT / F-RANSAC image pairs',title='Scene B: exported-camera epipolar consistency')
ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2);ax.legend(frameon=False)
fig.savefig(root/'evidence/scene-b-quality.png',dpi=180);plt.close(fig)
run=root/'outputs/scene_c/20261128T074727Z_906af428337f'
b=(run/'artifacts/scene.ply').read_bytes();end=b.index(b'end_header\n')+len(b'end_header\n')
dt=np.dtype([(k,'<f8') for k in ['x','y','z']]+[(k,'u1') for k in ['red','green','blue']])
a=np.frombuffer(b[end:],dtype=dt);p=np.column_stack([a[k] for k in ['x','y','z']]);rgb=np.column_stack([a[k] for k in ['red','green','blue']])/255
idx=np.linspace(0,len(p)-1,min(14000,len(p)),dtype=int)
fig=plt.figure(figsize=(8,6));ax=fig.add_subplot(111,projection='3d');ax.scatter(*p[idx].T,c=rgb[idx],s=1,alpha=.8,rasterized=True)
cs=json.loads((run/'artifacts/cameras.json').read_text())['cameras'];centers=np.array([c['T_world_from_camera'] for c in cs])[:,:3,3]
ax.scatter(*centers.T,c='#c33232',marker='^',s=40,label='Camera centers: 03, 05, 07')
ax.legend(loc='lower left',frameon=False)
ax.view_init(elev=-75,azim=-80);ax.set(xlabel='X (scale unverified)',ylabel='Y',zlabel='Z',title='Scene C: sparse observations and camera centers\n55,580 observations; at most 14,000 displayed')
ax.set_box_aspect(np.maximum(np.ptp(p,axis=0),1e-9));fig.tight_layout();fig.savefig(root/'evidence/scene-c-cloud.png',dpi=160);plt.close(fig)
print('Wrote evidence figures from actual exported artifacts')
