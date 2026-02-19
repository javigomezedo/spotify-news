from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import SessionLocal, ensure_schema
from ..models import Artist, Album, Track, ArtistAlbum, ArtistTrack
from ..schemas import AlbumDTO, TrackDTO, DigestArtistGroup, EmailDigest
from ..sources.artists_yaml import resolve_artist_ids
from ..spotify.client import SpotifyClient


def _upsert_artist(session: Session, spotify_artist: Dict) -> Artist:
    spotify_id = spotify_artist["id"]
    stmt = select(Artist).where(Artist.spotify_id == spotify_id)
    obj = session.scalar(stmt)
    if obj:
        # Update name if changed
        if obj.name != spotify_artist.get("name", obj.name):
            obj.name = spotify_artist.get("name", obj.name)
        return obj
    obj = Artist(
        spotify_id=spotify_id,
        name=spotify_artist.get("name", ""),
        uri=spotify_artist.get("uri"),
        href=spotify_artist.get("href"),
    )
    session.add(obj)
    session.flush()
    return obj


def _upsert_album(session: Session, album_payload: Dict) -> Album:
    spotify_id = album_payload["id"]
    stmt = select(Album).where(Album.spotify_id == spotify_id)
    obj = session.scalar(stmt)
    if obj:
        return obj
    images = album_payload.get("images") or []
    image_url = images[0]["url"] if images else None
    external_urls = (album_payload.get("external_urls") or {}).get("spotify")
    obj = Album(
        spotify_id=spotify_id,
        name=album_payload.get("name", ""),
        album_type=album_payload.get("album_type"),
        release_date_text=album_payload.get("release_date"),
        release_date_precision=album_payload.get("release_date_precision"),
        total_tracks=album_payload.get("total_tracks"),
        spotify_url=external_urls,
        image_url=image_url,
    )
    session.add(obj)
    session.flush()
    return obj


def _upsert_track(session: Session, track_payload: Dict, album: Album) -> Track:
    spotify_id = track_payload["id"]
    stmt = select(Track).where(Track.spotify_id == spotify_id)
    obj = session.scalar(stmt)
    if obj:
        return obj
    external_urls = (track_payload.get("external_urls") or {}).get("spotify")
    obj = Track(
        spotify_id=spotify_id,
        name=track_payload.get("name", ""),
        album_id=album.id,
        track_number=track_payload.get("track_number"),
        disc_number=track_payload.get("disc_number"),
        duration_ms=track_payload.get("duration_ms"),
        explicit=track_payload.get("explicit"),
        spotify_url=external_urls,
        isrc=(track_payload.get("external_ids") or {}).get("isrc"),
    )
    session.add(obj)
    session.flush()
    return obj


def _link_artist_album(session: Session, artist: Artist, album: Album) -> bool:
    link = ArtistAlbum(artist_id=artist.id, album_id=album.id)
    session.add(link)
    try:
        session.flush()
        return True
    except IntegrityError:
        session.rollback()
        return False


def _link_artist_track(session: Session, artist: Artist, track: Track) -> bool:
    link = ArtistTrack(artist_id=artist.id, track_id=track.id)
    session.add(link)
    try:
        session.flush()
        return True
    except IntegrityError:
        session.rollback()
        return False


def run_ingest() -> Tuple[EmailDigest | None, Dict[str, int]]:
    settings = get_settings()
    client = SpotifyClient()
    # Ensure DB schema exists before running
    ensure_schema()

    resolved_specs = resolve_artist_ids(client)

    created_albums: Dict[str, AlbumDTO] = {}
    created_tracks: Dict[str, TrackDTO] = {}
    per_artist_new: Dict[str, Dict[str, List]] = defaultdict(
        lambda: {"albums": [], "tracks": []}
    )
    counters = {"artists": 0, "albums": 0, "tracks": 0}

    with SessionLocal() as session:
        for spec in resolved_specs:
            if not spec.spotify_id:
                print(f"[WARN] Could not resolve artist id for '{spec.name}'")
                continue

            artist_payload = client.get_artist(spec.spotify_id)
            artist = _upsert_artist(session, artist_payload)
            counters["artists"] += (
                0  # we don't track updates vs creates distinctly here
            )

            # Fetch albums for artist
            albums_payload = client.get_artist_albums(
                spec.spotify_id,
                # Exclude singles from albums list
                include_groups="album,appears_on,compilation",
                market=settings.MARKET,
                limit=50,
                max_pages=5,
            )

            for album_payload in albums_payload:
                # Skip single-type releases entirely
                if (album_payload.get("album_type") or "").lower() == "single":
                    continue
                album = _upsert_album(session, album_payload)
                linked_album = _link_artist_album(session, artist, album)
                if linked_album and album.spotify_id not in created_albums:
                    created_albums[album.spotify_id] = AlbumDTO(
                        spotify_id=album.spotify_id,
                        name=album.name,
                        album_type=album.album_type,
                        release_date_text=album.release_date_text,
                        release_date_precision=album.release_date_precision,
                        total_tracks=album.total_tracks,
                        spotify_url=album.spotify_url,
                        image_url=album.image_url,
                    )
                    per_artist_new[artist.name]["albums"].append(
                        created_albums[album.spotify_id]
                    )
                    counters["albums"] += 1

                # For each album, fetch tracks to identify collaborations
                album_full = client.get_album(album.spotify_id)
                tracks_payload = album_full.get("tracks", {}).get("items")
                if tracks_payload is None:
                    tracks_payload = client.get_album_tracks(
                        album.spotify_id, market=settings.MARKET
                    )

                target_artist_ids = {
                    a.get("id") for a in artist_payload.get("artists", [artist_payload])
                }

                for track_payload in tracks_payload or []:
                    # Only link track if target artist is in the artists list
                    track_artist_ids = {
                        a.get("id") for a in track_payload.get("artists", [])
                    }
                    if artist.spotify_id not in track_artist_ids:
                        continue
                    track = _upsert_track(session, track_payload, album)
                    linked_track = _link_artist_track(session, artist, track)
                    if linked_track and track.spotify_id not in created_tracks:
                        created_tracks[track.spotify_id] = TrackDTO(
                            spotify_id=track.spotify_id,
                            name=track.name,
                            album_spotify_id=album.spotify_id,
                            track_number=track.track_number,
                            disc_number=track.disc_number,
                            duration_ms=track.duration_ms,
                            explicit=track.explicit,
                            spotify_url=track.spotify_url,
                            isrc=track.isrc,
                        )
                        per_artist_new[artist.name]["tracks"].append(
                            created_tracks[track.spotify_id]
                        )
                        counters["tracks"] += 1

        session.commit()

    # Prepare digest if anything new
    if counters["albums"] == 0 and counters["tracks"] == 0:
        return None, counters

    groups: List[DigestArtistGroup] = []
    for artist_name, bucket in per_artist_new.items():
        if bucket["albums"] or bucket["tracks"]:
            groups.append(
                DigestArtistGroup(
                    artist_name=artist_name,
                    albums=bucket["albums"],
                    tracks=bucket["tracks"],
                )
            )

    digest = EmailDigest(date_str=datetime.now().strftime("%Y-%m-%d"), groups=groups)
    return digest, counters
