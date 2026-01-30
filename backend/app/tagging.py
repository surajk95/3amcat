from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from mutagen import File
from mutagen.flac import Picture
from mutagen.id3 import APIC, TXXX, TALB, TIT2, TPE1, TPOS, TDRC, TRCK
from mutagen.mp4 import MP4, MP4Cover
from mutagen.oggvorbis import OggVorbis
from mutagen.wave import WAVE


PROCESSED_TAG_VALUE = "3amcat-mvp"


@dataclass
class TrackMetadata:
    title: Optional[str]
    artist: Optional[str]
    album: Optional[str]
    year: Optional[str]
    track_no: Optional[str]
    disc_no: Optional[str]
    duration: Optional[float]


def read_metadata(path: Path) -> TrackMetadata:
    audio = File(path)
    if audio is None:
        return TrackMetadata(None, None, None, None, None, None, None)

    def first(tag_key: str) -> Optional[str]:
        value = audio.tags.get(tag_key) if audio.tags else None
        if isinstance(value, list):
            return str(value[0]) if value else None
        return str(value) if value is not None else None

    title = first("TIT2") or first("title") or first("\xa9nam")
    artist = first("TPE1") or first("artist") or first("\xa9ART")
    album = first("TALB") or first("album") or first("\xa9alb")
    year = first("TDRC") or first("date") or first("year") or first("\xa9day")
    track_no = first("TRCK") or first("tracknumber") or first("trkn")
    disc_no = first("TPOS") or first("discnumber") or first("disk")
    duration = getattr(audio.info, "length", None)
    return TrackMetadata(title, artist, album, year, track_no, disc_no, duration)


def write_metadata(path: Path, fields: dict[str, Optional[str]]) -> None:
    audio = File(path)
    if audio is None:
        return

    def set_tag(key: str, value: Optional[str]) -> None:
        if value is None:
            return
        audio.tags[key] = [value] if isinstance(audio.tags.get(key), list) else value

    if audio.tags is None:
        audio.add_tags()

    if audio.__class__.__name__ == "MP3":
        id3 = audio.tags
        if fields.get("title") is not None:
            id3["TIT2"] = TIT2(encoding=3, text=fields["title"])
        if fields.get("artist") is not None:
            id3["TPE1"] = TPE1(encoding=3, text=fields["artist"])
        if fields.get("album") is not None:
            id3["TALB"] = TALB(encoding=3, text=fields["album"])
        if fields.get("album_artist") is not None:
            id3["TPE2"] = TPE1(encoding=3, text=fields["album_artist"])
        if fields.get("year") is not None:
            id3["TDRC"] = TDRC(encoding=3, text=fields["year"])
        if fields.get("track_no") is not None:
            id3["TRCK"] = TRCK(encoding=3, text=fields["track_no"])
        if fields.get("disc_no") is not None:
            id3["TPOS"] = TPOS(encoding=3, text=fields["disc_no"])
        id3.add(TXXX(encoding=3, desc="ProcessedBy", text=PROCESSED_TAG_VALUE))
    elif isinstance(audio, MP4):
        def parse_int(value: Optional[str]) -> Optional[int]:
            if not value:
                return None
            try:
                return int(str(value).split("/")[0])
            except ValueError:
                return None

        if "title" in fields and fields["title"] is not None:
            audio["\xa9nam"] = [fields["title"]]
        if "artist" in fields and fields["artist"] is not None:
            audio["\xa9ART"] = [fields["artist"]]
        if "album" in fields and fields["album"] is not None:
            audio["\xa9alb"] = [fields["album"]]
        if "album_artist" in fields and fields["album_artist"] is not None:
            audio["aART"] = [fields["album_artist"]]
        if "year" in fields and fields["year"] is not None:
            audio["\xa9day"] = [fields["year"]]
        if "track_no" in fields and fields["track_no"] is not None:
            track_no = parse_int(fields["track_no"])
            if track_no is not None:
                audio["trkn"] = [(track_no, 0)]
        if "disc_no" in fields and fields["disc_no"] is not None:
            disc_no = parse_int(fields["disc_no"])
            if disc_no is not None:
                audio["disk"] = [(disc_no, 0)]
        audio["----:com.apple.iTunes:ProcessedBy"] = [PROCESSED_TAG_VALUE.encode()]
    else:
        set_tag("title", fields.get("title"))
        set_tag("artist", fields.get("artist"))
        set_tag("album", fields.get("album"))
        set_tag("albumartist", fields.get("album_artist"))
        if fields.get("year"):
            set_tag("date", fields.get("year"))
            set_tag("year", fields.get("year"))
        set_tag("tracknumber", fields.get("track_no"))
        set_tag("discnumber", fields.get("disc_no"))
        set_tag("PROCESSEDBY", PROCESSED_TAG_VALUE)

    audio.save()


def set_cover_art(path: Path, image_bytes: bytes, mime: str) -> None:
    audio = File(path)
    if audio is None:
        return

    if audio.__class__.__name__ == "MP3":
        if audio.tags is None:
            audio.add_tags()
        audio.tags.add(
            APIC(
                encoding=3,
                mime=mime,
                type=3,
                desc="Cover",
                data=image_bytes,
            )
        )
        audio.tags.add(TXXX(encoding=3, desc="ProcessedBy", text=PROCESSED_TAG_VALUE))
        audio.save()
        return

    if isinstance(audio, (OggVorbis,)):
        pic = Picture()
        pic.data = image_bytes
        pic.type = 3
        pic.mime = mime
        pic.desc = "Cover"
        audio["metadata_block_picture"] = [
            base64.b64encode(pic.write()).decode("ascii")
        ]
        audio["PROCESSEDBY"] = PROCESSED_TAG_VALUE
        audio.save()
        return

    if audio.__class__.__name__ == "FLAC":
        pic = Picture()
        pic.data = image_bytes
        pic.type = 3
        pic.mime = mime
        pic.desc = "Cover"
        audio.clear_pictures()
        audio.add_picture(pic)
        audio["PROCESSEDBY"] = PROCESSED_TAG_VALUE
        audio.save()
        return

    if isinstance(audio, MP4):
        cover = MP4Cover(image_bytes, imageformat=MP4Cover.FORMAT_JPEG)
        if mime == "image/png":
            cover = MP4Cover(image_bytes, imageformat=MP4Cover.FORMAT_PNG)
        audio["covr"] = [cover]
        audio["----:com.apple.iTunes:ProcessedBy"] = [PROCESSED_TAG_VALUE.encode()]
        audio.save()
        return

    if isinstance(audio, WAVE):
        if audio.tags is None:
            audio.add_tags()
        audio.tags["ICMT"] = f"ProcessedBy={PROCESSED_TAG_VALUE}"
        audio.save()


def normalize_title_from_filename(filename: str) -> str:
    name = Path(filename).stem
    name = name.replace("_", " ").replace("-", " ")
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"\bwww\.[^\s]+", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\bhttps?://[^\s]+", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\b[a-z0-9.-]+\.(com|net|org|co)\b", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\[[^\]]+\]|\([^)]+\)", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name.title() if name else Path(filename).stem


def parse_artist_title_from_filename(filename: str) -> tuple[Optional[str], Optional[str]]:
    stem = Path(filename).stem
    stem = stem.replace("_", " ")
    stem = re.sub(r"\bwww\.[^\s]+", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\bhttps?://[^\s]+", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\b[a-z0-9.-]+\.(com|net|org|co)\b", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\[[^\]]+\]|\([^)]+\)", "", stem)
    stem = re.sub(r"\s*-\s*", " - ", stem)
    stem = re.sub(r"\s+", " ", stem).strip()
    if " - " in stem:
        artist, title = stem.split(" - ", 1)
        return artist.strip(), title.strip()
    return None, stem.strip() if stem else None
