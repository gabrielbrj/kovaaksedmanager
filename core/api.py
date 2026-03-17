"""
KovaaKs API Client - v3 (endpoints corretos)
Backend: https://kovaaks.com/webapp-backend
Firebase: AIzaSyDR9Tx0RbLtMLX5_SZtW8tVTgE1OQbb11E
"""

import requests
from typing import Optional, Dict

BASE_URL    = "https://kovaaks.com"
API_URL     = f"{BASE_URL}/webapp-backend"   # endpoint real descoberto no bundle JS
AUTH_URL    = "https://auth.kovaaks.com"

FIREBASE_API_KEY = "AIzaSyDR9Tx0RbLtMLX5_SZtW8tVTgE1OQbb11E"

BROWSER_HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
    "Origin": BASE_URL,
    "Referer": BASE_URL + "/",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
}


class KovaaksAPIError(Exception):
    def __init__(self, message: str, status_code: int = 0):
        super().__init__(message)
        self.status_code = status_code


class KovaaksAPI:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(BROWSER_HEADERS)
        self.session.headers["Content-Type"] = "application/json"
        self.auth_token: Optional[str] = None
        self.firebase_token: Optional[str] = None
        self.user_profile: Optional[Dict] = None

    def _set_auth(self, token: str):
        self.auth_token = token
        self.session.headers["Authorization"] = f"Bearer {token}"

    def _clear_auth(self):
        self.auth_token = None
        self.firebase_token = None
        self.session.headers.pop("Authorization", None)

    def login(self, email: str, password: str) -> Dict:
        """Login via Firebase Auth + troca de token com backend KovaaKs."""

        # ── 1. Firebase Auth ───────────────────────────────────────────────
        firebase_url = (
            f"https://identitytoolkit.googleapis.com/v1/accounts"
            f":signInWithPassword?key={FIREBASE_API_KEY}"
        )
        try:
            fb_resp = requests.post(
                firebase_url,
                json={"email": email, "password": password, "returnSecureToken": True},
                timeout=15,
            )
        except requests.RequestException as e:
            raise KovaaksAPIError(f"Erro de conexão: {e}")

        if fb_resp.status_code != 200:
            try:
                err_msg = fb_resp.json().get("error", {}).get("message", "")
            except Exception:
                err_msg = ""
            if "INVALID_PASSWORD" in err_msg or "INVALID_LOGIN_CREDENTIALS" in err_msg or "EMAIL_NOT_FOUND" in err_msg:
                raise KovaaksAPIError("Email ou senha incorretos.", 401)
            if "TOO_MANY_ATTEMPTS" in err_msg:
                raise KovaaksAPIError("Muitas tentativas. Aguarde e tente novamente.", 429)
            raise KovaaksAPIError(
                f"Erro de autenticação ({fb_resp.status_code}): {err_msg or 'tente novamente'}",
                fb_resp.status_code,
            )

        fb_data = fb_resp.json()
        id_token = fb_data.get("idToken", "")
        if not id_token:
            raise KovaaksAPIError("Firebase não retornou token de acesso.")

        self.firebase_token = id_token

        # ── 2. Troca token com backend KovaaKs ─────────────────────────────
        kovaaks_jwt = None
        profile = {}

        for url, payload in [
            (f"{API_URL}/user/login",        {"firebaseToken": id_token}),
            (f"{API_URL}/user/login",        {"idToken": id_token}),
            (f"{BASE_URL}/auth/login",       {"firebaseToken": id_token}),
            (f"{AUTH_URL}/user/login",       {"firebaseToken": id_token}),
        ]:
            try:
                r = self.session.post(url, json=payload, timeout=15)
                if r.status_code == 200 and "json" in r.headers.get("Content-Type", ""):
                    data = r.json()
                    kovaaks_jwt = (
                        data.get("auth", {}).get("jwt")
                        or data.get("jwt")
                        or data.get("token")
                        or data.get("accessToken")
                    )
                    profile = data.get("profile") or data.get("user") or {}
                    if kovaaks_jwt:
                        break
            except Exception:
                continue

        # Usa Firebase token se backend não respondeu com JWT
        if not kovaaks_jwt:
            kovaaks_jwt = id_token

        self._set_auth(kovaaks_jwt)

        # ── 3. Busca perfil ────────────────────────────────────────────────
        if not profile:
            for prof_url in [
                f"{API_URL}/user/profile",
                f"{API_URL}/profile",
            ]:
                try:
                    r = self.session.get(prof_url, timeout=10)
                    if r.status_code == 200 and "json" in r.headers.get("Content-Type", ""):
                        profile = r.json()
                        break
                except Exception:
                    continue

        # Fallback com dados do Firebase
        if not profile or not isinstance(profile, dict) or len(profile) < 2:
            profile = {
                "webapp": {
                    "username": fb_data.get("displayName") or email.split("@")[0]
                },
                "email": email,
            }

        self.user_profile = profile
        return {"success": True, "profile": profile}

    def logout(self):
        self.user_profile = None
        self._clear_auth()

    def is_logged_in(self) -> bool:
        return self.auth_token is not None

    def search_playlists(self, query: str = "", page: int = 0, max_results: int = 20) -> Dict:
        """Busca playlists no backend KovaaKs."""
        params = {"page": page, "max": max_results}
        if query:
            params["search"] = query.lower()

        try:
            resp = self.session.get(
                f"{API_URL}/playlist/playlists",
                params=params,
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                # Normaliza para o formato esperado pela UI
                return {
                    "playlists": data.get("data", data if isinstance(data, list) else []),
                    "total": data.get("total", 0),
                    "page": data.get("page", page),
                }
        except Exception as e:
            raise KovaaksAPIError(f"Erro ao buscar playlists: {e}")

        raise KovaaksAPIError("Não foi possível buscar playlists.")

    def get_trending_playlists(self, page: int = 0, max_results: int = 20) -> Dict:
        """Retorna playlists em trending."""
        try:
            resp = self.session.get(
                f"{API_URL}/playlist/trending",
                params={"page": page, "max": max_results},
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                items = data if isinstance(data, list) else data.get("data", [])
                return {"playlists": items, "total": len(items)}
        except Exception as e:
            raise KovaaksAPIError(f"Erro ao buscar trending: {e}")
        raise KovaaksAPIError("Não foi possível buscar playlists trending.")

    def get_playlist_details(self, playlist_id: str) -> Dict:
        resp = self.session.get(
            f"{API_URL}/playlist",
            params={"playlistId": playlist_id},
            timeout=10,
        )
        if resp.status_code == 200:
            return resp.json()
        raise KovaaksAPIError(f"Playlist não encontrada: {resp.status_code}", resp.status_code)

    def search_scenarios(self, query: str, page: int = 0, max_results: int = 20) -> Dict:
        params = {"page": page, "max": max_results}
        if query:
            params["search"] = query
        resp = self.session.get(f"{API_URL}/scenario/all", params=params, timeout=10)
        if resp.status_code == 200:
            return resp.json()
        raise KovaaksAPIError(f"Erro ao buscar cenários: {resp.status_code}", resp.status_code)
