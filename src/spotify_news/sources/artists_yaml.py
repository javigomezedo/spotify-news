from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import yaml

from ..schemas import ArtistSpec


DATA_DIR = Path("data")
ARTISTS_FILE = DATA_DIR / "artists.yaml"
CACHE_FILE = DATA_DIR / "artists_cache.yaml"


def load_artists() -> List[ArtistSpec]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ARTISTS_FILE.exists():
        return []
    with ARTISTS_FILE.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or []
    specs = []
    for item in raw:
        if isinstance(item, dict):
            name = item.get("name")
            spotify_id = item.get("spotify_id") or item.get("id")
            if name:
                specs.append(ArtistSpec(name=name, spotify_id=spotify_id))
        elif isinstance(item, str):
            specs.append(ArtistSpec(name=item))
    return specs


def _load_cache_map() -> Dict[str, str]:
    if not CACHE_FILE.exists():
        return {}
    with CACHE_FILE.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return {str(k): str(v) for k, v in data.items()}


def _save_cache_map(mapping: Dict[str, str]) -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with CACHE_FILE.open("w", encoding="utf-8") as f:
        yaml.safe_dump(mapping, f, allow_unicode=True, sort_keys=True)


def resolve_artist_ids(client) -> List[ArtistSpec]:
    """Fill missing spotify_id by searching Spotify; persist cache by name."""
    specs = load_artists()
    cache = _load_cache_map()
    changed = False
    resolved: List[ArtistSpec] = []
    for spec in specs:
        if spec.spotify_id:
            resolved.append(spec)
            continue
        key = spec.name.strip().lower()
        if key in cache:
            resolved.append(ArtistSpec(name=spec.name, spotify_id=cache[key]))
            continue
        result = client.search_artist(spec.name, market=None)
        if result is None:
            # keep without id; caller may log
            resolved.append(spec)
            continue
        artist_id = result.get("id")
        if artist_id:
            cache[key] = artist_id
            changed = True
            resolved.append(ArtistSpec(name=spec.name, spotify_id=artist_id))
        else:
            resolved.append(spec)
    if changed:
        _save_cache_map(cache)
    return resolved
