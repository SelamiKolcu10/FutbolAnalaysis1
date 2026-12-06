import { ApiError } from "@nf/api-client";
import { AlertTriangle, Inbox, RotateCw, SearchX } from "lucide-react";
import type { ReactNode } from "react";

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const notFound = error instanceof ApiError && error.status === 404;
  const message = error instanceof Error ? error.message : "Beklenmeyen bir hata oluştu.";
  return (
    <div className="state state--error" role="alert">
      {notFound ? <SearchX aria-hidden="true" /> : <AlertTriangle aria-hidden="true" />}
      <h2 className="state__title">{notFound ? "Bulunamadı" : "Veri yüklenemedi"}</h2>
      <p className="state__detail">{message}</p>
      {onRetry && !notFound && (
        <button type="button" className="btn btn--secondary" onClick={onRetry}>
          <RotateCw aria-hidden="true" /> Tekrar dene
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="state">
      <Inbox aria-hidden="true" />
      <h2 className="state__title">{title}</h2>
      {children && <div className="state__detail">{children}</div>}
    </div>
  );
}

export function Skeleton({ height, width = "100%" }: { height: number | string; width?: number | string }) {
  return <div className="skeleton" style={{ height, width }} aria-hidden="true" />;
}

/** Sayfa iskeleti: başlık + saha + yan liste; yükleme sırasında düzen kaymasını önler. */
export function PageSkeleton() {
  return (
    <div aria-busy="true" aria-label="Yükleniyor">
      <span className="visually-hidden" role="status">
        Yükleniyor…
      </span>
      <div className="page-head">
        <div style={{ display: "grid", gap: 12 }}>
          <Skeleton height={12} width={160} />
          <Skeleton height={44} width="min(420px, 80%)" />
        </div>
      </div>
      <div className="split">
        <Skeleton height="min(60vw, 520px)" />
        <Skeleton height={420} />
      </div>
    </div>
  );
}
