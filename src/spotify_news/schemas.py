from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, HttpUrl, Field


class ArtistSpec(BaseModel):
    name: str
    spotify_id: Optional[str] = Field(default=None, description="Spotify artist ID (optional)")


class AlbumDTO(BaseModel):
    spotify_id: str
    name: str
    album_type: Optional[str] = None
    release_date_text: Optional[str] = None
    release_date_precision: Optional[str] = None
    total_tracks: Optional[int] = None
    spotify_url: Optional[str] = None
    image_url: Optional[str] = None


class TrackDTO(BaseModel):
    spotify_id: str
    name: str
    album_spotify_id: str
    track_number: Optional[int] = None
    disc_number: Optional[int] = None
    duration_ms: Optional[int] = None
    explicit: Optional[bool] = None
    spotify_url: Optional[str] = None
    isrc: Optional[str] = None


class DigestArtistGroup(BaseModel):
    artist_name: str
    albums: List[AlbumDTO] = []
    tracks: List[TrackDTO] = []


class EmailDigest(BaseModel):
    date_str: str
    groups: List[DigestArtistGroup]
