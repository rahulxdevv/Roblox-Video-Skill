"""Load Luau modules into Roblox Studio and run build_town() in one command.

Usage:
    python load_studio.py [--place Place2]
"""
from __future__ import annotations

import argparse
import json
from shutil import copy2
from pathlib import Path
from studio_client import StudioClient, find_studio_textures_dir

LUAU_DIR = Path(__file__).resolve().parent / "luau"

KITS = {"Kit_Fountain": "9343249489", "Kit_Piano": "9577572221",
        "Kit_LampBench": "18907927816"}


def restore_kits(sc: StudioClient) -> None:
    """Restore the required set pieces in Edit mode, outside Workspace."""
    sc.luau("""
        local ss = game:GetService("ServerStorage")
        local folder = ss:FindFirstChild("ITT_Kits") or Instance.new("Folder")
        assert(folder:IsA("Folder"), "Unexpected ITT_Kits instance")
        folder.Name, folder.Parent = "ITT_Kits", ss
    """)
    for name, asset in KITS.items():
        path = f"game.ServerStorage.ITT_Kits.{name}"
        if "missing" in sc.luau(f'return game.ServerStorage.ITT_Kits:FindFirstChild("{name}") and "found" or "missing"'):
            print("Restoring", name)
            sc._call_tool("insert_asset", dict(assetId=asset, assetName=name, assetType="Model",
                          datamodel_type="Edit", parentPath="game.ServerStorage.ITT_Kits",
                          studio_id=sc.studio_id))
        sc.luau(f"""
            local kit = {path}
            assert(kit:IsA("Model"), "Unexpected kit type")
            _G.ITT_Core.sanitizeModel(kit)
            assert(kit:FindFirstChildWhichIsA("BasePart", true), "Empty kit")
            assert(not kit:FindFirstChildWhichIsA("LuaSourceContainer", true), "Unsafe kit")
        """)


def load_all(place: str | None = None, rebuild: bool = True, story_lua: Path | None = None,
             faces: Path | None = None, continuation: Path | None = None) -> None:
    if story_lua and not story_lua.is_file():
        raise FileNotFoundError(story_lua)
    with StudioClient(place) as sc:
        current = next(s for s in sc.list_studios() if s["id"] == sc.studio_id)
        if current["mode"] != "Edit":
            raise RuntimeError("Stop Play before loading the scene.")
        for fn in ("itt_core.lua", "story_props.lua", "build_town.lua"):
            if fn == "build_town.lua":
                restore_kits(sc)
            code = (LUAU_DIR / fn).read_text(encoding="utf-8")
            print(f"Loading {fn} ({len(code)} bytes)...")
            sc.luau(code, timeout=180)
        if rebuild:
            print("Building world + cast + FX...")
            res = sc.luau("return _G.ITT_BuildTown()", timeout=240)
            print("  ->", res)
        if story_lua and story_lua.exists():
            if faces:
                data=json.loads(faces.read_text(encoding="utf8"))
                dest=find_studio_textures_dir()/"itt_faces"
                dest.mkdir(exist_ok=True)
                for name in data["pages"]:
                    if Path(name).name!=name or not name.startswith("speech_") or not name.endswith(".png"):
                        raise ValueError(name)
                    copy2(faces.parent/"face_track"/name,dest/name)
                sc.luau('''local track=game.HttpService:JSONDecode([==['''+json.dumps(data)+''']==])
                    local assets={}
                    for _,name in ipairs(track.pages) do
                        table.insert(assets,"rbxasset://textures/itt_faces/"..name)
                    end
                    game.ContentProvider:PreloadAsync(assets)
                    _G.ITT_Speech=track''')
            else:
                sc.luau("_G.ITT_Speech=nil")
            print(f"Loading story driver {story_lua.name}...")
            res = sc.luau(story_lua.read_text(encoding="utf-8"), timeout=180)
            print("  ->", res)
            if continuation:
                print(sc.luau(continuation.read_text(encoding="utf-8"), timeout=180))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--place", default=None)
    ap.add_argument("--no-rebuild", action="store_true")
    ap.add_argument("--story", default=None)
    ap.add_argument("--faces", type=Path)
    ap.add_argument("--continuation", type=Path)
    args = ap.parse_args()
    load_all(args.place, rebuild=not args.no_rebuild, story_lua=Path(args.story) if args.story else None,
             faces=args.faces, continuation=args.continuation)
