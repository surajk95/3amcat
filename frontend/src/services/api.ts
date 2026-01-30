export const API_BASE = "http://localhost:8002/api";

export type Track = {
  id: string;
  path: string;
  filename: string;
  title: string | null;
  artist: string | null;
  album: string | null;
  year: string | null;
  track_no: string | null;
  disc_no: string | null;
  duration: number | null;
  processed: number;
};

export type ArtCandidate = {
  provider: string;
  title: string;
  image_url: string;
  thumb_url: string;
  mbid: string | null;
};

export async function scanLibrary(paths: string[], rescan: boolean) {
  const res = await fetch(`${API_BASE}/scan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paths, rescan }),
  });
  if (!res.ok) {
    throw new Error("Scan failed");
  }
  return res.json();
}

export async function getTracks(processed?: "true" | "false") {
  const url = processed ? `${API_BASE}/tracks?processed=${processed}` : `${API_BASE}/tracks`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error("Load tracks failed");
  }
  return res.json();
}

export async function updateTracks(trackIds: string[], fields: Record<string, string | null>) {
  const res = await fetch(`${API_BASE}/tracks/update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track_ids: trackIds, ...fields }),
  });
  if (!res.ok) {
    throw new Error("Update failed");
  }
  return res.json();
}

export async function suggestTitles(trackIds: string[]) {
  const res = await fetch(`${API_BASE}/titles/suggest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track_ids: trackIds }),
  });
  if (!res.ok) {
    throw new Error("Suggest failed");
  }
  return res.json();
}

export async function searchArt(artist: string, album: string) {
  const res = await fetch(`${API_BASE}/art/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ artist, album, limit: 3 }),
  });
  if (!res.ok) {
    throw new Error("Art search failed");
  }
  return res.json();
}

export async function applyArt(trackIds: string[], imageUrl: string) {
  const res = await fetch(`${API_BASE}/art/apply`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track_ids: trackIds, image_url: imageUrl }),
  });
  if (!res.ok) {
    throw new Error("Art apply failed");
  }
  return res.json();
}

export async function autoMatch(trackIds: string[]) {
  const res = await fetch(`${API_BASE}/metadata/auto-match`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track_ids: trackIds }),
  });
  if (!res.ok) {
    throw new Error("Auto-match failed");
  }
  return res.json();
}

export async function cleanTitles(trackIds: string[]) {
  const res = await fetch(`${API_BASE}/metadata/clean-titles`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ track_ids: trackIds }),
  });
  if (!res.ok) {
    throw new Error("Clean titles failed");
  }
  return res.json();
}
