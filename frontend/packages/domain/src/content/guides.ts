/**
 * Ekran rehberleri ve analiz yolları (web + mobil). Metinde `[[kimlik]]` ya da `[[kimlik|metin]]`
 * sözlük terimini işaretler; arayüz bunu açılır tanıma çevirir (`parseRichText`).
 * Rotalar burada değil: ekran kimliği (`ScreenId`) verilir, her uygulama kendi adresine çevirir.
 */

export type ScreenId = "home" | "teams" | "team" | "player" | "scenario" | "report" | "matches" | "match" | "glossary";

export interface NextStep {
  label: string;
  screen: ScreenId;
}

export interface Guide {
  says: string; // "Bu ekran ne söylüyor?"
  howToRead: string[]; // nasıl okunur (madde madde)
  next: NextStep[]; // sıradaki adım
}

export const guides: Partial<Record<ScreenId, Guide>> = {
  teams: {
    says: "Analiz edilebilen tüm takımlar, lig lig. Bir takım seçince onun [[pass-network|pas ağı]] ve oyuncu rolleri açılır.",
    howToRead: [
      "Üstteki sekmelerle ligi daraltın ya da adıyla arayın.",
      "Oyuncu sayısı, sezonda yeterli süre alıp profili çıkarılan oyunculardır.",
    ],
    next: [{ label: "Analiz yolları", screen: "home" }],
  },
  team: {
    says: "Takımın topu kimler üzerinden dolaştırdığı. Büyük düğüm oyunu kuran oyuncu, kalın çizgi en sık pas bağlantısıdır.",
    howToRead: [
      "Düğüm boyutu [[pagerank|oyun kurmadaki ağırlık]]; konum oyuncunun ortalama temas noktası.",
      "Sekmelerle [[phase-group|faz]] değiştirin: aynı oyuncu hücumda ve savunmada farklı rol oynar.",
      "Bir oyuncuya dokunun: bağlantıları vurgulanır, sağda kısa rol kartı açılır.",
      "Sağdaki liste oyun kurmadaki ağırlığa göre sıralıdır; kart simgesi oyuncunun tam profilini açar.",
    ],
    next: [
      { label: "Rakip raporu", screen: "report" },
      { label: "Giderse ne olur?", screen: "scenario" },
      { label: "Maçlar", screen: "matches" },
    ],
  },
  player: {
    says: "Oyuncunun sahadaki gerçek rolü: nerede topla buluşuyor, ağda ne kadar merkezi, takımında kaçıncı sırada.",
    howToRead: [
      "Isı haritası [[zone-share|bölge paylarını]] gösterir; kâğıttaki mevkiden çok gerçek rolü anlatır.",
      "Her şerit bir göstergedir; işaret oyuncunun takımı içindeki yerini gösterir.",
      "[[xt|xT]] topu tehlikeli bölgeye taşıma katkısıdır, gol katkısı değildir.",
      "Alttaki [[similar-role|benzer roller]] aynı işi yapan oyunculardır; güven rozetine bakın.",
    ],
    next: [
      { label: "Takımın pas ağı", screen: "team" },
      { label: "Bu oyuncu giderse?", screen: "scenario" },
    ],
  },
  scenario: {
    says: "Bir oyuncu sakatlanır, cezalı kalır ya da satılırsa takımın oyunu ne kadar bozulur ve yerine kim oynar.",
    howToRead: [
      "Liste [[irreplaceability|vazgeçilmezliğe]] göre sıralıdır: en üstteki oyuncu çıkınca ağ en çok zayıflar.",
      "Yapısal etki ağdan hesaplanır; gerçekleşen etki oyuncunun gerçekten oynamadığı maçlardan gelir.",
      "Hücum / Savunma sekmesi pas ağıyla [[press-chain|pres zinciri]] arasında geçer.",
      "'Yerine kim oynar?' bölümü [[replacement|olası yedeği]] ve geçmişte gerçekten oynayanı gösterir.",
    ],
    next: [
      { label: "Takımın pas ağı", screen: "team" },
      { label: "Rakip raporu", screen: "report" },
    ],
  },
  report: {
    says: "Rakibi tek sayfada tanıyın: oyunu kim kuruyor, tehlike kimden geliyor, presi kim başlatıyor, kim çıkarsa takım bocalar.",
    howToRead: [
      "'Oyunu kuranlar' [[pagerank|oyun kurmada]] en ağır oyunculardır: bunları kapatmak topun dolaşımını keser.",
      "'Tehlike' [[xt|xT]] üretenlerdir: topu son üçte bire kim taşıyor.",
      "Bağımlılık bölümü takımın en çok yaslandığı oyuncuyu ve [[replacement|olası yedeğini]] gösterir.",
      "Her başlık sezon özetidir; tek maçta farklı görünebilir, maç raporlarıyla kontrol edin.",
    ],
    next: [
      { label: "Maçlar", screen: "matches" },
      { label: "Pas ağı", screen: "team" },
    ],
  },
  matches: {
    says: "Takımın raporlu maçları. Her maçta takım kendi sezon normaliyle karşılaştırılır; olağan dışı maçlar işaretlidir.",
    howToRead: [
      "'Dikkat çeken' sayısı, [[z-score|sezon normalinden]] belirgin sapan gösterge sayısıdır.",
      "Bir maça dokunun: ne farklıydı, kim öne çıktı, maç içinde nasıl aktı.",
    ],
    next: [{ label: "Rakip raporu", screen: "report" }],
  },
  match: {
    says: "Bu maçta iki takım kendi alışkanlıklarından ne kadar saptı ve oyun dakikalar içinde nasıl aktı.",
    howToRead: [
      "Her gösterge takımın kendi sezon ortalamasına göre [[z-score|z değeri]] ile verilir; |z| ≥ 1,5 dikkat çeker.",
      "Öne çıkanlar maçta en çok [[xt|xT]] üreten oyunculardır.",
      "[[in-match-flow|Maç içi akış]] 15 dakikalık dönemlerde kontrolün nerede değiştiğini gösterir.",
    ],
    next: [
      { label: "Maç listesi", screen: "matches" },
      { label: "Rakip raporu", screen: "report" },
    ],
  },
};

export type PathId = "rakip" | "senaryo" | "mac" | "benzer";

export interface AnalysisPath {
  id: PathId;
  title: string;
  question: string;
  steps: string[];
  screen: ScreenId; // takım seçilince açılan ekran
}

export const analysisPaths: AnalysisPath[] = [
  {
    id: "rakip",
    title: "Rakibi tanı",
    question: "Oyunu kim kuruyor, tehlike nereden geliyor, kimi kapatmalı?",
    steps: ["Takımı seç", "Rakip raporu", "Pas ağı"],
    screen: "report",
  },
  {
    id: "senaryo",
    title: "Oyuncu giderse ne olur?",
    question: "Sakatlık, ceza ya da satışta yapı nasıl bozulur, yerine kim oynar?",
    steps: ["Takımı seç", "Oyuncuyu seç", "Etki + yedek"],
    screen: "scenario",
  },
  {
    id: "mac",
    title: "Maçı incele",
    question: "Sezon normaline göre ne farklıydı, maç içinde nasıl aktı?",
    steps: ["Takımı seç", "Maçı seç", "Maç raporu"],
    screen: "matches",
  },
  {
    id: "benzer",
    title: "Benzer oyuncu bul",
    question: "Aynı rolü oynayanlar kimler: kendi liginde ve diğer liglerde?",
    steps: ["Takımı seç", "Oyuncuyu seç", "Benzer roller"],
    screen: "team",
  },
];

export function findPath(id: string | null | undefined): AnalysisPath | undefined {
  return analysisPaths.find((p) => p.id === id);
}

/** `[[kimlik]]` / `[[kimlik|metin]]` işaretli metni parçalara ayırır. */
export type RichPart = { text: string } | { term: string; text: string };

export function parseRichText(src: string, termLabel: (id: string) => string = (id) => id): RichPart[] {
  const out: RichPart[] = [];
  const re = /\[\[([a-z0-9-]+)(?:\|([^\]]+))?\]\]/g;
  let last = 0;
  for (const m of src.matchAll(re)) {
    if (m.index > last) out.push({ text: src.slice(last, m.index) });
    out.push({ term: m[1]!, text: m[2] ?? termLabel(m[1]!) });
    last = m.index + m[0].length;
  }
  if (last < src.length) out.push({ text: src.slice(last) });
  return out;
}
