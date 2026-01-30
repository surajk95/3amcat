import { useEffect, useMemo, useState } from "react";
import "./App.css";
import { ArtPicker } from "./components/ArtPicker";
import { EditorPanel } from "./components/EditorPanel";
import { LibraryView } from "./components/LibraryView";
import {
  applyArt,
  autoMatch,
  cleanTitles,
  getTracks,
  scanLibrary,
  searchArt,
  suggestTitles,
} from "./services/api";
import type { ArtCandidate, Track } from "./services/api";

function App() {
  const [tracks, setTracks] = useState<Track[]>([]);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [suggestions, setSuggestions] = useState<Record<string, string>>({});
  const [filter, setFilter] = useState<"all" | "processed" | "unprocessed">("all");
  const [status, setStatus] = useState<string>("");
  const [activityOpen, setActivityOpen] = useState(true);
  const [activityLog, setActivityLog] = useState<string[]>([]);
  const [artOpen, setArtOpen] = useState(false);
  const [artCandidates, setArtCandidates] = useState<ArtCandidate[]>([]);

  const filteredTracks = useMemo(() => {
    if (filter === "processed") {
      return tracks.filter((t) => t.processed);
    }
    if (filter === "unprocessed") {
      return tracks.filter((t) => !t.processed);
    }
    return tracks;
  }, [tracks, filter]);

  useEffect(() => {
    getTracks()
      .then(setTracks)
      .catch(() => setStatus("Failed to load tracks. Start with Scan Library."));
  }, []);

  const pushActivity = (message: string) => {
    const time = new Date().toLocaleTimeString();
    setActivityLog((prev) => [`[${time}] ${message}`, ...prev].slice(0, 200));
  };

  const refreshTracks = async (nextFilter = filter) => {
    const processedParam =
      nextFilter === "processed" ? "true" : nextFilter === "unprocessed" ? "false" : undefined;
    const data = await getTracks(processedParam);
    setTracks(data);
  };

  const handleScan = async (paths: string[], rescan: boolean) => {
    try {
      setStatus("Scanning...");
      pushActivity("Scanning library...");
      const data = await scanLibrary(paths, rescan);
      setTracks(data.tracks);
      setStatus(`Scanned ${data.result.scanned} files.`);
      pushActivity(`Scan complete: ${data.result.scanned} files, ${data.result.updated} updated.`);
    } catch (err) {
      setStatus("Scan failed. Check backend is running.");
      pushActivity("Scan failed.");
    }
  };

  const handleSuggestTitles = async () => {
    if (selectedIds.size === 0) return;
    try {
      setStatus("Generating suggestions...");
      pushActivity("Generating title suggestions...");
      const data = await suggestTitles([...selectedIds]);
      setSuggestions(data.suggestions || {});
      setStatus("Suggestions ready.");
      pushActivity("Title suggestions ready.");
    } catch (err) {
      setStatus("Suggestion failed.");
      pushActivity("Title suggestions failed.");
    }
  };

  const handleSearchArt = async () => {
    if (selectedIds.size === 0) return;
    const track = tracks.find((t) => selectedIds.has(t.id));
    if (!track || !track.artist || !track.album) {
      setStatus("Select a track with artist and album filled in.");
      return;
    }
    try {
      setStatus("Searching for art...");
      pushActivity("Searching for album art...");
      const data = await searchArt(track.artist, track.album);
      setArtCandidates(data.candidates || []);
      setArtOpen(true);
      setStatus("Select art to apply.");
      pushActivity(`Art search returned ${data.candidates?.length || 0} candidates.`);
    } catch (err) {
      setStatus("Art search failed.");
      pushActivity("Art search failed.");
    }
  };

  const handleApplyArt = async (candidate: ArtCandidate) => {
    try {
      setStatus("Applying art...");
      pushActivity("Applying album art...");
      await applyArt([...selectedIds], candidate.image_url);
      setArtOpen(false);
      await refreshTracks();
      setStatus("Art applied.");
      pushActivity("Album art applied.");
    } catch (err) {
      setStatus("Art apply failed.");
      pushActivity("Album art apply failed.");
    }
  };

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const selectAll = (checked: boolean) => {
    setSelectedIds(checked ? new Set(filteredTracks.map((t) => t.id)) : new Set());
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="logo">3amcat</span>
          <span className="tagline">Offline music companion</span>
        </div>
        <div className="status">{status}</div>
      </header>
      <div className="main">
        <EditorPanel
          selectedCount={selectedIds.size}
          onScan={handleScan}
          onRefresh={() => refreshTracks()}
          onAutoMatch={async () => {
            if (selectedIds.size === 0) return;
            try {
              setStatus("Matching metadata...");
              pushActivity("Auto-matching metadata...");
              const data = await autoMatch([...selectedIds]);
              await refreshTracks();
              setStatus("Auto-match complete.");
              if (data?.results?.length) {
                data.results.forEach((result: { id: string; status: string }) => {
                  pushActivity(`Auto-match ${result.id}: ${result.status}`);
                });
              } else {
                pushActivity("Auto-match complete.");
              }
            } catch (err) {
              setStatus("Auto-match failed.");
              pushActivity("Auto-match failed.");
            }
          }}
          onCleanTitles={async () => {
            if (selectedIds.size === 0) return;
            try {
              setStatus("Cleaning titles...");
              pushActivity("Cleaning titles...");
              const data = await cleanTitles([...selectedIds]);
              await refreshTracks();
              setStatus("Clean titles complete.");
              if (data?.results?.length) {
                data.results.forEach((result: { id: string; status: string }) => {
                  pushActivity(`Clean titles ${result.id}: ${result.status}`);
                });
              } else {
                pushActivity("Clean titles complete.");
              }
            } catch (err) {
              setStatus("Clean titles failed.");
              pushActivity("Clean titles failed.");
            }
          }}
          onSuggestTitles={handleSuggestTitles}
          onSearchArt={handleSearchArt}
        />
        <LibraryView
          tracks={filteredTracks}
          selectedIds={selectedIds}
          suggestions={suggestions}
          filter={filter}
          onToggleSelect={toggleSelect}
          onSelectAll={selectAll}
          onFilterChange={(value) => {
            setFilter(value);
            refreshTracks(value);
          }}
        />
      </div>
      <div className={`activity-panel ${activityOpen ? "open" : "closed"}`}>
        <div className="activity-header">
          <span>Activity</span>
          <button onClick={() => setActivityOpen((prev) => !prev)}>
            {activityOpen ? "Minimize" : "Open"}
          </button>
        </div>
        {activityOpen ? (
          <div className="activity-body">
            {activityLog.length === 0 ? (
              <div className="activity-empty">No activity yet.</div>
            ) : (
              activityLog.map((entry, idx) => (
                <div className="activity-item" key={`${entry}-${idx}`}>
                  {entry}
                </div>
              ))
            )}
          </div>
        ) : null}
      </div>
      <ArtPicker
        open={artOpen}
        candidates={artCandidates}
        onClose={() => setArtOpen(false)}
        onSelect={handleApplyArt}
        onSearchAgain={handleSearchArt}
      />
    </div>
  );
}

export default App;
