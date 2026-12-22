# Install Roblox Video Skill

Use the folder name `roblox-in-this-town` so the installation matches the name in [SKILL.md](SKILL.md). The repository is private. Use a GitHub account with access and keep credentials in your Git credential manager.

## 1. Choose one location

Run the command for your agent in PowerShell. For a project install, start in the project root. Leave existing customized skill folders intact. If the destination already exists, see [Updates](#updates).

```powershell
# Project install for agents reading .agents/skills
git clone https://github.com/rahulxdevv/Roblox-Video-Skill.git .agents/skills/roblox-in-this-town
```

For a personal installation, set the repository once and run **one** of the clone commands.

```powershell
$repo = "https://github.com/rahulxdevv/Roblox-Video-Skill.git"

# Google Antigravity
git clone $repo "$HOME/.gemini/config/skills/roblox-in-this-town"

# Claude Code
git clone $repo "$HOME/.claude/skills/roblox-in-this-town"

# Codex
git clone $repo "$HOME/.agents/skills/roblox-in-this-town"

# OpenCode
git clone $repo "$HOME/.config/opencode/skills/roblox-in-this-town"
```

For an offline install, extract the private ZIP and copy its inner `roblox-in-this-town` folder to the location above. Avoid a second nested folder. Reload the agent and ask it to read the installed `SKILL.md`.

For other agents, keep the folder in your project and refer to its `SKILL.md` in your existing project instructions. [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) and [GEMINI.md](GEMINI.md) provide examples. Preserve any local instructions. You can work on ideas and scripts before setting up Studio.

## 2. Prepare the Windows capture machine

The native viewport code uses Windows APIs. The reference production used Python 3.12. The following commands run from the installed skill folder with the Python environment you intend to use for production.

```powershell
python --version
python -m pip install -r starter_kit/toolkit/requirements.txt
ffmpeg -version
ffprobe -version
python -c "import PIL, numpy, scipy, soundfile, kokoro_onnx, faster_whisper, win32gui, pyloudnorm, parselmouth"
```

- Open a saved baseplate in Roblox Studio. Set `StarterPlayer > AvatarJointUpgrade` to `Disabled` for the classic rigs.
- Enable Studio MCP and have the agent confirm the intended open place by name. See the [Studio MCP guide](https://create.roblox.com/docs/studio/mcp).
- Keep Studio visible during capture. Use one capture job at a time.
- Local voice and alignment models download on first use. The package includes music, effects and face art. The [sound guide](references/audio.md) explains the cue sheet, processing and final checks. For optional ElevenLabs narration, use the environment variable `ELEVENLABS_API_KEY` and keep it out of the project.

## 3. Start a story

> Read the In This Town skill and give me three original short ideas. Include the opening line, the clue and the ending. Wait for me to choose.

After script approval, reuse the project's `TOOLS.md` and working toolkit. On a fresh project, start from the [starter kit](starter_kit/README.md). The agent adapts the scene builder, writes the episode drivers and creates the project command sheet. Run a short test before the first full capture. Compare it with the [demo gallery](README.md#watch-the-demos).

## Updates

For a Git installation, check the remote and working tree from the installed folder. If it tracks this repository and has no local edits, run `git pull --ff-only`. Keep customized copies separate and review changes before merging. For a ZIP installation, extract the new version alongside your current one and compare your changes first.

Keep this edition private. The original reference footage, place files, model weights, dry voice tracks and user projects stay outside this package.
