"""
KovaaKs local playlist manager + detecção Steam
"""

import os, json, glob, re
from pathlib import Path
from typing import Optional, List, Dict, Tuple

KOVAAKS_RELATIVE = r"steamapps\common\FPSAimTrainer\FPSAimTrainer\Saved\SaveGames\Playlists"


def find_steam_path() -> Optional[str]:
    try:
        import winreg
        for key_path in [
            r"SOFTWARE\WOW6432Node\Valve\Steam",
            r"SOFTWARE\Valve\Steam",
        ]:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
                path, _ = winreg.QueryValueEx(key, "InstallPath")
                winreg.CloseKey(key)
                if path: return path
            except Exception:
                pass
    except ImportError:
        pass
    for p in [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam", r"D:\Steam", r"E:\Steam"]:
        if os.path.exists(p):
            return p
    return None


def find_steam_libraries(steam_path: str) -> List[str]:
    libraries = [steam_path]
    vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
    if not os.path.exists(vdf_path):
        return libraries
    try:
        with open(vdf_path, "r", encoding="utf-8") as f:
            content = f.read()
        paths = re.findall(r'"path"\s+"([^"]+)"', content)
        for p in paths:
            p = p.replace("\\\\", "\\")
            if os.path.exists(p) and p not in libraries:
                libraries.append(p)
    except Exception:
        pass
    return libraries


def auto_detect_kovaaks_playlist_dir() -> Optional[str]:
    steam_path = find_steam_path()
    if not steam_path:
        return None
    for lib in find_steam_libraries(steam_path):
        candidate = os.path.join(lib, KOVAAKS_RELATIVE)
        if os.path.exists(candidate):
            return candidate
    return None


def find_or_create_playlist_dir(custom_path: Optional[str] = None) -> Tuple[Optional[str], str]:
    if custom_path and os.path.exists(custom_path):
        return custom_path, "Pasta configurada manualmente."
    detected = auto_detect_kovaaks_playlist_dir()
    if detected:
        return detected, "KovaaKs detectado automaticamente."
    return None, "KovaaKs não encontrado. Configure a pasta manualmente."


def load_local_playlists(playlist_dir: str) -> List[Dict]:
    playlists = []
    if not playlist_dir or not os.path.exists(playlist_dir):
        return playlists
    for filepath in glob.glob(os.path.join(playlist_dir, "*.json")):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["_filepath"] = filepath
            data["_filename"] = os.path.basename(filepath)
            playlists.append(data)
        except Exception as e:
            playlists.append({
                "_filepath": filepath,
                "_filename": os.path.basename(filepath),
                "_error": str(e),
                "playlistName": os.path.basename(filepath).replace(".json", ""),
            })
    return playlists


def save_playlist(playlist_dir: str, playlist: Dict, filename: Optional[str] = None) -> str:
    os.makedirs(playlist_dir, exist_ok=True)
    name = filename or sanitize_filename(
        playlist.get("playlistName") or playlist.get("name", "nova_playlist")
    )
    if not name.endswith(".json"):
        name += ".json"
    # Se filename já é um path completo, usa direto
    if os.path.dirname(name):
        filepath = name
    else:
        filepath = os.path.join(playlist_dir, name)
    save_data = {k: v for k, v in playlist.items() if not k.startswith("_")}
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=2, ensure_ascii=False)
    return filepath


def delete_playlist(filepath: str) -> bool:
    try:
        os.remove(filepath)
        return True
    except Exception:
        return False


def create_empty_playlist(name: str) -> Dict:
    return {
        "playlistName": name,
        "description": "",
        "scenarios": [],
        "tags": [],
    }


def sanitize_filename(name: str) -> str:
    for ch in r'\/:*?"<>|':
        name = name.replace(ch, "_")
    return name.strip()


def build_playlist_from_api(api_data: Dict) -> Dict:
    """
    Converte dados da API do KovaaKs para o formato de arquivo local.
    A API retorna cenários em 'scenarioList', não 'scenarios'.
    """
    raw_scenarios = (
        api_data.get("scenarioList")      # campo real da API
        or api_data.get("scenarios")       # fallback
        or []
    )

    scenarios = []
    for s in raw_scenarios:
        # scenarioList tem: scenarioName, aimType, playCount, author, etc.
        name = (
            s.get("scenarioName")
            or s.get("name")
            or s.get("scenario_name")
            or ""
        )
        if name:
            scenarios.append({
                "scenarioName": name,
                "scenarioWeight": s.get("weight", 1),
                "completionsBeforeAdvancing": s.get("playCount") or s.get("completions") or 1,
            })

    tags = api_data.get("tags") or []
    # aimType pode ser string separada por vírgula
    aim_type = api_data.get("aimType", "")
    if aim_type and not tags:
        tags = [t.strip() for t in aim_type.split(",") if t.strip()]

    return {
        "playlistName": api_data.get("playlistName") or api_data.get("name", "Playlist"),
        "description":  api_data.get("description", ""),
        "scenarios":    scenarios,
        "tags":         tags,
    }
