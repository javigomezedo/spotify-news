from __future__ import annotations

from datetime import datetime
from sqlalchemy import (
    String,
    Integer,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .db import Base


class Artist(Base):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    uri: Mapped[str | None] = mapped_column(String(255), nullable=True)
    href: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    albums: Mapped[list[ArtistAlbum]] = relationship(
        back_populates="artist", cascade="all, delete-orphan"
    )  # type: ignore
    tracks: Mapped[list[ArtistTrack]] = relationship(
        back_populates="artist", cascade="all, delete-orphan"
    )  # type: ignore


class Album(Base):
    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    album_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    release_date_text: Mapped[str | None] = mapped_column(String(32), nullable=True)
    release_date_precision: Mapped[str | None] = mapped_column(String(16), nullable=True)
    total_tracks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spotify_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    tracks: Mapped[list[Track]] = relationship(back_populates="album")  # type: ignore
    artists: Mapped[list[ArtistAlbum]] = relationship(
        back_populates="album", cascade="all, delete-orphan"
    )  # type: ignore


class Track(Base):
    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id", ondelete="CASCADE"), index=True)
    track_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    disc_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    explicit: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    spotify_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    isrc: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    album: Mapped[Album] = relationship(back_populates="tracks")  # type: ignore
    artists: Mapped[list[ArtistTrack]] = relationship(
        back_populates="track", cascade="all, delete-orphan"
    )  # type: ignore


class ArtistAlbum(Base):
    __tablename__ = "artist_albums"
    __table_args__ = (
        UniqueConstraint("artist_id", "album_id", name="uq_artist_album"),
        Index("ix_artist_album_artist", "artist_id"),
        Index("ix_artist_album_album", "album_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"))
    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id", ondelete="CASCADE"))

    artist: Mapped[Artist] = relationship(back_populates="albums")  # type: ignore
    album: Mapped[Album] = relationship(back_populates="artists")  # type: ignore


class ArtistTrack(Base):
    __tablename__ = "artist_tracks"
    __table_args__ = (
        UniqueConstraint("artist_id", "track_id", name="uq_artist_track"),
        Index("ix_artist_track_artist", "artist_id"),
        Index("ix_artist_track_track", "track_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"))
    track_id: Mapped[int] = mapped_column(ForeignKey("tracks.id", ondelete="CASCADE"))

    artist: Mapped[Artist] = relationship(back_populates="tracks")  # type: ignore
    track: Mapped[Track] = relationship(back_populates="artists")  # type: ignore
