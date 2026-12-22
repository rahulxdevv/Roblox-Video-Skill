"""Compare matching before/after keyframes with a user-supplied set of reference stills."""
import json
from pathlib import Path
import argparse
import numpy as np
from PIL import Image, ImageEnhance
from stills import crop_916

def grade(im, plan):
    gamma = plan.get('gamma', 1)
    table = [round(255*(i/255)**(1/gamma)) for i in range(256)]*3
    return ImageEnhance.Color(im.point(table)).enhance(plan.get('color', 1))

def measure(images):
    rows = []
    for frame in images:
        a = np.array(frame.resize((270,480),Image.Resampling.LANCZOS),dtype=np.float32)/255
        value = a.max(axis=2)
        sat = (value-a.min(axis=2))/np.maximum(value,1.e-5)
        luma = a @ np.array([.299,.587,.114],dtype=np.float32)
        rows.append((sat.mean(),value.mean(),luma.std(),(luma>.985).mean()))
    if not rows:
        raise ValueError('Expected at least one input frame')
    fields = ('median_saturation','mean_value','mean_luma_std','near_white_fraction')
    values = [np.median(rows,axis=0)[0], *np.mean(rows,axis=0)[1:]]
    return {'samples':len(rows), **{k:round(float(v),4) for k,v in zip(fields,values)}}

def compare(folder,reference,fps):
    originals=sorted((folder/'before'/'stills').glob("s_*.jpg"))
    if not originals:
        raise ValueError('No baseline shots in before/stills')
    times=[float(p.stem.split('_')[-1]) for p in originals]
    keys=[int(t*fps+.5) for t in times]
    plan=json.loads((folder/'plan.resolved.json').read_text(encoding='utf-8'))
    def load(path):
        with Image.open(path) as im:
            return crop_916(im.convert('RGB'))
    old=[load(p) for p in originals]
    new=[load(folder/'frames'/f"{n:05d}.jpg") for n in keys]
    final=[grade(im,plan) for im in new]
    report={'target_seconds':times, 'frame_indices':keys, 'fps':fps,
            'notes':'All samples center-cropped to 9:16 at 270 x 480. Reference includes captions. Story samples exclude captions and impact flash.',
            'reference':measure(load(p) for p in sorted(reference.glob('f_*.jpg'))),
            'before':measure(old), 'studio':measure(new), 'graded':measure(final)}
    (folder/'comparison.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
    out=folder/'comparison'
    out.mkdir(exist_ok=True)
    for key,left,right in zip(keys,old,final):
        left.save(out/f'before_{key}.png')
        right.save(out/f'after_{key}.png')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('reference',type=Path)
    ap.add_argument('--fps',type=int,default=30)
    args=ap.parse_args()
    compare(args.folder,args.reference,args.fps)
