from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .db import connect_db, init_db
from .tagging import read_metadata


SUPPORTED_EXTENSIONS = {".mp3", ".flac", ".m4a", ".aac", ".ogg", ".wav"}


def iter_audio_files(paths: Iterable[str]) -> Iterable[Path]:
    for root in paths:
        root_path = Path(root)
        if root_path.is_file():
            if root_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                yield root_path
            continue
        if not root_path.exists():
            continue
        for dirpath, _, filenames in os.walk(root_path):
            for filename in filenames:
                path = Path(dirpath) / filename
                if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                    yield path


def scan_library(base_dir: Path, paths: list[str], rescan: bool) -> dict:
    conn = connect_db(base_dir)
    init_db(conn)
    cur = conn.cursor()
    scanned = 0
    updated = 0
    for path in iter_audio_files(paths):
        scanned += 1
        stat = path.stat()
        row = cur.execute(
            "SELECT id, mtime, size FROM tracks WHERE path = ?",
            (str(path),),
        ).fetchone()
        needs_update = (
            row is None
            or rescan
            or row["mtime"] != stat.st_mtime
            or row["size"] != stat.st_size
        )
        if not needs_update:
            continue
        meta = read_metadata(path)
        now = datetime.utcnow().isoformat()
        if row is None:
            track_id = str(uuid.uuid4())
            cur.execute(
                """
                INSERT INTO tracks (
                    id, path, filename, title, artist, album, year, track_no,
                    disc_no, duration, processed, mtime, size, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
                """,
                (
                    track_id,
                    str(path),
                    path.name,
                    meta.title,
                    meta.artist,
                    meta.album,
                    meta.year,
                    meta.track_no,
                    meta.disc_no,
                    meta.duration,
                    stat.st_mtime,
                    stat.st_size,
                    now,
                ),
            )
        else:
            cur.execute(
                """
                UPDATE tracks
                SET filename = ?, title = ?, artist = ?, album = ?, year = ?,
                    track_no = ?, disc_no = ?, duration = ?, mtime = ?, size = ?,
                    updated_at = ?
                WHERE path = ?
                """,
                (
                    path.name,
                    meta.title,
                    meta.artist,
                    meta.album,
                    meta.year,
                    meta.track_no,
                    meta.disc_no,
                    meta.duration,
                    stat.st_mtime,
                    stat.st_size,
                    now,
                    str(path),
                ),
            )
        updated += 1
    conn.commit()
    return {"scanned": scanned, "updated": updated}


def list_tracks(base_dir: Path, processed: str | None = None) -> list[dict]:
    conn = connect_db(base_dir)
    init_db(conn)
    cur = conn.cursor()
    if processed == "true":
        rows = cur.execute("SELECT * FROM tracks WHERE processed = 1").fetchall()
    elif processed == "false":
        rows = cur.execute("SELECT * FROM tracks WHERE processed = 0").fetchall()
    else:
        rows = cur.execute("SELECT * FROM tracks").fetchall()
    return [dict(row) for row in rows]


def update_tracks(base_dir: Path, track_ids: list[str], fields: dict) -> None:
    conn = connect_db(base_dir)
    init_db(conn)
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    for track_id in track_ids:
        row = cur.execute(
            "SELECT path FROM tracks WHERE id = ?",
            (track_id,),
        ).fetchone()
        if not row:
            continue
        cur.execute(
            """
            UPDATE tracks
            SET title = COALESCE(?, title),
                artist = COALESCE(?, artist),
                album = COALESCE(?, album),
                year = COALESCE(?, year),
                track_no = COALESCE(?, track_no),
                disc_no = COALESCE(?, disc_no),
                processed = 1,
                updated_at = ?
            WHERE id = ?
            """,
            (
                fields.get("title"),
                fields.get("artist"),
                fields.get("album"),
                fields.get("year"),
                fields.get("track_no"),
                fields.get("disc_no"),
                now,
                track_id,
            ),
        )
    conn.commit()


def mark_art_applied(base_dir: Path, track_ids: list[str]) -> None:
    if not track_ids:
        return
    conn = connect_db(base_dir)
    init_db(conn)
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute(
        f"UPDATE tracks SET processed = 1, updated_at = ? WHERE id IN ({','.join('?' for _ in track_ids)})",
        (now, *track_ids),
    )
    conn.commit()


def cache_art_results(base_dir: Path, query: str, provider: str, result: list[dict]) -> None:
    conn = connect_db(base_dir)
    init_db(conn)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO art_cache (query, provider, result_json, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (query, provider, json.dumps(result), datetime.utcnow().isoformat()),
    )
    conn.commit()


def get_cached_art(base_dir: Path, query: str) -> list[dict] | None:
    conn = connect_db(base_dir)
    init_db(conn)
    cur = conn.cursor()
    row = cur.execute(
        "SELECT result_json FROM art_cache WHERE query = ? ORDER BY id DESC LIMIT 1",
        (query,),
    ).fetchone()
    if not row:
        return None
    return json.loads(row["result_json"])
