/** Terim sözlüğü: analistin bilmediği ağ/analitik kavramları futbol diliyle (web + mobil). */

export interface GlossaryEntry {
  id: string;
  term: string;
  short: string; // açılır tanım (tek cümle)
  long: string; // sözlük sayfası (nasıl yorumlanır, sınırları)
}

export const glossary: GlossaryEntry[] = [
  {
    id: "pass-network",
    term: "Pas ağı",
    short: "Oyuncuların birbirine ne sıklıkla pas verdiğini gösteren harita; düğüm oyuncu, çizgi pas bağlantısıdır.",
    long: "Her oyuncu sahada ortalama temas konumuna yerleştirilir. Çizgi kalınlaştıkça iki oyuncu arasında sezon boyunca daha çok pas vardır. Ağ, takımın topu hangi hatlardan ve kimler üzerinden taşıdığını tek bakışta gösterir; tek maçın değil, sezonun özetidir.",
  },
  {
    id: "pagerank",
    term: "PageRank (oyun kurma)",
    short: "Topun ne kadar sık bu oyuncudan geçtiğini, önemli oyunculardan gelen pasları daha ağır sayarak ölçer.",
    long: "Google'ın sayfa sıralama yöntemi pas ağına uygulanır: önemli oyunculardan pas alan oyuncu da önemli sayılır. Yüksek değer = takımın oyununun içinden geçtiği oyuncu (genelde oyun kurucu orta saha veya oyun kuran stoper). Gol katkısı ölçmez; topun dolaşımındaki merkeziliği ölçer.",
  },
  {
    id: "betweenness",
    term: "Ara bağlantı (betweenness)",
    short: "Oyuncunun takım arkadaşları arasındaki en kısa pas yollarının ne kadarında köprü olduğu.",
    long: "Yüksekse oyuncu iki bölgeyi (ör. savunma ile hücum) birbirine bağlayan köprüdür; bu oyuncu kapatılınca top akışı kopabilir. Rakip analizinde 'kimi kapatmalı?' sorusunun ilk adayıdır.",
  },
  {
    id: "xt",
    term: "xT (beklenen tehdit)",
    short: "Topu daha tehlikeli bir bölgeye taşıyarak takımın gol olasılığını ne kadar artırdığı.",
    long: "Saha bölgelere ayrılır; her bölgenin 'buradan gol çıkma olasılığı' sezon verisinden hesaplanır. Pas veya top sürme topu düşük değerli bölgeden yüksek değerliye taşıyınca oyuncu fark kadar xT kazanır. Şut kalitesini (xG) değil, golden önceki ilerletmeyi ölçer. Maç başına (90 dk) verilir.",
  },
  {
    id: "zone-share",
    term: "Bölge payı",
    short: "Oyuncunun topla temaslarının sahanın hangi bölgelerinde yoğunlaştığı (ısı haritası).",
    long: "Saha 6 × 4 ızgaraya bölünür; her hücre oyuncunun aksiyonlarının yüzde kaçının orada olduğunu gösterir. Kâğıttaki mevkiden çok gerçek rolü gösterir: kanada açılan bir stoper veya içeri kat eden bir kanat burada görünür.",
  },
  {
    id: "phase-group",
    term: "Oyun fazı",
    short: "Hücum (topa sahipken), savunma (rakip sahipken) ve duran top; her faz ayrı analiz edilir.",
    long: "Aynı oyuncu hücumda oyun kurucu, savunmada pres başlatıcı olabilir. Bu yüzden ağlar ve profiller faz faz hesaplanır; sekmeler arasında geçerek oyuncunun rolünün nasıl değiştiğini görebilirsiniz.",
  },
  {
    id: "press-chain",
    term: "Pres zinciri",
    short: "Rakip topa sahipken oyuncuların art arda baskıya çıkarak oluşturduğu savunma bağlantısı.",
    long: "Bir oyuncu rakibe baskı yapar, kısa süre içinde başka bir takım arkadaşı topu alan rakibe çıkar: bu iki oyuncu arasında bir pres bağlantısı oluşur. Ağ, takımın presi kimler üzerinden organize ettiğini gösterir. Sezonda takım başına birkaç düzine zincir olduğu için sayılar seyrektir; tek maçtan yorum yapmayın.",
  },
  {
    id: "irreplaceability",
    term: "Vazgeçilmezlik",
    short: "Oyuncu kadrodan çıkarılınca takımın pas ağının ne kadar zayıfladığı.",
    long: "Oyuncu ağdan çıkarılır, ağ yeniden hesaplanır ve bağlantı, akış gibi göstergelerdeki düşüş ölçülür (yapısal etki). Oyuncu gerçekten oynamadığı maçlar varsa takımın o maçlardaki performansı da karşılaştırılır (gerçekleşen etki). Hiç maç kaçırmayan oyuncuda gerçekleşen etki ölçülemez; bu yapısal etkinin yanlış olduğu anlamına gelmez.",
  },
  {
    id: "replacement",
    term: "Olası yedek",
    short: "Oyuncu yoksa teknik ekibin en büyük olasılıkla kimi oynatacağı: aynı mevki, son maçlarda süre almış.",
    long: "İlk 11 dışından, aynı mevkide ve son 5 maçta oynamış oyuncular süreye göre sıralanır. Geçmiş sezonda bu kural, gerçekte oynayan yedeği ilk 3 adayda %87 oranında yakaladı. Bir öneri değil, beklentidir.",
  },
  {
    id: "similar-role",
    term: "Benzer rol",
    short: "Sahada aynı işi yapan oyuncular: benzer bölgeler, benzer ağ konumu, benzer aksiyon karışımı.",
    long: "Oyuncunun bölge payları, ağdaki merkeziliği ve aksiyon profili diğer oyuncularla karşılaştırılır. Benzerlik isim veya piyasa değeri değil, rol benzerliğidir. Hücum fazında güvenilirlik iyi, savunmada zayıftır; listedeki güven rozetine bakın.",
  },
  {
    id: "z-score",
    term: "Sezon normaline göre sapma (z)",
    short: "Bu maçtaki değerin takımın sezon ortalamasından kaç standart sapma uzak olduğu.",
    long: "z = 0 takımın tipik maçı demektir. |z| ≥ 1,5 olan göstergeler 'dikkat çeken' olarak işaretlenir: takım o maçta kendi alışkanlığından belirgin şekilde farklı oynamıştır. Rakiple değil, takımın kendisiyle karşılaştırmadır.",
  },
  {
    id: "synergy",
    term: "En çok etkileşen ikililer",
    short: "Sezon boyunca birbiriyle en çok pas ve pres bağlantısı kuran oyuncu çiftleri.",
    long: "Mevkilerinden beklenenin üzerinde birbirleriyle oynayan ikililer öne çıkar. Bu, etkileşim hacmidir; ikilinin birlikte daha etkili olduğu anlamına gelmez (bunu test ettik, kanıt bulunamadı).",
  },
  {
    id: "in-match-flow",
    term: "Maç içi akış",
    short: "Maçın 15 dakikalık dönemlerinde göstergelerin nasıl değiştiği.",
    long: "Her dönemde pas, ilerletme ve tehdit üretimi ayrı hesaplanır. Oyunun hangi bölümde koptuğunu veya kontrolün ne zaman el değiştirdiğini görmek için kullanın; dönem başına örnek az olduğundan tek döneme fazla anlam yüklemeyin.",
  },
];

const byId = new Map(glossary.map((e) => [e.id, e]));

export function glossaryEntry(id: string): GlossaryEntry | undefined {
  return byId.get(id);
}
