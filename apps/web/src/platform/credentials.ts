/**
 * Oturumun web kalıcılığı (localStorage). Mobilde aynı arayüz güvenli depoyla verilir. Depolama
 * kapalıysa (gizli pencere, engellenmiş site verisi) oturum yalnızca bu sekmede yaşar.
 */
import { parseSession, type SessionPersistence } from "@nf/domain";

const STORAGE_KEY = "nf.session";

export const localSessionPersistence: SessionPersistence = {
  load() {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      return raw ? parseSession(JSON.parse(raw)) : null;
    } catch {
      return null;
    }
  },
  save(session) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    } catch {
      // depolama kapalı: oturum bellekte kalır
    }
  },
  clear() {
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // depolama kapalı: silinecek kayıt yok
    }
  },
};
