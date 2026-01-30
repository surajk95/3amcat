import { useState } from "react";
import "./EditorPanel.css";

type Props = {
  selectedCount: number;
  onScan: (paths: string[], rescan: boolean) => void;
  onRefresh: () => void;
  onSuggestTitles: () => void;
  onSearchArt: () => void;
  onAutoMatch: () => void;
  onCleanTitles: () => void;
};

export function EditorPanel({
  selectedCount,
  onScan,
  onRefresh,
  onSuggestTitles,
  onSearchArt,
  onAutoMatch,
  onCleanTitles,
}: Props) {
  const [pathsInput, setPathsInput] = useState("");
  const [rescan, setRescan] = useState(false);

  const handleScan = () => {
    const paths = pathsInput
      .split("\n")
      .map((p) => p.trim())
      .filter(Boolean);
    onScan(paths, rescan);
  };

  return (
    <aside className="editor-panel">
      <div className="panel-section">
        <h2>Library</h2>
        <textarea
          placeholder="Add folders (one path per line)"
          value={pathsInput}
          onChange={(e) => setPathsInput(e.target.value)}
        />
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={rescan}
            onChange={(e) => setRescan(e.target.checked)}
          />
          Force rescan
        </label>
        <button className="primary" onClick={handleScan}>
          Scan Library
        </button>
        <button className="ghost" onClick={onRefresh}>
          Refresh List
        </button>
      </div>

      <div className="panel-section">
        <h2>Auto Metadata</h2>
        <button className="primary" disabled={selectedCount === 0} onClick={onAutoMatch}>
          Auto-match metadata
        </button>
        <button className="ghost" disabled={selectedCount === 0} onClick={onSuggestTitles}>
          Suggest from filename
        </button>
        <button className="ghost" disabled={selectedCount === 0} onClick={onCleanTitles}>
          Clean titles
        </button>
      </div>

      <div className="panel-section">
        <h2>Album Art</h2>
        <button className="primary" disabled={selectedCount === 0} onClick={onSearchArt}>
          Find Art for Selection
        </button>
      </div>
    </aside>
  );
}
