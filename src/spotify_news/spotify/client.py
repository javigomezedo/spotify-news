from __future__ import annotations

import base64
import time
from typing import Any, Dict, List, Optional

import backoff
import httpx

from ..config import get_settings


class SpotifyClient:
    """Minimal Spotify Web API client (Client Credentials flow)."""

    def __init__(self, *, timeout: float = 15.0):
        self.settings = get_settings()
        self._http = httpx.Client(timeout=timeout)
        self._token: Optional[str] = None
        self._token_expiry: float = 0.0

    def _basic_auth(self) -> str:
        raw = f"{self.settings.SPOTIFY_CLIENT_ID}:{self.settings.SPOTIFY_CLIENT_SECRET}".encode()
        return base64.b64encode(raw).decode()

    def _ensure_token(self) -> None:
        now = time.time()
        if self._token and now < self._token_expiry - 30:
            return
        resp = self._http.post(
            "https://accounts.spotify.com/api/token",
            data={"grant_type": "client_credentials"},
            headers={"Authorization": f"Basic {self._basic_auth()}"},
        )
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_expiry = now + int(data.get("expires_in", 3600))

    def _auth_headers(self) -> Dict[str, str]:
        self._ensure_token()
        assert self._token
        return {"Authorization": f"Bearer {self._token}"}

    @backoff.on_exception(backoff.expo, (httpx.HTTPStatusError, httpx.TransportError), max_time=60)
    def _get(self, url: str, params: Optional[Dict[str, Any]] = None) -> httpx.Response:
        headers = self._auth_headers()
        resp = self._http.get(url, params=params or {}, headers=headers)
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", "1"))
            time.sleep(retry_after)
            raise httpx.HTTPStatusError("Rate limited", request=resp.request, response=resp)
        resp.raise_for_status()
        return resp

    @backoff.on_exception(backoff.expo, (httpx.HTTPStatusError, httpx.TransportError), max_time=60)
    def _paginate(self, url: str, params: Dict[str, Any]):
        limit = params.get("limit", 50)
        offset = params.get("offset", 0)
        while True:
            page_params = dict(params)
            page_params.update({"limit": limit, "offset": offset})
            resp = self._get(url, page_params)
            data = resp.json()
            yield data
            total = data.get("total")
            items = data.get("items", [])
            if total is None or len(items) == 0:
                break
            offset += limit
            if offset >= total:
                break

    def search_artist(self, name: str, *, market: Optional[str] = None) -> Optional[Dict[str, Any]]:
        params = {"q": name, "type": "artist", "limit": 1}
        if market:
            params["market"] = market
        resp = self._get("https://api.spotify.com/v1/search", params)
        data = resp.json()
        items = data.get("artists", {}).get("items", [])
        return items[0] if items else None

    def get_artist(self, artist_id: str) -> Dict[str, Any]:
        return self._get(f"https://api.spotify.com/v1/artists/{artist_id}").json()

    def get_artist_albums(
        self,
        artist_id: str,
        *,
        include_groups: str = "album,single,appears_on,compilation",
        market: Optional[str] = None,
        limit: int = 50,
        max_pages: int = 5,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"include_groups": include_groups, "limit": limit}
        if market:
            params["market"] = market
        albums: List[Dict[str, Any]] = []
        pages = 0
        for page in self._paginate(f"https://api.spotify.com/v1/artists/{artist_id}/albums", params):
            albums.extend(page.get("items", []))
            pages += 1
            if pages >= max_pages:
                break
        return albums

    def get_album(self, album_id: str) -> Dict[str, Any]:
        return self._get(f"https://api.spotify.com/v1/albums/{album_id}").json()

    def get_album_tracks(self, album_id: str, *, market: Optional[str] = None) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"limit": 50}
        if market:
            params["market"] = market
        tracks: List[Dict[str, Any]] = []
        for page in self._paginate(f"https://api.spotify.com/v1/albums/{album_id}/tracks", params):
            tracks.extend(page.get("items", []))
        return tracks
