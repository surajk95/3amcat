import "./LibraryView.css";
import type { Track } from "../services/api";

type Props = {
  tracks: Track[];
  selectedIds: Set<string>;
  suggestions: Record<string, string>;
  filter: "all" | "processed" | "unprocessed";
  onToggleSelect: (id: string) => void;
  onSelectAll: (checked: boolean) => void;
  onFilterChange: (value: "all" | "processed" | "unprocessed") => void;
};

export function LibraryView({
  tracks,
  selectedIds,
  suggestions,
  filter,
  onToggleSelect,
  onSelectAll,
  onFilterChange,
}: Props) {
  const allChecked = tracks.length > 0 && tracks.every((t) => selectedIds.has(t.id));
  return (
    <section className="library">
      <div className="library-header">
        <div className="library-filters">
          <button
            className={filter === "all" ? "active" : ""}
            onClick={() => onFilterChange("all")}
          >
            All
          </button>
          <button
            className={filter === "unprocessed" ? "active" : ""}
            onClick={() => onFilterChange("unprocessed")}
          >
            Needs Fix
          </button>
          <button
            className={filter === "processed" ? "active" : ""}
            onClick={() => onFilterChange("processed")}
          >
            Processed
          </button>
        </div>
        <div className="library-count">
          {tracks.length} track{tracks.length === 1 ? "" : "s"}
        </div>
      </div>
      <div className="library-table">
        <div className="library-row header">
          <div className="cell select">
            <input
              type="checkbox"
              checked={allChecked}
              onChange={(e) => onSelectAll(e.target.checked)}
            />
          </div>
          <div className="cell title">Title</div>
          <div className="cell artist">Artist</div>
          <div className="cell album">Album</div>
          <div className="cell year">Year</div>
          <div className="cell status">Status</div>
        </div>
        {tracks.map((track) => (
          <div className="library-row" key={track.id}>
            <div className="cell select">
              <input
                type="checkbox"
                checked={selectedIds.has(track.id)}
                onChange={() => onToggleSelect(track.id)}
              />
            </div>
            <div className="cell title">
              <div className="primary">{track.title || track.filename}</div>
              <div className="tertiary">{track.filename}</div>
              {suggestions[track.id] ? (
                <div className="secondary">Suggested: {suggestions[track.id]}</div>
              ) : null}
            </div>
            <div className="cell artist">{track.artist || "-"}</div>
            <div className="cell album">{track.album || "-"}</div>
            <div className="cell year">{track.year || "-"}</div>
            <div className={`cell status ${track.processed ? "done" : "todo"}`}>
              {track.processed ? "Processed" : "Needs Fix"}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
