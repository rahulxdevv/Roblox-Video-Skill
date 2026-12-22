# Starter kit — working reference toolkit

These are the Python and Luau tools built for the reference production ("Every Lie Comes With a Punishment").
They are copied here as working examples so a new agent can start from a proven chain instead of an empty folder.
The reference choreography (`luau/build_town.lua`, `luau/itt_core.lua`, `luau/story_props.lua`) is specific to that
story's town and cast — reuse the patterns, replace the places, cast and story drivers for your own video.

## What is included

| File | Purpose |
|---|---|
| `studio_client.py` | Minimal JSON-RPC client for Roblox Studio's built-in `StudioMCP.exe` (list studios, run Luau, `screen_capture` with `camera_position`/`look_at_position`). |
| `viewport.py` | Fast native Windows capture of the named Studio viewport (`PrintWindow`, class `RobloxStudio`, exact size check). |
| `render_portrait.py` | Two overlapping views per 9:16 portrait frame, perspective reprojection + feather; `--native` uses `viewport.py` (about 0.7-0.8 s/frame vs ~2 s with two MCP captures). Resume-safe by frame index. |
| `render.py` | Simple single-view MCP capture loop (fallback). |
| `stills.py` | Compact still sheet at chosen times for visual review. |
| `check_clearance.py` + `luau/clearance.lua` | Preflight scan: body/prop intersections, foot support, camera sightlines and eye framing; shot-specific allowed contacts in the story folder. |
| `load_studio.py` | Loads Luau modules, restores Creator Store kits inside `ServerStorage`, runs the town builder, uploads face pages and loads the story driver(s). |
| `face_track.py` | Compiles `acting.json` + word times + audio into 16-pose face pages and `faces.json`. |
| `make_faces.py` | Draws the 27 R6 expression sheets (male + female) to `content/textures/itt_faces/`. Re-run after a Studio update. |
| `make_voice.py` | Free local Kokoro narration + word timestamps (downloads models on first run). |
| `make_voice_elevenlabs.py` | Optional ElevenLabs narration using `ELEVENLABS_API_KEY` (never hardcode keys). |
| `assemble.py` | Grades frames, draws yellow-highlight captions, applies timed pans/flashes, uses the cached stereo soundtrack and writes a compact phone copy. |
| `mix_audio.py`, `assets/audio/` | [Storyteller voice, supplied score and action effects](../references/audio.md). Install with `python -m pip install -r toolkit/requirements-audio.txt`. Keep the complete bank with the scripts. |
| `report.py` | Measures the encoded video (resolution, fps, blank/flash frames, saturation, brightness, loudness). |
| `resolve_plan.py`, `compare_look.py`, `verify_cast.py`, `verify_world.py` | Plan/look/cast/world checks used during setup. |
| `luau/*.lua` | Reference town builder, core R6 helpers, story props and clearance scanner. |
| `assets/faces/*.png` | 54 generated face textures (27 expressions × male/female). |

Not included: voice model weights (about 330 MB, auto-downloaded by `kokoro-onnx`), narration audio, reference
videos, rendered frames and project-specific story drivers. Keep those in your private project folder.

## Adapting to a new project

1. Copy `toolkit/` next to your project files and edit the paths/names in `load_studio.py`, `build_town.lua` and
   your story driver (`story_place1.lua` + continuation driver).
2. Read the relevant sections of `../references/pipeline.md`, `camera_and_shots.md`, `characters_and_faces.md`,
   `world_and_light.md` and `animation_and_effects.md` before changing the builder.
3. Write a one-page `TOOLS.md` at the project root with measured commands, layout facts and cast notes.
4. Run the chain on a two-sentence test story before rendering the full video.

The skill remains the source of truth; these scripts are a head start, not a fixed template.
