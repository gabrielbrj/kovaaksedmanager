"""
KovaaKs API Client
Wraps the unofficial KovaaKs REST API at kovaaks.com
"""
import requests
import json
from typing import Optional


BASE_URL = "https://kovaaks.com"

class KovaaksAPIError(Exception):
    pass


class KovaaksClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "KovaaksPlaylistManager/1.0",
        })
        self.jwt_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.user_profile: Optional[dict] = None

    def _auth_headers(self) -> dict:
        if self.jwt_token:
            return {"Authorization": f"Bearer {self.jwt_token}"}
        return {}

    def login(self, email: str, password: str) -> dict:
        url = f"{BASE_URL}/api/auth/login"
        payload = {"email": email, "password": password}
        try:
            resp = self.session.post(url, json=payload, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            auth = data.get("auth", {})
            self.jwt_token = auth.get("jwt") or auth.get("firebaseJWT")
            self.refresh_token = auth.get("refreshToken")
            self.user_profile = data.get("profile")
            return data
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 401:
                raise KovaaksAPIError("Email ou senha incorretos.")
            raise KovaaksAPIError(f"Erro de login: {e}")
        except requests.exceptions.ConnectionError:
            raise KovaaksAPIError("Sem conexão com o servidor KovaaKs.")
        except Exception as e:
            raise KovaaksAPIError(f"Erro inesperado: {e}")

    def logout(self):
        self.jwt_token = None
        self.refresh_token = None
        self.user_profile = None

    def is_logged_in(self) -> bool:
        return self.jwt_token is not None

    def get_playlists(self, search: str = "", page: int = 0, max_results: int = 20) -> dict:
        url = f"{BASE_URL}/api/playlist/search"
        params = {"page": page, "max": max_results}
        if search:
            params["search"] = search
        try:
            resp = self.session.get(url, params=params, headers=self._auth_headers(), timeout=15)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            raise KovaaksAPIError("Sem conexão com o servidor KovaaKs.")
        except Exception as e:
            raise KovaaksAPIError(f"Erro ao buscar playlists: {e}")

    def get_playlist_detail(self, playlist_id: str) -> dict:
        url = f"{BASE_URL}/api/playlist/{playlist_id}"
        try:
            resp = self.session.get(url, headers=self._auth_headers(), timeout=15)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            raise KovaaksAPIError(f"Erro ao buscar detalhes da playlist: {e}")

    def get_scenarios(self, search: str = "", page: int = 0, max_results: int = 30) -> dict:
        url = f"{BASE_URL}/api/scenario/search"
        params = {"page": page, "max": max_results}
        if search:
            params["search"] = search
        try:
            resp = self.session.get(url, params=params, headers=self._auth_headers(), timeout=15)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            raise KovaaksAPIError("Sem conexão com o servidor KovaaKs.")
        except Exception as e:
            raise KovaaksAPIError(f"Erro ao buscar cenários: {e}")

    def get_user_profile(self) -> dict:
        if not self.is_logged_in():
            raise KovaaksAPIError("Não autenticado.")
        url = f"{BASE_URL}/api/user/profile"
        try:
            resp = self.session.get(url, headers=self._auth_headers(), timeout=15)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            raise KovaaksAPIError(f"Erro ao buscar perfil: {e}")
