"""Direct alternate local line readings against a locked picture and caption timeline."""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from parselmouth import Sound
from parselmouth.praat import call
from scipy import ndimage, signal, spatial
from scipy.interpolate import PchipInterpolator


def features(x, sr):
    # Log bands, with reduced sensitivity to changing pitch and microphone colour.
    f, t, z = signal.stft(x, sr, nperseg=int(.04*sr), noverlap=int(.03*sr))
    edges = np.geomspace(150, 8500, 36)
    m = np.stack([np.sqrt(np.mean(abs(z[(f >= a) & (f < b)])**2, axis=0))
                  for a,b in zip(edges, edges[2:])],axis=1)
    m = np.log(m+.0005)
    return t, ndimage.gaussian_filter1d(m - np.mean(m, axis=0), .9, axis=1)


def clock(take, guide, sr):
    # Align syllables to the original read, keeping a little timing freedom.
    a, x = features(take, sr)
    b, y = features(guide, sr)
    cost = spatial.distance.cdist(x, y, 'cosine')
    cost += 2.8*(a[:,None]/a[-1]-b[None,:]/b[-1])**2
    d = np.full((len(a)+1,len(b)+1),np.inf)
    d[0,0] = 0
    for i, row in enumerate(cost,1):
        for j, v in enumerate(row,1):
            d[i,j] = v+min(d[i-1,j-1],d[i-1,j]+.16,d[i,j-1]+.16)
    i,j = len(a),len(b)
    path = np.zeros(len(a))
    while i and j:
        path[i-1] = b[j-1]
        step = np.argmin([d[i-1,j-1],d[i-1,j]+.16,d[i,j-1]+.16])
        i -= int(step != 2)
        j -= int(step != 1)
    grid = np.linspace(0,len(take)/sr,round(len(take)/sr/.035)+1)
    speed = ndimage.gaussian_filter1d(np.gradient(path,.01),6)
    rate = np.interp(grid,a,np.clip(speed,.54,1.34))
    rate = .9*rate+.1*len(guide)/len(take)
    target = np.r_[0.,np.cumsum(np.diff(grid)*(rate[1:]+rate[:-1])*.5)]
    ratio = (len(guide)/sr)/target[-1]
    return grid, rate*ratio, target*ratio


def direct(take, guide, sr, points, start, scale, base):
    source, rate, target = clock(take,guide,sr)
    curve = np.asarray(points, dtype=float)
    times, pitch, gain = curve.T
    def shape(arr, at):
        return PchipInterpolator(times,arr)(np.clip(at+start,times[0],times[-1]))

    sound = Sound(take, sr)
    call(sound,'Override sampling frequency',sr*scale)
    manip = call(sound,'To Manipulation',.01,78,440)
    tier = call(manip,'Extract pitch tier')
    table = call(call(tier,'Down to TableOfReal','Hertz'),'To Matrix').values
    at, f0 = table.T
    semis = shape(pitch,np.interp(at*scale,source,target))
    # Retain the actor's micro-inflections within each larger phrase arc.
    voiced = (f0>95) & (f0<325)
    if not voiced.any():
        raise ValueError(f"No usable speech at {start}s")
    median = np.median(f0[voiced])
    center = base*(median/155)**.32
    hz = center*(f0/median)**.76*2**(semis/12)
    new = call('Create PitchTier','directed',0,sound.xmax)
    for t,h in zip(at,np.clip(hz,108,325)):
        call(new,'Add point',float(t),float(h))
    call([new,manip],'Replace pitch tier')
    duration = call(manip,'Extract duration tier')
    for t,r in zip(source/scale,rate*scale):
        call(duration,'Add point',min(sound.xmax,float(t)),float(r))
    call([duration,manip],'Replace duration tier')
    out = call(manip,'Get resynthesis (overlap-add)').resample(sr).values[0]
    out = np.pad(out[:len(guide)],(0,max(0,len(guide)-len(out))))
    out *= .105/max(.001,np.mean(out**2)**.5)
    out *= 10**(shape(gain,np.arange(len(out))/sr)/20)
    fade = np.linspace(0,1,int(.005*sr))
    out[:len(fade)] *= fade
    out[-len(fade):] *= fade[::-1]
    return out


def generate(story, folder, plan, sr):
    from kokoro_onnx import Kokoro
    from make_voice import MODEL_DIR, download_if_missing, KOKORO_MODEL_URL, KOKORO_VOICES_URL
    model = download_if_missing(KOKORO_MODEL_URL, MODEL_DIR/'kokoro-v1.0.onnx')
    voices = download_if_missing(KOKORO_VOICES_URL, MODEL_DIR/'voices-v1.0.bin')
    k = Kokoro(str(model),str(voices))
    v = (.56*k.get_voice_style('am_liam')+.28*k.get_voice_style('am_michael')
         +.16*k.get_voice_style('am_puck'))
    script = [s.strip() for s in (story/'script.txt').read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    if len(plan['lines']) != len(script):
        raise ValueError("One performance entry per script line required")
    for i,(row,line) in enumerate(zip(plan['lines'],script),1):
        text = row.get('reading',line)
        if re.findall(r"[\w']+",text.lower()) != re.findall(r"[\w']+",line.lower()):
            raise ValueError(f"Script mismatch on line {i}")
        print(f"Recording {i}/{len(script)}", flush=True)
        y, s = k.create(text,voice=v,speed=.96,lang='en-us',clause_pause=.07,sentence_pause=.09)
        if sr != s:
            raise ValueError('Use the original 24 kHz local guide')
        sf.write(folder/f'line{i}.wav',y,s,subtype='FLOAT')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('story',type=Path)
    parser.add_argument('--reuse-takes',action='store_true',help='Use existing line WAVs for direction changes')
    args = parser.parse_args()
    story = args.story
    plan = json.loads((story/'performance.json').read_text(encoding='utf-8-sig'))
    x,sr = sf.read(story/'voice.wav')
    if x.ndim != 1 or sr != 24000:
        raise ValueError('Use a dry 24 kHz mono guide')
    folder = story/'takes'
    folder.mkdir(exist_ok=True)
    if not args.reuse_takes:
        generate(story,folder,plan,sr)
    script = [s.strip() for s in (story/'script.txt').read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    if len(plan['lines']) != len(script):
        raise ValueError('Performance must cover the full script')
    result = np.zeros_like(x)
    last = 0
    for i,row in enumerate(plan['lines'],1):
        start,end = row['window']
        a,b = round(sr*start),round(sr*end)
        if not last <= a < b <= len(x):
            raise ValueError(f'Check window for line {i}')
        if len(row['points']) < 2 or any(not 0 <= p[0] <= len(x)/sr or abs(p[1]) > 12 or abs(p[2]) > 6 for p in row['points']):
            raise ValueError(f'Check performance points for line {i}')
        last = b
        take,s = sf.read(folder/f'line{i}.wav')
        if s != sr or take.ndim != 1:
            raise ValueError(f'Check sample format for line {i}')
        result[a:b] = direct(take,x[a:b],sr,row['points'],start,
                             plan.get('formants',1.36),plan.get('base_hz',180))
    sf.write(story/'directed.wav',result,sr,subtype='FLOAT')


if __name__ == '__main__':
    main()
