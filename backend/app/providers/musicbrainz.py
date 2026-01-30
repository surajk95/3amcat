from __future__ import annotations

from typing import List, Optional

import httpx


MB_BASE = "https://musicbrainz.org/ws/2"
CAA_BASE = "https://coverartarchive.org"


async def search_release(artist: str, album: str, limit: int = 3) -> List[dict]:
    query = f'artist:"{artist}" AND release:"{album}"'
    params = {"query": query, "fmt": "json", "limit": str(limit)}
    headers = {"User-Agent": "3amcat-mvp/0.1 (local)"}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(f"{MB_BASE}/release", params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    return data.get("releases", [])


def build_cover_candidates(releases: List[dict]) -> List[dict]:
    results = []
    for release in releases[:3]:
        mbid = release.get("id")
        title = release.get("title") or "Unknown"
        if not mbid:
            continue
        results.append(
            {
                "provider": "musicbrainz",
                "title": title,
                "image_url": f"{CAA_BASE}/release/{mbid}/front",
                "thumb_url": f"{CAA_BASE}/release/{mbid}/front-250",
                "mbid": mbid,
            }
        )
    return results


async def search_recording(title: str, artist: Optional[str] = None, limit: int = 3) -> List[dict]:
    if artist:
        query = f'artist:"{artist}" AND recording:"{title}"'
    else:
        query = f'recording:"{title}"'
    params = {"query": query, "fmt": "json", "limit": str(limit)}
    headers = {"User-Agent": "3amcat-mvp/0.1 (local)"}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(f"{MB_BASE}/recording", params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    return data.get("recordings", [])


def pick_best_recording(recordings: List[dict]) -> dict | None:
    if not recordings:
        return None
    best = max(recordings, key=lambda r: r.get("score", 0))
    return best


def extract_recording_metadata(recording: dict) -> dict:
    title = recording.get("title")
    artist_credit = recording.get("artist-credit") or []
    artist = None
    if artist_credit:
        artist = artist_credit[0].get("name")
    release = None
    if recording.get("releases"):
        release = recording["releases"][0]
    album = release.get("title") if release else None
    year = release.get("date") if release else None
    release_id = release.get("id") if release else None
    return {
        "title": title,
        "artist": artist,
        "album": album,
        "year": year,
        "release_id": release_id,
    }
