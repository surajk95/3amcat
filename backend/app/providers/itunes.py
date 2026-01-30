from __future__ import annotations

from typing import List

import httpx


ITUNES_BASE = "https://itunes.apple.com/search"


async def search_album(artist: str, album: str, limit: int = 3) -> List[dict]:
    term = f"{artist} {album}"
    params = {"term": term, "media": "music", "entity": "album", "limit": str(limit)}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(ITUNES_BASE, params=params)
        resp.raise_for_status()
        data = resp.json()
    results = []
    for item in data.get("results", [])[:limit]:
        art = item.get("artworkUrl100")
        if not art:
            continue
        results.append(
            {
                "provider": "itunes",
                "title": item.get("collectionName") or album,
                "image_url": art.replace("100x100bb.jpg", "600x600bb.jpg"),
                "thumb_url": art,
                "mbid": None,
            }
        )
    return results
