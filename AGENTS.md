# Roblox In This Town — agent entry point

When the user asks for a Roblox story short, an "In this town" video, a vertical Roblox Studio short, or asks to
continue a Roblox video project:

1. Read `SKILL.md` (if this file was copied into a project root without the rest of the package, look for the skill
   at `.agents/skills/roblox-in-this-town/SKILL.md`, `.claude/skills/roblox-in-this-town/SKILL.md`,
   `~/.agents/skills/roblox-in-this-town/SKILL.md` or `~/.gemini/config/skills/roblox-in-this-town/SKILL.md`).
2. If the project has a `TOOLS.md`, read it and reuse the existing toolkit. Otherwise treat the first task as a
   one-time setup run as described in `SKILL.md`.
3. For a new video, read `references/video_ideas.md`, offer three ideas (or use the user's own), and wait for the
   user's pick and script approval before building or rendering.
4. Follow the workflow and checks in `SKILL.md`: real Roblox Studio capture, word-synced captions, timed acting,
   clearance checks, 1080x1920 30 fps output, `-15 LUFS` stereo mix. Follow `references/audio.md` for the bundled score and timed effects.

Rules: never pose or capture frames one tool call at a time (run a background script loop); keep Studio visible and
unminimized while rendering; never hardcode API keys; never upload images to Roblox without the user's consent.

For pitches and scripts, start with `references/story_examples.md` and `references/story.md`. Use `references/story_reference.md` for emotional mysteries. Pitch different genres, test the first image and write the payoff before production. For ideas or scripts alone, skip Studio setup.

For a visual reference, open the demo gallery in `README.md`. The three clips in `docs/demo/` come from one Studio episode. Use them to judge framing and pacing.
