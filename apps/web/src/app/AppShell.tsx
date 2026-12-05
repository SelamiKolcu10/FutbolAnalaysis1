import { useEffect, useRef } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { config } from "../platform/config";

function Mark() {
  return (
    <svg className="wordmark__mark" viewBox="0 0 22 22" aria-hidden="true">
      <path d="M5 16 11 5l6 11z" fill="none" stroke="var(--color-accent)" strokeWidth="1.75" strokeLinejoin="round" />
      <circle cx="5" cy="16" r="2.6" fill="var(--color-ink)" />
      <circle cx="11" cy="5" r="2.6" fill="var(--color-ink)" />
      <circle cx="17" cy="16" r="2.6" fill="var(--color-ink)" />
    </svg>
  );
}

export function AppShell() {
  const { pathname } = useLocation();
  const mainRef = useRef<HTMLElement>(null);
  const first = useRef(true);

  // Rota değişiminde odak ana içeriğe taşınır (ekran okuyucu kullanıcıları için).
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    mainRef.current?.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        İçeriğe geç
      </a>
      <header className="topbar">
        <div className="topbar__inner">
          <NavLink to="/" className="wordmark" aria-label="netfootball ana sayfa">
            <Mark />
            netfootball
          </NavLink>
          <nav className="topnav" aria-label="Ana menü">
            <NavLink to="/" end>
              Takımlar
            </NavLink>
          </nav>
          <span className="tenant" title="Kiracı">
            {config.tenantId}
          </span>
        </div>
      </header>
      <main id="main" ref={mainRef} tabIndex={-1} className="main" style={{ outline: "none" }}>
        <div className="page">
          <Outlet />
        </div>
      </main>
      <footer className="footer">
        <div className="footer__inner">
          <p>
            Veri: Wyscout açık olay verisi, 2017/18 (Pappalardo ve ark., 2019, CC BY 4.0). Pas ağları, bölge
            payları ve rol profilleri netfootball tarafından bu veriden türetilmiştir.
          </p>
        </div>
      </footer>
    </div>
  );
}
