# Metadata Mapping (MVP)

## Processed Marker
- MP3: `TXXX:ProcessedBy=3amcat-mvp`
- FLAC/OGG: `PROCESSEDBY=3amcat-mvp`
- M4A: `----:com.apple.iTunes:ProcessedBy=3amcat-mvp`
- WAV: `INFO/ICMT` contains `ProcessedBy=3amcat-mvp` (limited support)

## Tag Fields
- Title: `TIT2` / `title`
- Artist: `TPE1` / `artist`
- Album: `TALB` / `album`
- Year: `TDRC` / `date` / `year`
- Track #: `TRCK` / `tracknumber`
- Disc #: `TPOS` / `discnumber`

## Notes
- WAV metadata is limited; art embedding is not supported in MVP.
- Cover art uses embedded tags where supported. If a file format cannot embed, the backend will still set the processed marker.
