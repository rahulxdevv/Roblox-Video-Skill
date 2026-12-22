# Town shorts in this project

These are the measured defaults from the reference production (the "Every Lie Comes With a Punishment" story). The same rules work for any story: resolve paths from the folder containing `TOOLS.md` (the user's project root). On a fresh machine, use `INSTALL.md` and create `TOOLS.md` during setup; the local reference videos below are optional examples if they were copied with the project. Keep any working skill copy and the project copy in sync.

## Start with the included demos

Compare the setup and impact in the [opening clip](../docs/demo/opening.mp4), then check how the gaze, speech and prop timing interact in the [cafe clip](../docs/demo/cafe.mp4). Watch the [complete episode](../docs/demo/every-lie.mp4) to see the umbrella pay off. The [gallery](../README.md#watch-the-demos) shows original Studio captures before captions. The [story examples](story_examples.md) work without the private reference library.

## Optional production references

| Local reference | Review | Apply |
| --- | --- | --- |
| `references/videos/town-lighting-and-color-60s.mp4` | `ref_analysis/itt_sheet.png` | Check sunlit faces against cool shadows, clear rooflines and textured ground. Compare a close-up, full figure and wide shot. Leave room for a caption and preserve white clothing detail. |
| `references/videos/robux-environment-outfits-and-motion-720p.mp4` | `ref_analysis/robux/scenes.jpg`, `action.jpg`, `outfits.jpg` | Use the broad sidewalk, lane markings, irregular tree silhouettes, low greenery and hazier towers for depth. Study 2.3–5.3 seconds for gesture timing. Compare the speaker's shoulders with the listener's head. |
| `references/videos/story-hooks-and-payoff-36884.mp4` | [Timed story notes](story_reference.md) | Study the opening gesture at 0:00, the failed fix at 1:06 and the meaning of the final callback at 2:46. Use [the script checklist](story.md) before planning shots. |
| `references/videos/voice-and-pacing-45423.mp4` | `ref_analysis/voice_style.jpg` and `ref_voice.wav` | Listen for pacing and emphasis. Study how contrasting hair and clothing keep faces distinct indoors. Preserve an approved track when revising pictures. |

Video paths start at the project root. The review files are relative to `stories/every_lie_punishment/`. Treat the examples as direction for original scenes. Inspect each new reference alongside the existing set. Keep user corrections with the shot that prompted them.

## Design the shot

1. Start with the actors' walking lanes, the route of every falling object and the camera's full portrait view. Build pavement, curbs and crossings to scale. Keep trees, poles, hedges and background pedestrians off those routes. Inspect both ends and the middle of the camera move. A hedge below the eye rays can still block the bottom quarter of the picture.
2. Use a single sky and soft Terrain clouds. Leave open sky for a falling object. The opening must stay clear of floating sphere clusters. Use the town's faceted canopies at varied heights in green and amber, with forked trunks and space between crowns. Use recessed shop windows, lintels, signs and roof trim at street level. Lower contrast on distant towers.
3. Audition complete outfits in Studio. The 20 local shirt/pants pairs in `look_v4/wardrobe.json` match `wardrobe1.jpg` through `wardrobe5.jpg` in that folder. Try modern combinations across boys and girls such as varsity jackets, flannel, knit cardigans, washed denim, a racing jacket or sportswear. Pick different cuts and silhouettes. Match sleeves, cuffs, shoes, skin tone and accessories. Vary bags, jewelry, bows, caps and headphones. Keep hands and eyes visible in speaking and reaction poses.
4. Rehearse an anticipatory glance, a lead shoulder, an asymmetric hand gesture, a short hold and recovery. Keep the listener quiet until the action lands. In the rain and pie shots the witnesses react 0.15 and 0.14 seconds later. Adjust the delay for a new story. Tie walk cycles to distance and constrain carried props to a grip. Sample the planted foot and check for sliding during turns.
5. Match a speaking face, a full body, a two-shot and the busiest frame to the references at phone size. Compare the direction and quality of the light before applying a grade. Check for silhouettes merging in projection even when actors stand far apart in the world.

## Physical gags

The reusable examples are in `toolkit/luau/story_props.lua`, `build_town.lua` and `stories/every_lie_punishment/story_place1.lua`. Inspect what the camera sees before, during and after contact. Prefer parts that tell the viewer what the object is, especially at small sizes.

- **Rain**. Keep the sky clear of the old gray bubble cluster. A single tapered blue drop accelerates in from above. Small spray arcs begin at the head and die away promptly.
- **Pie**. Show the baked lattice, fruit filling, crimped crust and fluted metal tin during flight. Rotate the whole model around one pivot. On contact leave an irregular cream splat, berry pieces and drips in head space. Separate the tin from the face, rotate it flat and land it using the lowest point of the base. Avoid flat discs with a white dot. Review 7.77, 7.92, 8.07 and 8.55 seconds.
- **Vehicle**. Use a three-quarter view. Show the wheels, windshield rake, pillars, headlights, grille, mirrors, bumper and a clear silhouette before impact. On the word “crushed” the roof and glass compress, the hood folds up, the bumper drops and one wheel twists. Keep the other tires planted. The piano settles into the damage and stays there. Launch debris away from the cast, with gravity and finite landings. Check the intact car, approach, first contact, peak compression and settled state around 10.4, 12.87, 12.93, 13.07 and 13.77 seconds. Keep the damage visible through any flash.
- Pose from absolute time and saved rest transforms. Seek past impact, back before it, then to the same impact again. Confirm the poses agree. Keep unused props away from the visible set. Recreate a character or prop's state explicitly on the next cut.

## Clearance and capture

Use the commands in `TOOLS.md`. For another story adapt the config, drivers, duration and local asset list together.

1. In Edit mode rebuild the named place. Verify clothing, hair, face textures and the six classic R6 joints on each actor. Capture a cast sheet, then shot stills. Reset the driver after test poses.
2. Copy `clearance_place1.lua` as a starting point. List every moving prop and every focal actor for each shot. Allow intentional contact only for the right pair of parts and the right time. Separate a permitted contact from permitted visual occlusion. An umbrella grip can touch a hand and still obscure a face.
3. Run `toolkit/check_clearance.py` at the delivery frame rate. It steps the actual driver and checks inter-character, prop and set intersections, foot support and camera sightlines to eyes, visible torsos and legs. Use the first and last failing frame in the JSON report to reproduce the problem. Adjust the route, pose, camera or prop, then rerun the entire check. Stop capture on a failed scan.
4. These tests sample collision geometry. Inspect within-rig cosmetics, static scenery, decorative particles, transparent and non-queryable objects, screen edges, contact between samples and caption overlap separately. Slow down fast impacts for review. A clean report alone cannot establish that the image looks right.
5. Use a fresh version folder after a visual change. Keep the matching Lua, plan, captions, narration and clearance report. Resume only matching frames. Leave Studio unminimized. Reject blank, missing and damaged frames. Review the opening, every impact and the final encoded preview with sound before moving on.

## Finish a full story from an approved preview

The reference production approved the first 21.55 s (frames 0-645 at 30 fps) as `look_v6`, then extended it to 77.12 s as `full_v6`.

1. Create the full folder beside the preview (`full_v6`) with the same `voice.wav`, `words.json`, `plan.resolved.json`, `acting.json` and compiled face pages. Copy the reviewed frame JPEGs into `full_v6/frames` only after hash-checking them against the approved preview folder.
2. Load the first-scene driver and the continuing driver in one command: `load_studio.py --place <place> --story story_place1.lua --faces full_v6/faces.json --continuation finale.lua`. The continuing driver must be a pure function of `t` that reuses the same cast, effects and face textures and restores any prop the first scene touched.
3. Run `check_clearance.py` on the continuing driver across the rest of the narration (`--start-frame 646 --end 77.12`). Confirm the report's `frames` count equals the interval you asked for. On the reference story it covered 1,668 frames with 132,348 body, 54,427 prop, 16,284 foot and 13,894 sightline checks and no issues.
4. Intentional contact between a held prop and the gripping arm lasts until the shot cuts away, not until the gesture hold ends. In the finale the burnt toast stays in Leo's hand until the cut at 37.62 s; a contact window that ended with the gesture hold at 36.51 s flagged 33 frames on `Right Arm x Toast`. Extending only that arm/head contact window to the cut cleared it without allowing any other overlap.
5. Capture the remaining frames with the native viewport renderer (`render_portrait.py full_v6 --end 77.12 --start-frame 646 --native`), then assemble the whole range (`assemble.py full_v6 --out out/every_lie_v6_full.mp4 --t1 77.12 --fps 30`) and run `report.py` on the encoded file. Existing frames are skipped, so an interrupted capture resumes where it stopped.
6. The reference full encode measured 1080x1920, 30 fps, 77.2 s, 174.2 MB (phone copy 53.5 MB), 0 black/flash frames, median saturation 0.384, mean brightness 0.682 and -16.0 LUFS with -1.4 dBFS peak. The 1,668 remaining frames captured at about 0.67 s each (~19 min including one resume) against about 2 s each with two MCP captures; review the encoded result with `report.py` output and a contact sheet at the scene cuts.

## Performance track

Use the latest `TOOLS.md` commands. In `stories/every_lie_punishment/acting.json`, `show` controls visible performance intervals, `speak` assigns lines to one actor, and `blinks` contains eyelid closure times in seconds. Each key holds time, smile, surprise, horizontal gaze, upward gaze and laughter. The compiler uses eased interpolation and audio amplitude sampled at the output rate. The sheets in `look_v6/face_track` use 16 poses per page. Keep them with their `faces.json` index. The compiler uses word-level vowel and lip-closure cues, so check sound and picture together.

Review the inn conversation at 3.73 seconds, the school exchange at 6.96, the promise at 11.27, the officer listening at 14.95, the dolly into Leo at 17.07 and Maya's arrival at 21.22. At each exchange, check the speaker's target, the listener's reaction delay and whether hair or a flat face card vanishes at a steep angle. Check foreground lamps, street trees and the umbrella along the full route. The pan effect belongs only around a cut. The Leo close-up continues the officer shot without a cut.
