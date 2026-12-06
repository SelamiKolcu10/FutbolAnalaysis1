/**
 * Kullanıcının kapattığı rehber kutuları (ekran başına). Tarayıcı deposu kapalıysa (gizli pencere,
 * engellenmiş site verisi) yalnız bu oturumda bellekte tutulur; okuma/yazma hata fırlatmaz.
 */
const KEY = "nf.guides.dismissed";
const memory = new Set<string>();

function load(): Set<string> {
  try {
    const raw = window.localStorage.getItem(KEY);
    const ids = raw ? (JSON.parse(raw) as unknown) : [];
    return new Set([...memory, ...(Array.isArray(ids) ? ids.filter((x) => typeof x === "string") : [])]);
  } catch {
    return new Set(memory);
  }
}

function save(ids: Set<string>) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify([...ids]));
  } catch {
    // depo kapalı: bellekte kalır
  }
}

export const guideDismissals = {
  isDismissed(id: string): boolean {
    return load().has(id);
  },
  set(id: string, dismissed: boolean) {
    const ids = load();
    if (dismissed) {
      ids.add(id);
      memory.add(id);
    } else {
      ids.delete(id);
      memory.delete(id);
    }
    save(ids);
  },
};
