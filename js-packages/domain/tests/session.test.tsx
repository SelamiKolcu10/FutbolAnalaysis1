// @vitest-environment jsdom
import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { ApiError, type ApiClient } from "@nf/api-client";
import {
  SessionProvider,
  createAppQueryClient,
  createSessionStore,
  isUnauthorized,
  memorySessionPersistence,
  parseSession,
  useSession,
  verifyApiKey,
  type Session,
} from "../src";

const A: Session = { apiKey: "nf_a", tenantId: "club_a", label: "A analist" };

describe("oturum deposu", () => {
  it("kalıcı oturumla başlar; giriş/çıkış kaydeder ve dinleyicileri uyarır", () => {
    const persistence = memorySessionPersistence(A);
    const store = createSessionStore(persistence);
    expect(store.get()).toEqual(A);
    const listener = vi.fn();
    const unsubscribe = store.subscribe(listener);
    store.signOut();
    expect(store.get()).toBeNull();
    expect(persistence.load()).toBeNull();
    const B = { ...A, apiKey: "nf_b" };
    store.signIn(B);
    expect(persistence.load()).toEqual(B);
    expect(listener).toHaveBeenCalledTimes(2);
    unsubscribe();
    store.signOut();
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it("zaten çıkışta iken signOut dinleyiciyi uyarmaz", () => {
    const store = createSessionStore(memorySessionPersistence(null));
    const listener = vi.fn();
    store.subscribe(listener);
    store.signOut();
    expect(listener).not.toHaveBeenCalled();
  });

  it("useSession oturum değişiminde yeniden çizer", () => {
    const store = createSessionStore(memorySessionPersistence(null));
    const wrapper = ({ children }: { children: ReactNode }) => (
      <SessionProvider store={store}>{children}</SessionProvider>
    );
    const { result } = renderHook(() => useSession(), { wrapper });
    expect(result.current.session).toBeNull();
    act(() => result.current.signIn(A));
    expect(result.current.session).toEqual(A);
    act(() => result.current.signOut());
    expect(result.current.session).toBeNull();
  });
});

describe("anahtar doğrulama", () => {
  it("anahtarı kırpar, /v1/me ile doğrular ve oturuma çevirir", async () => {
    const me = vi.fn(async () => ({ tenant_id: "club_a", label: "A analist" }));
    const session = await verifyApiKey({ me } as unknown as ApiClient, "  nf_a \n");
    expect(me).toHaveBeenCalledWith("nf_a");
    expect(session).toEqual(A);
  });

  it("boş anahtarı istek atmadan reddeder; 401 okunur mesaja çevrilir", async () => {
    const me = vi.fn(async () => {
      throw new ApiError(401, "erişim anahtarı geçersiz veya iptal edilmiş");
    });
    const api = { me } as unknown as ApiClient;
    await expect(verifyApiKey(api, "   ")).rejects.toThrow("Erişim anahtarını girin.");
    expect(me).not.toHaveBeenCalled();
    await expect(verifyApiKey(api, "nf_x")).rejects.toThrow("Anahtar geçersiz veya iptal edilmiş.");
  });

  it("parseSession bozuk veya eski kaydı reddeder", () => {
    expect(parseSession(A)).toEqual(A);
    expect(parseSession({ ...A, extra: 1 })).toEqual(A);
    for (const bad of [null, "nf_a", { tenantId: "club_a" }, { ...A, apiKey: "" }, { ...A, label: 3 }]) {
      expect(parseSession(bad)).toBeNull();
    }
  });

  it("isUnauthorized yalnızca 401 ApiError için doğrudur", () => {
    expect(isUnauthorized(new ApiError(401, "x"))).toBe(true);
    expect(isUnauthorized(new ApiError(404, "x"))).toBe(false);
    expect(isUnauthorized(new Error("x"))).toBe(false);
  });
});

describe("uygulama sorgu istemcisi", () => {
  it("401 oturumu kapatır, oturum değişimi önbelleği temizler; 404 oturumu bozmaz", async () => {
    const store = createSessionStore(memorySessionPersistence(A));
    const qc = createAppQueryClient(store, { retry: false });
    qc.setQueryData(["teams"], ["kulüp A verisi"]);
    await qc
      .fetchQuery({ queryKey: ["x"], queryFn: () => Promise.reject(new ApiError(404, "yok")) })
      .catch(() => undefined);
    expect(store.get()).toEqual(A);
    await qc
      .fetchQuery({ queryKey: ["y"], queryFn: () => Promise.reject(new ApiError(401, "anahtar")) })
      .catch(() => undefined);
    expect(store.get()).toBeNull();
    expect(qc.getQueryData(["teams"])).toBeUndefined();
  });
});
