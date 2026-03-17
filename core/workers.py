"""
Qt Worker threads to run API calls without freezing the UI
"""
from PyQt6.QtCore import QThread, pyqtSignal
from api.client import KovaaksClient, KovaaksAPIError


class LoginWorker(QThread):
    success = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, client: KovaaksClient, email: str, password: str):
        super().__init__()
        self.client = client
        self.email = email
        self.password = password

    def run(self):
        try:
            data = self.client.login(self.email, self.password)
            self.success.emit(data)
        except KovaaksAPIError as e:
            self.error.emit(str(e))
        except Exception as e:
            self.error.emit(f"Erro inesperado: {e}")


class SearchPlaylistsWorker(QThread):
    success = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, client: KovaaksClient, query: str, page: int = 0):
        super().__init__()
        self.client = client
        self.query = query
        self.page = page

    def run(self):
        try:
            data = self.client.get_playlists(search=self.query, page=self.page, max_results=20)
            self.success.emit(data)
        except KovaaksAPIError as e:
            self.error.emit(str(e))
        except Exception as e:
            self.error.emit(f"Erro: {e}")


class SearchScenariosWorker(QThread):
    success = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, client: KovaaksClient, query: str, page: int = 0):
        super().__init__()
        self.client = client
        self.query = query
        self.page = page

    def run(self):
        try:
            data = self.client.get_scenarios(search=self.query, page=self.page, max_results=30)
            self.success.emit(data)
        except KovaaksAPIError as e:
            self.error.emit(str(e))
        except Exception as e:
            self.error.emit(f"Erro: {e}")


class GetPlaylistDetailWorker(QThread):
    success = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, client: KovaaksClient, playlist_id: str):
        super().__init__()
        self.client = client
        self.playlist_id = playlist_id

    def run(self):
        try:
            data = self.client.get_playlist_detail(self.playlist_id)
            self.success.emit(data)
        except KovaaksAPIError as e:
            self.error.emit(str(e))
        except Exception as e:
            self.error.emit(f"Erro: {e}")
