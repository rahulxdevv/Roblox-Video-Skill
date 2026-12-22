"""Minimal JSON-RPC client for Roblox Studio's built-in StudioMCP.exe.

Always selects the Studio instance by place name (never blindly grabs index 0),
captures screenshots to disk, and restores CameraType + EditQualityLevel on exit.
"""
from __future__ import annotations

import base64
import glob
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def find_studio_mcp() -> str:
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Versions")
    candidates = glob.glob(os.path.join(base, "version-*", "StudioMCP.exe"))
    if not candidates:
        raise FileNotFoundError(f"StudioMCP.exe not found under {base}")
    # Prefer the version folder that actually contains RobloxStudioBeta.exe
    with_beta = [
        c for c in candidates if os.path.exists(os.path.join(os.path.dirname(c), "RobloxStudioBeta.exe"))
    ]
    pool = with_beta if with_beta else candidates
    pool.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return pool[0]


def find_studio_textures_dir() -> Path:
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Versions")
    candidates = glob.glob(os.path.join(base, "version-*", "RobloxStudioBeta.exe"))
    if not candidates:
        raise FileNotFoundError(f"RobloxStudioBeta.exe not found under {base}")
    candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    tex_dir = Path(os.path.dirname(candidates[0])) / "content" / "textures"
    if not tex_dir.exists():
        raise FileNotFoundError(f"Textures folder not found: {tex_dir}")
    return tex_dir


class StudioClient:
    def __init__(self, place_name: str | None = None, mcp_path: str | None = None):
        self.mcp_path = mcp_path or find_studio_mcp()
        self.place_name = place_name
        self.studio_id: str | None = None
        self._next_id = 1
        self._cap_id = 1
        self.proc: subprocess.Popen[str] | None = None

    def __enter__(self) -> "StudioClient":
        self.connect()
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def connect(self) -> None:
        self.proc = subprocess.Popen(
            [self.mcp_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            # Never block the MCP child on an unread diagnostic pipe during renders.
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "itt-toolkit", "version": "1.0"},
            },
        )
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        try:
            self.studio_id = self._pick_studio()
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.close()
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()
        self.proc = None

    def _send(self, msg: dict[str, Any]) -> None:
        assert self.proc and self.proc.stdin
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert self.proc and self.proc.stdout
        req_id = self._next_id
        self._next_id += 1
        self._send({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})
        while True:
            line = self.proc.stdout.readline()
            if not line:
                err = self.proc.stderr.read() if self.proc.stderr else ""
                raise RuntimeError(f"StudioMCP closed unexpectedly: {err}")
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("id") == req_id:
                if "error" in obj:
                    raise RuntimeError(f"MCP error: {obj['error']}")
                return obj.get("result", {})

    def _call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        res = self._rpc("tools/call", {"name": name, "arguments": arguments})
        if res.get("isError"):
            text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
            raise RuntimeError(f"Tool {name} failed: {text}")
        return res

    def list_studios(self) -> list[dict[str, Any]]:
        res = self._call_tool("list_roblox_studios", {})
        for item in res.get("content", []):
            if item.get("type") == "text":
                data = json.loads(item["text"])
                return data.get("studios", [])
        return []

    def _pick_studio(self) -> str:
        studios = self.list_studios()
        # A fresh StudioMCP process can reply before Studio finishes registering.
        for delay in (0.25, 0.5, 1, 1.5):
            if any(s.get("mode") in ("Edit", "Play") and
                   (not self.place_name or (s.get("name") or "").lower() == self.place_name.lower())
                   for s in studios):
                break
            time.sleep(delay)
            studios = self.list_studios()
        open_studios = [s for s in studios if s.get("mode") in ("Edit", "Play")]
        if self.place_name:
            for s in open_studios:
                if (s.get("name") or "").lower() == self.place_name.lower():
                    return s["id"]
            names = [s.get("name") for s in open_studios]
            raise RuntimeError(f"Studio place '{self.place_name}' not found. Open places: {names}")
        if len(open_studios) == 1:
            return open_studios[0]["id"]
        if not open_studios:
            raise RuntimeError(f"No open Roblox Studio place found. Raw: {studios}")
        raise RuntimeError(
            f"Multiple Studio places open {[s.get('name') for s in open_studios]}; pass --place <name>."
        )

    def luau(self, code: str, timeout: int = 120) -> str:
        assert self.studio_id
        res = self._call_tool(
            "execute_luau",
            {
                "studio_id": self.studio_id,
                "datamodel_type": "Edit",
                "code": code,
                "timeout": timeout,
            },
        )
        texts = [c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"]
        return "\n".join(texts)

    def capture(
        self,
        out_path: str | Path,
        cam_pos: list[float] | None = None,
        look_at: list[float] | None = None,
        retries: int = 5,
    ) -> Path:
        assert self.studio_id
        cap_id = f"ITT_{self._cap_id}"
        self._cap_id += 1
        args: dict[str, Any] = {
            "studio_id": self.studio_id,
            "datamodel_type": "Edit",
            "capture_id": cap_id,
        }
        if cam_pos is not None:
            args["camera_position"] = cam_pos
        if look_at is not None:
            args["look_at_position"] = look_at
        last_err: Exception | None = None
        for attempt in range(retries):
            try:
                res = self._call_tool("screen_capture", args)
                for item in res.get("content", []):
                    if item.get("type") == "image" and item.get("data"):
                        out = Path(out_path)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(base64.b64decode(item["data"]))
                        return out
                    if item.get("type") == "text":
                        t = item.get("text", "")
                        if t.startswith("data:image/"):
                            b64 = t.split(",", 1)[1]
                            out = Path(out_path)
                            out.parent.mkdir(parents=True, exist_ok=True)
                            out.write_bytes(base64.b64decode(b64))
                            return out
                raise RuntimeError(f"screen_capture returned no image: {str(res)[:300]}")
            except Exception as e:
                last_err = e
                time.sleep(0.4 * (attempt + 1))
        raise RuntimeError(f"screen_capture failed after {retries} retries: {last_err}")

    def restore_camera(self) -> None:
        try:
            self.luau(
                "workspace.CurrentCamera.CameraType = Enum.CameraType.Fixed; "
                "settings().Rendering.EditQualityLevel = Enum.QualityLevel.Automatic"
            )
        except Exception:
            pass


if __name__ == "__main__":
    place = sys.argv[1] if len(sys.argv) > 1 else None
    with StudioClient(place) as sc:
        print("Connected to:", sc.studio_id)
        print("Studios:", sc.list_studios())
        print("Luau test:", sc.luau("return game.Name .. ' | ' .. tostring(1+1)"))
