import "./ArtPicker.css";
import type { ArtCandidate } from "../services/api";

type Props = {
  open: boolean;
  candidates: ArtCandidate[];
  onClose: () => void;
  onSelect: (candidate: ArtCandidate) => void;
  onSearchAgain: () => void;
};

export function ArtPicker({ open, candidates, onClose, onSelect, onSearchAgain }: Props) {
  if (!open) return null;

  return (
    <div className="artpicker-backdrop">
      <div className="artpicker">
        <div className="artpicker-header">
          <h2>Select Album Art</h2>
          <button onClick={onClose}>Close</button>
        </div>
        <div className="artpicker-grid">
          {candidates.map((c) => (
            <button key={`${c.provider}-${c.image_url}`} onClick={() => onSelect(c)}>
              <img src={c.thumb_url} alt={c.title} />
              <span>{c.title}</span>
              <small>{c.provider}</small>
            </button>
          ))}
        </div>
        <div className="artpicker-actions">
          <button className="ghost" onClick={onSearchAgain}>
            Search Again
          </button>
        </div>
      </div>
    </div>
  );
}
