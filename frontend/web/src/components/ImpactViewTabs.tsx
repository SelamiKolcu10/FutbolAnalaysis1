import { IMPACT_VIEWS, impactViewHelp, impactViewLabel, type ImpactView } from "@nf/domain";
import { useRef, type KeyboardEvent } from "react";
import { rovingIndex } from "./tabs";

interface Props {
  value: ImpactView;
  onChange: (v: ImpactView) => void;
  controls: string; // ilgili içerik bölgesinin kimliği
}

/** Senaryo görünümü (hücum: pas ağı / savunma: pres zinciri): `PhaseTabs` ile aynı sekme deseni. */
export function ImpactViewTabs({ value, onChange, controls }: Props) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const onKey = (ev: KeyboardEvent) => {
    const next = rovingIndex(ev.key, IMPACT_VIEWS.indexOf(value), IMPACT_VIEWS.length);
    if (next === null) return;
    ev.preventDefault();
    onChange(IMPACT_VIEWS[next]!);
    refs.current[next]?.focus();
  };
  return (
    <div className="phase-tabs">
      <div className="segmented segmented--fit" role="tablist" aria-label="Senaryo görünümü" onKeyDown={onKey}>
        {IMPACT_VIEWS.map((v, i) => (
          <button
            key={v}
            ref={(el) => {
              refs.current[i] = el;
            }}
            type="button"
            role="tab"
            aria-selected={v === value}
            aria-controls={controls}
            tabIndex={v === value ? 0 : -1}
            onClick={() => onChange(v)}
          >
            {impactViewLabel(v)}
          </button>
        ))}
      </div>
      <p className="phase-tabs__help">{impactViewHelp(value)}</p>
    </div>
  );
}
