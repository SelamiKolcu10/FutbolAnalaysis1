import type { League } from "@nf/domain";
import { useRef, type KeyboardEvent } from "react";
import { rovingIndex } from "./tabs";

interface Props {
  leagues: League[];
  value: string | null; // seçili lig kimliği; null = tüm ligler
  onChange: (competitionId: string | null) => void;
  controls: string; // takım listesinin kimliği
}

/** Lig seçimi: "Tüm ligler" + her lig, sekme deseni (ok tuşları, Home/End). */
export function LeagueTabs({ leagues, value, onChange, controls }: Props) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const options: { id: string | null; label: string }[] = [
    { id: null, label: "Tüm ligler" },
    ...leagues.map((l) => ({ id: l.competition_id, label: l.label })),
  ];
  const onKey = (ev: KeyboardEvent) => {
    const next = rovingIndex(ev.key, options.findIndex((o) => o.id === value), options.length);
    if (next === null) return;
    ev.preventDefault();
    onChange(options[next]!.id);
    refs.current[next]?.focus();
  };
  return (
    <div className="segmented segmented--fit" role="tablist" aria-label="Lig" onKeyDown={onKey}>
      {options.map((o, i) => (
        <button
          key={o.id ?? "all"}
          ref={(el) => {
            refs.current[i] = el;
          }}
          type="button"
          role="tab"
          aria-selected={o.id === value}
          aria-controls={controls}
          tabIndex={o.id === value ? 0 : -1}
          onClick={() => onChange(o.id)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
