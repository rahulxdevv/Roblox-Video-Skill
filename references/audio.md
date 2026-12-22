# Story audio

Every preview and final uses the supplied Background Music track, clear centered narration and action-specific effects. Keep the full skill private. The [audio bank](../starter_kit/toolkit/assets/audio/SOURCES.md) contains the lossless stereo music and 23 finished effects. No reference video, internet access or paid service is needed for mixing.

## Plan before capture

1. Use [the finished episode](../docs/demo/every-lie.mp4) for delivery and mix balance. If available, also listen to the local reference at `references/videos/voice-and-pacing-45423.mp4`. Aim for bright, youthful, quick conversational English with short pauses before reveals. Give boasts a lift, pull back on emotional lines and leave space for the joke. Use the approved script and original voice performance. For the timing guide run `python toolkit/make_voice.py STORY --voice am_puck --speed 1.12`. Listen to two lines before planning shots. Keep the dry mono `voice.wav` and its matching `words.json` as the clock for captions, lips and camera.
2. Create `STORY/audio.json` alongside the dry voice. Use a fresh cue sheet for each story. The [worked example](../starter_kit/toolkit/assets/audio/every_lie.json) fits only the 77-second Every Lie cut. Choose times from word anchors and the actual animation. Inspect contact frames. Schedule a rush before contact, the hit within one frame and debris a beat later. Use short room or prop details on transitions. Leave most cuts quiet. Never play an impact for an action the audience cannot see or infer.
3. Use `directed` for the final local read. Follow the performance steps below. For a quick draft use `storyteller` for the low-pitched local male narrator. It lifts formants and pitch, accents chosen words and preserves duration. Use `clean` for an already expressive recording or a different voice with the desired pitch. All modes apply presence EQ, compression and sibilance control. Keep the isolated dry voice as input to avoid repeated processing.

```json
{
  "voice": "directed",
  "music_start": 0,
  "music_lufs": -27,
  "music_gain": [[0,0],[2.5,0],[2.9,-4],[3.6,-4],[4.1,0]],
  "accents": [],
  "cues": [[1.25,"sweep",-28,-0.2,1.1],[1.64,"splat",-21,0.1,1]]
}
```

All timing is absolute seconds from narration start. For storyteller mode only, each accent is a syllable time and fractional pitch adjustment, normally −0.08 to +0.15. Each cue is `[start, sound, level, pan, speed]`. Level is the target loudest 85 ms RMS in dBFS before the bus limiter. Start with −30 to −26 for details, −25 to −22 for movement and −22 to −18 for hero impacts. Pan gently between −0.3 and +0.3, matching the frame. Vary repeated sounds around 0.9–1.12 speed. Check intelligibility in mono.

| Action | Bank names |
|---|---|
| Movement | sweep, rush, fall, step, step2, umbrella |
| Water and food | drop, drip, splash, drench, splat, bite |
| Contact and breakage | crush, piano, brick, plate, bonk, tin, tumble |
| Reveal or prop | door, glint, charm, pop |

The music plays under the entire story. Choose an opening offset in seconds with `music_start`. Music loops with a crossfade if needed. Set `music_lufs` to −27 before automatic dialogue ducking. Shape extra dips with increasing `[time, gain in dB]` pairs in `music_gain`. Return to zero after each reveal. Aim for a bed roughly 14–17 LU below speech. Use headphones and a phone speaker or a mono fold-down to catch masking.

## Direct each line

Keep the timing guide and make a separate performance. For revisions work in a new story folder with copies of the original dry `voice.wav`, approved `script.txt`, word times and cue sheet. Use one nonempty line per take. Use the supplied [Every Lie performance](../starter_kit/toolkit/assets/audio/every_lie_performance.json) as an example of how the direction varies across the story. Rebuild the windows and points for new scripts.

1. Mark each line's window in seconds using the actual quiet gaps in the 24 kHz mono guide. Include the consonants at both ends. Recognition timestamps can end early. Give each line at least two increasing points formatted as `[absolute second, semitones, gain dB]`. For example a rising question might use `[[1.1,0,0],[1.6,-1,-0.6],[1.93,4,0.5]]`. Keep the whole line inside its own window.
2. Write `performance.json` with `formants` 1.36, `base_hz` 180 and a `lines` array. Each entry has `window`, `points` and an optional `reading` with the same words as the script. Lift a boast on its stressed vowel, let the punchline land after a small pause, soften the reveal and lift a real question at its last voiced vowel. Use light changes on connecting lines. Avoid capitalizing short words for stress because the voice may spell them out.
3. Install `kokoro-onnx` and the audio requirements. Run `python toolkit/perform_voice.py STORY`. It blends three local voices, records individual takes, aligns their sounds to the timing guide, and renders `directed.wav`. After pitch or gain edits reuse the recordings with `--reuse-takes`. Regenerate if the wording or take direction changes.
4. Set `"voice": "directed"` and `"accents": []` in `audio.json`. Run the mixer. Listen to quoted speech, names and word endings and compare the transcript against the approved script. Check mouth timing at the largest delivery changes. For a new picture build the face track from the finished dry performance. Keep the original guide for retakes.

## Run and check

Install once with `python -m pip install -r toolkit/requirements-audio.txt` after copying the complete toolkit. Put ffmpeg and ffprobe on PATH. Run the usual `assemble.py` command for a new render. It builds `STORY/out/audio/mix.wav` and reuses it when inputs and mix still match. Without a sheet it makes a voice and music draft. Write the effects sheet before delivery.

For an existing video, skip frame generation and run the following. Pass only one video if there is no phone version. Add `--start 12` for an excerpt beginning 12 seconds into the full story.

```sh
python toolkit/mix_audio.py STORY --stems --video STORY/out/video.mp4 STORY/out/video_phone.mp4
ffmpeg -hide_banner -nostats -i STORY/out/audio/video_mixed.mp4 -vn -af ebur128=peak=true:framelog=verbose -f null -
```

The mixer copies the original picture, replaces the audio with a single stereo track and writes separate files in `STORY/out/audio/`. It also saves a 48 kHz master WAV and a mix report. The optional stems are for review before final limiting. Check the encoded file near −15 LUFS integrated and at or below −1.5 dBTP. Check both stream durations, lip sync at the beginning and end, the loudest impact, the quietest line and the last syllable. If a cue masks a word, lower that cue by 2–3 dB and re-mix from dry sources. Keep review files and story-specific voice recordings out of the skill.
