/** Sekme deseni klavye gezinmesi (ok tuşları döner, Home/End uçlar); diğer tuşlar `null`. */
export function rovingIndex(key: string, current: number, count: number): number | null {
  if (key === "ArrowRight") return (current + 1) % count;
  if (key === "ArrowLeft") return (current + count - 1) % count;
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  return null;
}
