"""Finish a story from the isolated narrator, a timed cue sheet and the bundled music."""
import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import ndimage, signal

BANK = Path(__file__).resolve().parent / "assets" / "audio"
R = 48000
METER = pyln.Meter(R)


def db(x):
    return np.power(10., np.asarray(x) / 20.)


def integrated(x):
    value = float(METER.integrated_loudness(x))
    if not math.isfinite(value):
        raise ValueError("Silent stem. Check source files.")
    return value


def at_rate(x, sr):
    g = math.gcd(sr, R)
    return signal.resample_poly(x, R // g, sr // g, axis=0).astype('float32')


def filter_audio(x, hz, kind):
    return signal.sosfilt(signal.butter(2, hz, fs=R, btype=kind, output='sos'),
                          x, axis=0).astype('float32')


def rms(x, seconds):
    return np.sqrt(np.maximum(1e-10, ndimage.uniform_filter1d(x*x, round(seconds*R))))


def storyteller(x, sr, accents):
    # Raise formants and voiced pitch separately. Undo the duration change inside
    # the same PSOLA pass so consonants stay on the existing caption/pose clock.
    import parselmouth as pm
    from parselmouth.praat import call
    scale = 1.285
    src = pm.Sound(x, sr)
    call(src, 'Override sampling frequency', sr*scale)
    m = call(src, 'To Manipulation', .01, 82, 410)
    tier = call(m, 'Extract pitch tier')
    if not call(tier, 'Get number of points'):
        raise ValueError("No pitch detected. Check narration or select --voice clean.")
    formula = "max(117,166+(self-143)*1.46)*(1+0.044*sin(x*6.8))"
    for t, amount in accents:
        formula += f"*(1+({amount})*exp(-((x*{scale}-{t})^2)/0.035))"
    call(tier, 'Formula', 'min(318, '+formula+')')
    call([tier, m], 'Replace pitch tier')
    d = call(m, 'Extract duration tier')
    for at in (0, src.xmax):
        call(d, 'Add point', at, scale)
    call([d, m], 'Replace duration tier')
    y = call(m, 'Get resynthesis (overlap-add)').resample(sr).values[0]
    return np.pad(y[:len(x)], (0, max(0, len(x)-len(y))))


def recording(story, mode):
    return story/('directed.wav' if mode == 'directed' else 'voice.wav')


def narrator(story, mode, accents):
    x, sr = sf.read(recording(story, mode), always_2d=True)
    x = x.mean(axis=1)
    if mode == "storyteller":
        x = storyteller(x, sr, accents)
    x = filter_audio(at_rate(x, sr), 85, 'high')
    x *= db(-20-integrated(x))
    # Gentle presence, syllable compression and dynamic de-essing.
    x += .38 * filter_audio(x, [1150, 4050], 'bandpass')
    air = filter_audio(x, 5700, 'high')
    x -= air * np.clip((rms(air, .025)-.027)*6, 0, .48)
    compression = .38 if mode == "directed" else .54
    x *= np.clip((.105/rms(x, .075))**compression, .54, 1.48)
    for t, amount in accents:
        a, b = max(0, int((t-.23)*R)), min(len(x), int((t+.23)*R))
        if b > a:
            x[a:b] *= db(11*amount*np.hanning(b-a))
    x = np.tanh(1.75*x)
    x *= db(-18.5-integrated(x))  # centre-panned, ~ -15.5 stereo
    return x.astype('float32')


def music(n, voice, config):
    m, sr = sf.read(BANK/'Music.flac', dtype='float32', always_2d=True)
    start = int(config.get('music_start', 0)*sr)
    if not 0 <= start < len(m)-int(.35*sr):
        raise ValueError("Music start is outside the track")
    m = at_rate(m, sr)
    overlap = round(.35*R)
    ramp = np.linspace(0, math.pi/2, overlap, dtype='float32')[:, None]
    bed = np.zeros((n, 2), dtype='float32')
    first = m[round(start*R/sr):]
    end = min(n, len(first))
    bed[:end] = first[:end]
    while end < n:
        lap = min(overlap, end)
        bed[end-lap:end] *= np.cos(ramp[-lap:])
        bed[end-lap:end] += m[:lap]*np.sin(ramp[-lap:])
        count = min(len(m)-lap, n-end)
        bed[end:end+count] = m[lap:lap+count]
        end += count
    bed -= .32*filter_audio(bed, [850, 4400], 'bandpass')
    level = config.get("music_lufs", -27)
    bed *= db(level-integrated(bed))
    # Sidechain with lookahead and a slower release. Hold through small word gaps.
    active = np.clip((rms(voice, .042)-.008)*25, 0, 1)
    duck = ndimage.maximum_filter1d(active, int(.26*R), origin=int(.05*R))
    duck = ndimage.uniform_filter1d(duck, int(.155*R))
    gain = -3.6*duck
    points = config.get('music_gain', [])
    if points:
        times, values = zip(*points)
        if any(b <= a for a,b in zip(times, times[1:])):
            raise ValueError("Music automation must be in increasing time order")
        gain += np.interp(np.arange(n), np.array(times)*R, values)
    bed *= db(gain[:, None])
    bed[:min(n,2400)] *= np.linspace(0,1,min(n,2400))[:,None]
    fade = min(n//3, int(.69*R))
    bed[-fade:] *= np.linspace(1,0,fade)[:,None]
    return bed


def foley(n, cues):
    bus = np.zeros((n, 2), dtype='float32')
    for t, name, level, pan, speed in cues:
        if not (0 <= t < n/R and re.fullmatch('[a-z0-9_]+', name)
                and -1 <= pan <= 1 and -45 <= level <= -14 and .5 <= speed <= 2):
            raise ValueError(f"Invalid effect {name} at {t}")
        x, sr = sf.read(BANK/'sfx'/(name+'.flac'), dtype='float32')
        if speed != 1 or sr != R:
            x = signal.resample(x, round(len(x)*R/sr/speed))
        x *= min(db(level)/max(rms(x, .085)), db(-9)/max(abs(x)))
        at = round(t*R)
        x = x[:n-at]
        bus[at:at+len(x)] += x[:, None]*np.sqrt([1-pan,1+pan])
    return bus


def master(x):
    x *= db(-15-integrated(x))
    # Keep peaks under the AAC ceiling, with a smooth attack around transients.
    peaks = ndimage.maximum_filter1d(np.max(abs(x), axis=1), 1921)
    gain = np.minimum(1., db(-2.4)/np.maximum(peaks, .0001))
    x *= ndimage.uniform_filter1d(gain, 1441)[:, None]
    x[-480:] *= np.linspace(1,0,480)[:, None]
    return x


def export(video, out, mix, start):
    info = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=duration,nb_frames','-of','json',str(video)]))['streams'][0]
    length = float(info['duration'])
    if start < 0 or start >= len(mix)/R or length > len(mix)/R-start+.35:
        raise ValueError(f"Check video and narration durations for {video}")
    audio = mix[round(start*R):round((start+length)*R)].copy()
    if start:
        audio[:480] *= np.linspace(0,1,len(audio[:480]))[:,None]
    if start+length < len(mix)/R:
        k = min(len(audio), 4800)
        audio[-k:] *= np.linspace(1,0,k)[:,None]
    result = out/(video.stem+'_mixed.mp4')
    if result.resolve() == video.resolve():
        raise ValueError("Use a separate output folder")
    tmp = result.with_suffix('.partial.mp4')
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),
                    '-f','f32le','-ar',str(R),'-ac','2','-i','pipe:0',
                    '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',
                    '-b:a','224k','-af',f'apad,atrim=duration={length}',
                    '-movflags','+faststart',str(tmp)],input=audio.astype('<f4').tobytes(),check=True)
    tmp.replace(result)
    print(result)
    return str(result)


def cache_key(story, config, mode):
    digest = hashlib.sha256(json.dumps([config, mode], sort_keys=True).encode())
    for src in [Path(__file__), recording(story, mode), BANK/'Music.flac', *sorted((BANK/'sfx').glob('*.flac'))]:
        digest.update(src.name.encode())
        digest.update(src.read_bytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('story', type=Path)
    parser.add_argument('--video', nargs='+', type=Path, default=[])
    parser.add_argument('--start', type=float, default=0., help='Story offset for excerpt videos')
    parser.add_argument('--out', type=Path, help='Output folder (default STORY/out/audio)')
    parser.add_argument('--voice', choices=['storyteller','clean','directed'])
    parser.add_argument('--stems', action='store_true')
    parser.add_argument('--reuse', action='store_true', help='Reuse matching assembly mix if available')
    args = parser.parse_args()
    story = args.story
    out = args.out or story/'out/audio'
    out.mkdir(exist_ok=True, parents=True)
    if args.stems and out.resolve() == story.resolve():
        raise ValueError("Keep exported stems separate from the source folder")
    sheet = story/'audio.json'
    if sheet.exists():
        config = json.loads(sheet.read_text(encoding='utf-8-sig'))
    else:
        print("Preview only. Add story/audio.json with timed effects before final delivery.")
        config = {"cues": []}
    mode = args.voice or config.get('voice', 'storyteller')
    if not config["cues"]:
        print("No effects scheduled. Check the action and add cues before delivery.")
    if mode not in ('storyteller', 'clean', 'directed'):
        raise ValueError("Unknown narrator mode")
    key = cache_key(story, config, mode)
    report_path = out/'mix.json'
    if args.reuse and not args.video and not args.stems and report_path.exists() and (out/'mix.wav').exists():
        cached = json.loads(report_path.read_text(encoding='utf-8'))
        if cached.get('key') == key and cached.get('wav_hash') == hashlib.sha256((out/'mix.wav').read_bytes()).hexdigest():
            print("Reusing verified mix", out/'mix.wav')
            return
    voice = narrator(story, mode, config.get('accents', []))
    fx = foley(len(voice), config['cues'])
    bed = music(len(voice), voice, config)
    if args.stems:
        for name, stem in [('narrator',voice),('music',bed),('effects',fx)]:
            sf.write(out/(name+'.wav'), stem, R, subtype='FLOAT')
    mix = master(voice[:,None]+bed+fx)
    sf.write(out/'mix.wav', mix, R, subtype='PCM_24')
    report = dict(voice=mode, duration=len(mix)/R, cues=len(config['cues']),
                  music_lufs=integrated(bed), narrator_lufs=integrated(voice)+3.01,
                  mix_lufs=integrated(mix), sample_peak_db=float(20*np.log10(abs(mix).max())))
    print(json.dumps(report, indent=2))
    report['videos'] = [export(v,out,mix,args.start) for v in args.video]
    report.update(key=key, wav_hash=hashlib.sha256((out/'mix.wav').read_bytes()).hexdigest())
    report_path.write_text(json.dumps(report,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
