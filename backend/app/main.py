from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Optional
import re

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .db import connect_db, init_db
from .library import (
    cache_art_results,
    get_cached_art,
    list_tracks,
    mark_art_applied,
    scan_library,
    update_tracks,
)
from .providers.itunes import search_album
from .providers.musicbrainz import (
    build_cover_candidates,
    extract_recording_metadata,
    pick_best_recording,
    search_recording,
    search_release,
)
from .tagging import (
    normalize_title_from_filename,
    parse_artist_title_from_filename,
    set_cover_art,
    write_metadata,
)


BASE_DIR = Path(__file__).resolve().parent


app = FastAPI(title="3amcat Local Music Companion")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3333",
        "http://127.0.0.1:3333",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ScanRequest(BaseModel):
    paths: list[str]
    rescan: bool = False


class TracksUpdateRequest(BaseModel):
    track_ids: list[str]
    title: Optional[str] = None
    artist: Optional[str] = None
    album: Optional[str] = None
    year: Optional[str] = None
    track_no: Optional[str] = None
    disc_no: Optional[str] = None


class TitlesSuggestRequest(BaseModel):
    track_ids: list[str]


class ArtSearchRequest(BaseModel):
    artist: str
    album: str
    limit: int = 3


class ArtApplyRequest(BaseModel):
    track_ids: list[str]
    image_url: str


class AutoMatchRequest(BaseModel):
    track_ids: list[str]


class CleanTitlesRequest(BaseModel):
    track_ids: list[str]


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/scan")
def scan(req: ScanRequest) -> dict:
    result = scan_library(BASE_DIR, req.paths, req.rescan)
    tracks = list_tracks(BASE_DIR)
    return {"result": result, "tracks": tracks}


@app.get("/api/tracks")
def tracks(processed: Optional[str] = None) -> list[dict]:
    return list_tracks(BASE_DIR, processed)


@app.post("/api/tracks/update")
def update(req: TracksUpdateRequest) -> dict:
    conn = connect_db(BASE_DIR)
    init_db(conn)
    cur = conn.cursor()
    fields = {
        "title": req.title,
        "artist": req.artist,
        "album": req.album,
        "year": req.year,
        "track_no": req.track_no,
        "disc_no": req.disc_no,
    }
    for track_id in req.track_ids:
        row = cur.execute(
            "SELECT path FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            continue
        write_metadata(Path(row["path"]), fields)
    update_tracks(BASE_DIR, req.track_ids, fields)
    return {"updated": len(req.track_ids)}


@app.post("/api/titles/suggest")
def titles_suggest(req: TitlesSuggestRequest) -> dict:
    conn = connect_db(BASE_DIR)
    init_db(conn)
    cur = conn.cursor()
    suggestions = {}
    for track_id in req.track_ids:
        row = cur.execute(
            "SELECT filename FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            continue
        suggestions[track_id] = normalize_title_from_filename(row["filename"])
    return {"suggestions": suggestions}


@app.post("/api/titles/apply")
def titles_apply(req: TitlesSuggestRequest) -> dict:
    conn = connect_db(BASE_DIR)
    init_db(conn)
    cur = conn.cursor()
    for track_id in req.track_ids:
        row = cur.execute(
            "SELECT path, filename FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            continue
        title = normalize_title_from_filename(row["filename"])
        write_metadata(Path(row["path"]), {"title": title})
        cur.execute(
            "UPDATE tracks SET title = ?, processed = 1 WHERE id = ?",
            (title, track_id),
        )
    conn.commit()
    return {"updated": len(req.track_ids)}


@app.post("/api/art/search")
async def art_search(req: ArtSearchRequest) -> dict:
    query = f"{req.artist}::{req.album}"
    cached = get_cached_art(BASE_DIR, query)
    if cached:
        return {"candidates": cached[: req.limit]}
    candidates = build_cover_candidates(
        await search_release(req.artist, req.album, req.limit)
    )
    if not candidates:
        candidates = await search_album(req.artist, req.album, req.limit)
    cache_art_results(BASE_DIR, query, "multi", candidates)
    return {"candidates": candidates[: req.limit]}


@app.post("/api/art/apply")
async def art_apply(req: ArtApplyRequest) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(req.image_url)
        resp.raise_for_status()
        image_bytes = resp.content
        mime = resp.headers.get("content-type") or mimetypes.guess_type(req.image_url)[0]
        if not mime:
            mime = "image/jpeg"
    conn = connect_db(BASE_DIR)
    init_db(conn)
    cur = conn.cursor()
    for track_id in req.track_ids:
        row = cur.execute(
            "SELECT path FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            continue
        set_cover_art(Path(row["path"]), image_bytes, mime)
    mark_art_applied(BASE_DIR, req.track_ids)
    return {"updated": len(req.track_ids)}


@app.post("/api/metadata/auto-match")
async def auto_match(req: AutoMatchRequest) -> dict:
    conn = connect_db(BASE_DIR)
    init_db(conn)
    cur = conn.cursor()
    updated = 0
    results = []

    def normalize_query(text: str) -> str:
        cleaned = re.sub(r"\b(feat|ft|featuring)\b.*", "", text, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    for track_id in req.track_ids:
        row = cur.execute(
            "SELECT path, filename, title, artist FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            results.append({"id": track_id, "status": "not_found"})
            continue
        artist = row["artist"]
        title = row["title"]
        if not artist or not title:
            guessed_artist, guessed_title = parse_artist_title_from_filename(row["filename"])
            if not artist and guessed_artist:
                artist = guessed_artist
                if guessed_title:
                    title = guessed_title
            if not title and guessed_title:
                title = guessed_title
        if artist and title:
            artist_lower = artist.strip().lower()
            title_lower = title.strip().lower()
            if title_lower.startswith(f"{artist_lower} "):
                title = title[len(artist) :].strip()
        if not artist or not title:
            results.append(
                {
                    "id": track_id,
                    "status": "missing_artist_or_title",
                    "filename": row["filename"],
                }
            )
            continue
        artist_query = normalize_query(artist)
        title_query = normalize_query(title)
        recordings = await search_recording(title_query, artist_query, 10)
        if not recordings:
            recordings = await search_recording(title_query, None, 10)
        best = pick_best_recording(recordings)
        if not best:
            results.append(
                {
                    "id": track_id,
                    "status": "no_match",
                    "filename": row["filename"],
                    "artist_query": artist_query,
                    "title_query": title_query,
                    "recordings": len(recordings),
                }
            )
            continue
        meta = extract_recording_metadata(best)
        fields = {
            "title": meta.get("title"),
            "artist": meta.get("artist") or artist,
            "album": meta.get("album"),
            "year": meta.get("year"),
            "album_artist": meta.get("album_artist"),
        }
        write_metadata(Path(row["path"]), fields)
        cur.execute(
            """
            UPDATE tracks
            SET title = COALESCE(?, title),
                artist = COALESCE(?, artist),
                album = COALESCE(?, album),
                year = COALESCE(?, year),
                processed = 1
            WHERE id = ?
            """,
            (
                fields["title"],
                fields["artist"],
                fields["album"],
                fields["year"],
                track_id,
            ),
        )
        release_id = meta.get("release_id")
        if release_id:
            image_url = f"https://coverartarchive.org/release/{release_id}/front"
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    resp = await client.get(image_url)
                    resp.raise_for_status()
                    image_bytes = resp.content
                    mime = resp.headers.get("content-type") or "image/jpeg"
                set_cover_art(Path(row["path"]), image_bytes, mime)
            except httpx.HTTPError:
                pass
        updated += 1
        results.append(
            {
                "id": track_id,
                "status": "updated",
                "filename": row["filename"],
                "artist_query": artist_query,
                "title_query": title_query,
                "matched_title": meta.get("title"),
                "matched_artist": meta.get("artist") or artist,
                "matched_album": meta.get("album"),
            }
        )
    conn.commit()
    return {"updated": updated, "results": results}


@app.post("/api/metadata/clean-titles")
def clean_titles(req: CleanTitlesRequest) -> dict:
    conn = connect_db(BASE_DIR)
    init_db(conn)
    cur = conn.cursor()
    updated = 0
    results = []

    def clean_title(title: str, artist: str) -> str:
        title_clean = re.sub(r"\s+", " ", title).strip()
        artist_clean = re.sub(r"\s+", " ", artist).strip()
        if title_clean.lower().startswith(artist_clean.lower() + " "):
            title_clean = title_clean[len(artist_clean) :].strip()
        title_clean = re.sub(r"^[\-\|:\s]+", "", title_clean).strip()
        return title_clean

    for track_id in req.track_ids:
        row = cur.execute(
            "SELECT path, title, artist, filename FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            results.append({"id": track_id, "status": "not_found"})
            continue
        if not row["title"] or not row["artist"]:
            results.append({"id": track_id, "status": "missing_title_or_artist"})
            continue
        new_title = clean_title(row["title"], row["artist"])
        if not new_title:
            results.append({"id": track_id, "status": "no_change"})
            continue
        if new_title == row["title"]:
            results.append({"id": track_id, "status": "no_change"})
            continue
        write_metadata(Path(row["path"]), {"title": new_title})
        cur.execute(
            "UPDATE tracks SET title = ?, processed = 1 WHERE id = ?",
            (new_title, track_id),
        )
        updated += 1
        results.append(
            {
                "id": track_id,
                "status": "updated",
                "filename": row["filename"],
                "old_title": row["title"],
                "new_title": new_title,
            }
        )
    conn.commit()
    return {"updated": updated, "results": results}
