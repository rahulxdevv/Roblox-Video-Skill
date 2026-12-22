"""Compile a timed actor sheet from voice energy, word boundaries and performance cues."""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copy2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
import make_faces as face
from studio_client import find_studio_textures_dir

def ease(a,b,x):
    u=max(0,min(1,(x-a)/(b-a)))
    return u*u*(3-2*u)

def speech(samples,sr,words,frames,fps):
    # Center a 50 ms window just ahead of the picture. Smooth without carrying
    # vowels across pauses or assigning a narrator's words to a listener.
    rms=[]
    for i in range(frames):
        center=int(sr*(i/fps+.023))
        block=samples[max(0,center-sr//40):center+sr//40]
        rms.append(np.sqrt((block**2).mean()) if len(block) else 0)
    envelope=np.clip(np.array(rms)/max(.001,np.percentile(rms,92)),0,1)
    envelope=np.convolve(envelope,[.14,.72,.14],'same')
    result=[]
    for i,value in enumerate(envelope):
        t=i/fps+.023
        word=next((w for w in words if w['s']<=t<w['e']),None)
        if word is None:
            result.append((0,0))
            continue
        text=word['w'].lower().strip('.,?!"')
        if text.startswith(('p','b','m')):
            value*=ease(0,.047,t-word['s'])
        if text.endswith(('p','b','m')):
            value*=ease(0,.052,word['e']-t)
        rounded=any(s in text for s in ('oo','ow','ou','zero','no','oh','one','leo'))
        result.append((float(value),float(rounded)*min(1,value*2)))
    return np.array(result)

def draw(params,female):
    smile,shock,blink,gaze,up,jaw,roundness,laugh=params
    im=Image.new('RGBA',(512,512))
    d=ImageDraw.Draw(im)
    if female or laugh>.32: face.draw_blush(d)
    for side in (-1,1):
        x=.5+side*.151
        h=(.057+.022*shock)*(1-blink)*(1-laugh*.95)
        eye_y=.418-up*.018
        if h<.012:
            face.thick_curve(d,[(x+.052*u,eye_y-.024*(1-u*u)*laugh) for u in np.linspace(-1,1,13)],.019)
        else:
            face.draw_oval_eye(d,x+.024*gaze,eye_y,.041,h,female=female)
        face.draw_brow(d,x,.295-shock*.057+side*.016*smile,.077,side*(.012+.013*shock),.018,.019)
    halfwidth=.084+.032*smile-.037*roundness-.026*shock+.008*jaw
    height=.068*jaw+.054*shock+.058*laugh
    if height<.012:
        face.thick_curve(d,[(.5+halfwidth*u,.642+.034*smile*(1-u*u)) for u in np.linspace(-1,1,15)],.018)
    else:
        face.draw_open_mouth(d,.5,.65,halfwidth,height,teeth=roundness<.5 and shock<.6 and height>.026,tongue=height>.043)
    return im.resize((256,256),Image.Resampling.LANCZOS)

def compile_track(folder,cues_path):
    face.W=512
    cues=json.loads(cues_path.read_text(encoding='utf8'))
    words=json.loads((folder/'words.json').read_text(encoding='utf8'))
    audio,sr=sf.read(folder/'voice.wav',always_2d=True,dtype='float32')
    fps=cues['fps']
    count=round(cues['end']*fps)
    mouth=speech(audio.mean(axis=1),sr,words,count,fps)
    out=folder/'face_track'
    out.mkdir(exist_ok=True)
    dest=find_studio_textures_dir()/'itt_faces'
    dest.mkdir(exist_ok=True)
    frames={}
    tiles={}
    names=[]
    pages=[]
    for actor,track in cues['actors'].items():
        ids=[]
        female=track.get('female',False)
        keys=track['keys']
        for i in range(count):
            t=i/fps
            if not any(a<=t<b for a,b in track['show']):
                ids.append(0)
                continue
            left=next((k for k in reversed(keys) if k[0]<=t),keys[0])
            right=next((k for k in keys if k[0]>t),left)
            u=ease(left[0],right[0],t) if left!=right else 0
            smile,shock,gaze,up,laugh=[a+(b-a)*u for a,b in zip(left[1:],right[1:])]
            blink=max([0]+[1-ease(.016,.098,abs(t-b)) for b in track.get('blinks',[])])
            jaw,rounded=0,0
            for start,end in track.get('speak',[]):
                if start<=t<end:
                    jaw,rounded=mouth[i]
                    jaw*=ease(start,start+.05,t)*ease(0,.065,end-t)
            params=tuple(round(v*15)/15 for v in (smile,shock,blink,gaze,up,jaw,rounded,laugh))
            key=(female,params)
            if key not in tiles:
                n=len(tiles)
                if n%16==0: pages.append(Image.new('RGBA',(1024,1024)))
                pages[-1].paste(draw(params,female),((n%4)*256,(n%16//4)*256))
                tiles[key]=n+1
            ids.append(tiles[key])
        frames[actor]=ids
    for page in pages:
        name='speech_'+hashlib.sha256(page.tobytes()).hexdigest()[:16]+'.png'
        page.save(out/name)
        copy2(out/name,dest/name)
        names.append(name)
    data={'fps':fps,'pages':names,'frames':frames}
    (folder/'faces.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    print(f'{len(tiles)} expression poses, {len(pages)} sheets, {len(frames)} actors')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('cues',type=Path)
    args=ap.parse_args()
    compile_track(args.folder,args.cues)
