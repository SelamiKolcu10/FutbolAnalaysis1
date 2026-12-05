/**
 * Oturum (Faz 5j): erişim anahtarı + bağlı kiracı. Saf durum deposu; kalıcılık platforma aittir
 * (web: localStorage, React Native: güvenli depo) ve `SessionPersistence` ile verilir. DOM
 * kullanmaz.
 */
import { QueryCache, QueryClient } from "@tanstack/react-query";
import { createContext, useContext, useSyncExternalStore, type ReactNode } from "react";
import { ApiError, type ApiClient } from "@nf/api-client";

export interface Session {
  apiKey: string;
  tenantId: string;
  label: string;
}

export interface SessionPersistence {
  load(): Session | null;
  save(session: Session): void;
  clear(): void;
}

export interface SessionStore {
  get(): Session | null;
  subscribe(listener: () => void): () => void;
  signIn(session: Session): void;
  signOut(): void;
}

export function createSessionStore(persistence: SessionPersistence): SessionStore {
  let current = persistence.load();
  const listeners = new Set<() => void>();
  const emit = () => listeners.forEach((l) => l());
  return {
    get: () => current,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    signIn(session) {
      current = session;
      persistence.save(session);
      emit();
    },
    signOut() {
      persistence.clear();
      if (current === null) return;
      current = null;
      emit();
    },
  };
}

/** Kalıcı olmayan depo (testler; depolamanın kapalı olduğu ortamlar). */
export function memorySessionPersistence(initial: Session | null = null): SessionPersistence {
  let stored = initial;
  return {
    load: () => stored,
    save: (s) => {
      stored = s;
    },
    clear: () => {
      stored = null;
    },
  };
}

/** Kalıcı depodan okunan değerin biçimini doğrular (eski/bozuk kayıt → oturum yok). */
export function parseSession(value: unknown): Session | null {
  const v = value as Partial<Session> | null;
  if (!v || typeof v !== "object") return null;
  const { apiKey, tenantId, label } = v;
  if (typeof apiKey !== "string" || typeof tenantId !== "string" || typeof label !== "string") return null;
  if (!apiKey) return null;
  return { apiKey, tenantId, label };
}

export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

/** Aday anahtarı `/v1/me` ile doğrular; hatayı kullanıcıya gösterilecek metne çevirir. */
export async function verifyApiKey(api: ApiClient, candidate: string): Promise<Session> {
  const apiKey = candidate.trim();
  if (!apiKey) throw new Error("Erişim anahtarını girin.");
  try {
    const me = await api.me(apiKey);
    return { apiKey, tenantId: me.tenant_id, label: me.label };
  } catch (error) {
    if (isUnauthorized(error)) throw new Error("Anahtar geçersiz veya iptal edilmiş.");
    throw error;
  }
}

const SessionContext = createContext<SessionStore | null>(null);

export function SessionProvider({ store, children }: { store: SessionStore; children: ReactNode }) {
  return <SessionContext.Provider value={store}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const store = useContext(SessionContext);
  if (!store) throw new Error("useSession, SessionProvider içinde kullanılmalı");
  const session = useSyncExternalStore(store.subscribe, store.get, store.get);
  return { session, signIn: store.signIn, signOut: store.signOut };
}

/**
 * Uygulamanın sorgu istemcisi: 4xx kalıcıdır (yeniden denenmez); herhangi bir 401 oturumu kapatır;
 * oturum değişince önbellek temizlenir (bir kiracının verisi diğerine görünmez).
 */
export function createAppQueryClient(store: SessionStore, options: { retry?: boolean } = {}): QueryClient {
  const client = new QueryClient({
    queryCache: new QueryCache({
      onError: (error) => {
        if (isUnauthorized(error)) store.signOut();
      },
    }),
    defaultOptions: {
      queries: {
        retry:
          options.retry === false
            ? false
            : (count, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 2,
        refetchOnWindowFocus: false,
      },
    },
  });
  store.subscribe(() => client.clear());
  return client;
}
