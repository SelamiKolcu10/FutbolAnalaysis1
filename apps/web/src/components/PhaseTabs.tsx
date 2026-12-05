import type { PhaseGroup } from "@nf/api-client";
import { phaseHelp, phaseLabel } from "@nf/domain";
import { useRef, type KeyboardEvent } from "react";

export const PHASES: PhaseGroup[] = ["in_possession", "out_of_possession", "set_piece"];

export function parsePhase(value: string | null): PhaseGroup {
  return PHASES.includes(value as PhaseGroup) ? (value as PhaseGroup) : "in_possession";
}

interface Props {
  value: PhaseGroup;
  onChange: (p: PhaseGroup) => void;
  controls: string; // ilgili içerik bölgesinin kimliği
}

/** Faz grubu seçimi: sekme deseni (ok tuşları, Home/End). */
export function PhaseTabs({ value, onChange, controls }: Props) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const onKey = (ev: KeyboardEvent) => {
    const i = PHASES.indexOf(value);
    const next =
      ev.key === "ArrowRight" ? (i + 1) % PHASES.length
      : ev.key === "ArrowLeft" ? (i + PHASES.length - 1) % PHASES.length
      : ev.key === "Home" ? 0
      : ev.key === "End" ? PHASES.length - 1
      : null;
    if (next === null) return;
    ev.preventDefault();
    onChange(PHASES[next]!);
    refs.current[next]?.focus();
  };
  return (
    <div className="phase-tabs">
      <div className="segmented" role="tablist" aria-label="Oyun fazı" onKeyDown={onKey}>
        {PHASES.map((p, i) => (
          <button
            key={p}
            ref={(el) => {
              refs.current[i] = el;
            }}
            type="button"
            role="tab"
            aria-selected={p === value}
            aria-controls={controls}
            tabIndex={p === value ? 0 : -1}
            onClick={() => onChange(p)}
          >
            {phaseLabel(p)}
          </button>
        ))}
      </div>
      <p className="phase-tabs__help">{phaseHelp(value)}</p>
    </div>
  );
}
