import { sourceNotice, useSession, useSources } from "@nf/domain";
import { LogOut } from "lucide-react";
import { useEffect, useRef } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { SignIn } from "../components/SignIn";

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

const DERIVED = "Pas ağları, bölge payları ve rol profilleri netfootball tarafından bu veriden türetilmiştir.";

/** Oturum açıkken kiracının veri kaynaklarından (`/v1/sources`) atıf; yoksa genel açık veri atfı. */
function SourceFooter() {
  const notice = sourceNotice(useSources().data);
  if (!notice) return <StaticFooter />;
  return (
    <>
      <p>
        Veri: {notice.attributions.length > 0 ? notice.attributions.join("; ") : "kiracı veri setleri"}. {DERIVED}
      </p>
      {notice.restriction && <p className="footer__restriction">{notice.restriction}</p>}
    </>
  );
}

function StaticFooter() {
  return (
    <p>
      Veri: Wyscout açık olay verisi, 2017/18 (Pappalardo ve ark., 2019, CC BY 4.0). {DERIVED}
    </p>
  );
}

export function AppShell() {
  const { session, signOut } = useSession();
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
            <span className="wordmark__text">netfootball</span>
          </NavLink>
          {session && (
            <>
              <nav className="topnav" aria-label="Ana menü">
                <NavLink to="/" end>
                  Analiz
                </NavLink>
                <NavLink to="/takimlar">Takımlar</NavLink>
                <NavLink to="/sozluk">Sözlük</NavLink>
              </nav>
              <div className="session">
                <span className="session__label" title={`Kiracı: ${session.tenantId}`}>
                  {session.label}
                </span>
                <button type="button" className="btn btn--ghost session__out" onClick={signOut} aria-label="Çıkış yap">
                  <LogOut aria-hidden="true" />
                  <span className="session__out-text">Çıkış</span>
                </button>
              </div>
            </>
          )}
        </div>
      </header>
      <main id="main" ref={mainRef} tabIndex={-1} className="main" style={{ outline: "none" }}>
        {/* Oturum yoksa adres korunur: girişten sonra derin bağlantı açılır. */}
        <div className="page">{session ? <Outlet /> : <SignIn />}</div>
      </main>
      <footer className="footer">
        <div className="footer__inner">
          {session ? <SourceFooter /> : <StaticFooter />}
        </div>
      </footer>
    </div>
  );
}
