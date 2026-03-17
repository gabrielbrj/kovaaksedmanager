"""
Playlist data models and local file management
"""
import json
import os
import re
import winreg
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Optional
import uuid


@dataclass
class PlaylistEntry:
    scenarioName: str
    numberOfRuns: int = 1
    isWarmup: bool = False
    completionCondition: str = "ByRuns"

    def to_dict(self) -> dict:
        return {
            "ScenarioName": self.scenarioName,
            "NumberOfRuns": self.numberOfRuns,
            "IsWarmup": self.isWarmup,
            "CompletionCondition": self.completionCondition,
        }

    @staticmethod
    def from_dict(d: dict) -> "PlaylistEntry":
        return PlaylistEntry(
            scenarioName=d.get("ScenarioName", d.get("scenarioName", "")),
            numberOfRuns=d.get("NumberOfRuns", d.get("numberOfRuns", 1)),
            isWarmup=d.get("IsWarmup", d.get("isWarmup", False)),
            completionCondition=d.get("CompletionCondition", d.get("completionCondition", "ByRuns")),
        )


@dataclass
class Playlist:
    name: str
    description: str = ""
    entries: List[PlaylistEntry] = field(default_factory=list)
    playlist_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    author: str = ""
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "PlaylistName": self.name,
            "Description": self.description,
            "PlaylistEntries": [e.to_dict() for e in self.entries],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @staticmethod
    def from_dict(d: dict, name: str = "") -> "Playlist":
        entries_raw = d.get("PlaylistEntries", d.get("playlistEntries", []))
        entries = [PlaylistEntry.from_dict(e) for e in entries_raw]
        return Playlist(
            name=d.get("PlaylistName", d.get("playlistName", name)),
            description=d.get("Description", d.get("description", "")),
            entries=entries,
        )

    @staticmethod
    def from_json(text: str, fallback_name: str = "Playlist") -> "Playlist":
        d = json.loads(text)
        return Playlist.from_dict(d, name=fallback_name)

    @property
    def scenario_count(self) -> int:
        return len(self.entries)


def _safe_filename(name: str) -> str:
    safe = re.sub(r'[<>:"/\\|?*]', "_", name)
    return safe.strip() or "playlist"


class KovaaksPathFinder:
    """Detects KovaaKs installation via Steam registry and common paths."""

    STEAM_REG_KEYS = [
        r"SOFTWARE\WOW6432Node\Valve\Steam",
        r"SOFTWARE\Valve\Steam",
    ]
    RELATIVE_PATH = r"steamapps\common\FPSAimTrainer\FPSAimTrainer\Saved\SaveGames\Playlists"

    @staticmethod
    def find_steam_path() -> Optional[Path]:
        for key_path in KovaaksPathFinder.STEAM_REG_KEYS:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
                value, _ = winreg.QueryValueEx(key, "InstallPath")
                winreg.CloseKey(key)
                p = Path(value)
                if p.exists():
                    return p
            except Exception:
                pass
        # Fallback: common Steam locations
        common = [
            Path(r"C:\Program Files (x86)\Steam"),
            Path(r"C:\Program Files\Steam"),
            Path(os.path.expanduser(r"~\Steam")),
        ]
        for p in common:
            if p.exists():
                return p
        return None

    @staticmethod
    def find_playlists_dir() -> Optional[Path]:
        steam = KovaaksPathFinder.find_steam_path()
        if steam:
            playlists = steam / KovaaksPathFinder.RELATIVE_PATH
            if playlists.exists():
                return playlists
        # Try additional Steam library folders
        if steam:
            vdf_path = steam / "steamapps" / "libraryfolders.vdf"
            if vdf_path.exists():
                try:
                    text = vdf_path.read_text(encoding="utf-8", errors="ignore")
                    paths = re.findall(r'"path"\s+"([^"]+)"', text)
                    for p in paths:
                        candidate = Path(p) / KovaaksPathFinder.RELATIVE_PATH.replace(
                            "steamapps\\", ""
                        )
                        # try full relative from library root
                        candidate2 = Path(p) / KovaaksPathFinder.RELATIVE_PATH
                        if candidate2.exists():
                            return candidate2
                except Exception:
                    pass
        return None

    @staticmethod
    def get_all_steam_libraries(steam_path: Path) -> List[Path]:
        libraries = [steam_path / "steamapps"]
        vdf = steam_path / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            try:
                text = vdf.read_text(encoding="utf-8", errors="ignore")
                extra = re.findall(r'"path"\s+"([^"]+)"', text)
                for e in extra:
                    lib = Path(e) / "steamapps"
                    if lib.exists():
                        libraries.append(lib)
            except Exception:
                pass
        return libraries


class PlaylistManager:
    def __init__(self, playlists_dir: Optional[Path] = None):
        self.playlists_dir: Optional[Path] = playlists_dir

    def load_local_playlists(self) -> List[Playlist]:
        if not self.playlists_dir or not self.playlists_dir.exists():
            return []
        playlists = []
        for f in sorted(self.playlists_dir.glob("*.json")):
            try:
                text = f.read_text(encoding="utf-8")
                p = Playlist.from_json(text, fallback_name=f.stem)
                if not p.name:
                    p.name = f.stem
                playlists.append(p)
            except Exception:
                pass
        return playlists

    def save_playlist(self, playlist: Playlist) -> Path:
        if not self.playlists_dir:
            raise ValueError("Diretório de playlists não configurado.")
        self.playlists_dir.mkdir(parents=True, exist_ok=True)
        filename = _safe_filename(playlist.name) + ".json"
        path = self.playlists_dir / filename
        path.write_text(playlist.to_json(), encoding="utf-8")
        return path

    def delete_playlist(self, playlist: Playlist) -> bool:
        if not self.playlists_dir:
            return False
        filename = _safe_filename(playlist.name) + ".json"
        path = self.playlists_dir / filename
        if path.exists():
            path.unlink()
            return True
        return False

    def import_from_api_data(self, api_data: dict) -> Playlist:
        """Convert API playlist response to local Playlist object."""
        name = api_data.get("playlistName", api_data.get("name", "Playlist Importada"))
        description = api_data.get("description", "")
        scenarios = api_data.get("scenarios", api_data.get("playlistScenarios", []))
        entries = []
        for s in scenarios:
            scenario_name = s.get("scenarioName", s.get("name", ""))
            if scenario_name:
                entries.append(PlaylistEntry(
                    scenarioName=scenario_name,
                    numberOfRuns=s.get("runs", s.get("numberOfRuns", 1)),
                ))
        return Playlist(name=name, description=description, entries=entries)
