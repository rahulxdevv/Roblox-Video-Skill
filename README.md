<div align="center">

# Roblox Video Skill

**Write, direct and render vertical stories in Roblox Studio.**

[Watch the demos](#watch-the-demos) · [Install](INSTALL.md) · [Read the skill](SKILL.md) · [Explore the toolkit](starter_kit/README.md)

<a href="docs/demo/every-lie.mp4?raw=true"><img src="docs/demo/preview.gif" width="660" alt="Three moments from Every Lie playing side by side. Leo speaks in the town square, a pie lands at the café and Maya lifts her umbrella."></a>

*In This Town, Every Lie Comes With a Punishment*

</div>

Leo is famous for being the most honest kid in town. He lies all the time. Why does his best friend carry an umbrella on sunny days?

This skill takes an idea like that from the first spoken line to a finished Short. Your agent writes the script with you, stages the action in Studio and times each shot to the voice track. Python and FFmpeg handle capture, captions, sound and export.

## Watch the demos

Select a screenshot to open its MP4 with sound. The first and last clips are excerpts from the full episode in the middle.

| [Opening gag](docs/demo/opening.mp4?raw=true) | [Full episode](docs/demo/every-lie.mp4?raw=true) | [Café scene](docs/demo/cafe.mp4?raw=true) |
| :---: | :---: | :---: |
| [![A piano lands on the mayor's red car](docs/screenshots/piano.jpg)](docs/demo/opening.mp4?raw=true) | [![Leo and Maya in the square with the clock tower behind them](docs/screenshots/square.jpg)](docs/demo/every-lie.mp4?raw=true) | [![Leo and Maya sit under the Honesty Only sign](docs/screenshots/cafe.jpg)](docs/demo/cafe.mp4?raw=true) |
| **0:14** · Set up the rule | **1:17** · Follow the clues | **0:14** · Watch the reaction |

The screenshots are original Studio captures before captions. The MP4s are smaller viewing copies of the 1080 × 1920, 30 fps master. [Opening file](docs/demo/opening.mp4) · [Episode file](docs/demo/every-lie.mp4) · [Café file](docs/demo/cafe.mp4)

## Try it

For a first install, run this from an existing project folder with Git access to this private repository.

```powershell
git clone https://github.com/rahulxdevv/Roblox-Video-Skill.git .agents/skills/roblox-in-this-town
```

For Antigravity, Claude Code, Codex, OpenCode and other agent locations, follow [the installation guide](INSTALL.md). Start with a writing prompt. Studio is only needed when you move into production.

> Give me three original In This Town pitches. For each one, show me the first line, what the audience sees, and the detail that changes meaning at the end. Recommend one and wait for my pick.

Or bring your own premise.

> In this town, your shadow does whatever you're too scared to do. Write a one-minute story with a funny ending. Show me the script before building anything.

## From script to screen

| Stage | What to review |
| --- | --- |
| **Story** | Read the hook and ending together. Approve the script before recording. |
| **Voice** | Choose a local voice or provide a recording. Listen for the pause before the reveal. Word timings drive captions and action. |
| **First scene** | Inspect the cast, lighting and camera at phone size. Review a short moving preview before rendering the rest. |
| **Performance** | Check who each character looks at, how hands meet props, where feet land and whether the camera can see the action. |
| **Delivery** | Watch the portrait master and phone copy. Check caption timing, blank frames and the stereo mix against the −15 LUFS target. |

## What's included

- [39 numbered story ideas](references/video_ideas.md) including the [comedy collection](references/comedy_ideas.md), [five timed breakdowns](references/story_examples.md) and [the script checklist](references/story.md).
- [Character and face guide](references/characters_and_faces.md), [world lighting](references/world_and_light.md), [camera direction](references/camera_and_shots.md) and [animation](references/animation_and_effects.md).
- [Python and Luau starter kit](starter_kit/README.md) with Studio MCP tools, portrait capture, 54 face textures, clearance checks, audio mixing and a video report.
- [Audio workflow](references/audio.md) with local narration, a music bed, 23 effects and a way to revise the soundtrack without rendering the picture again.
- [Production checklist](references/project_workflow.md) and [troubleshooting](references/troubleshooting.md).

The toolkit includes the reference town builder. Each new story needs its own script, shot plan and scene drivers. The original Studio place, private reference library, model weights and full-resolution master stay in the production workspace.

## Before rendering

Use Windows for the native capture workflow. Install Python, FFmpeg and FFprobe, connect Studio MCP, and save a named baseplate with `StarterPlayer > AvatarJointUpgrade` set to `Disabled`. Keep Studio visible during capture. [Full setup and checks](INSTALL.md)

**Studio edition by [@rahulxdevv](https://github.com/rahulxdevv)**
