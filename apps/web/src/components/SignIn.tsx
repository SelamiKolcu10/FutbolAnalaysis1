import { useApi, useSession, verifyApiKey } from "@nf/domain";
import { AlertTriangle, ArrowRight, KeyRound, Loader2 } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";

/** Giriş: kulübe verilen erişim anahtarı `/v1/me` ile doğrulanır; kiracı anahtardan gelir. */
export function SignIn() {
  const api = useApi();
  const { signIn } = useSession();
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      signIn(await verifyApiKey(api, value)); // başarıda bu bileşen kaldırılır
    } catch (err) {
      setError(err instanceof Error ? err.message : "Giriş yapılamadı.");
      setPending(false);
      inputRef.current?.focus();
    }
  }

  const described = error ? "api-key-error" : "api-key-help";
  return (
    <section className="signin" aria-labelledby="signin-title">
      <div className="signin__intro">
        <p className="eyebrow">Kulüp erişimi</p>
        <h1 id="signin-title" className="display">
          Giriş
        </h1>
        <p className="meta signin__lede">
          Kulübünüze verilen erişim anahtarını girin. Panel yalnızca bu anahtarın bağlı olduğu kulübün
          sonuçlarını gösterir.
        </p>
      </div>

      <form className="signin__form panel" onSubmit={submit} noValidate>
        <div className="field">
          <label htmlFor="api-key">Erişim anahtarı</label>
          <div className="input">
            <KeyRound aria-hidden="true" />
            <input
              id="api-key"
              ref={inputRef}
              type="password"
              autoComplete="off"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              placeholder="nf_…"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              aria-invalid={error ? true : undefined}
              aria-describedby={described}
            />
          </div>
          {error ? (
            <p id="api-key-error" className="field__error" role="alert">
              <AlertTriangle aria-hidden="true" />
              {error}
            </p>
          ) : (
            <p id="api-key-help" className="field__help">
              Anahtar bu tarayıcıda saklanır. Ortak bir bilgisayardaysanız işiniz bitince çıkış yapın.
            </p>
          )}
        </div>
        <button type="submit" className="btn btn--primary signin__submit" disabled={pending}>
          {pending ? (
            <>
              <Loader2 className="spin" aria-hidden="true" /> Doğrulanıyor…
            </>
          ) : (
            <>
              Giriş yap <ArrowRight aria-hidden="true" />
            </>
          )}
        </button>
        <p className="field__help">Anahtarınız yoksa netfootball yöneticinizden isteyin.</p>
      </form>
    </section>
  );
}
