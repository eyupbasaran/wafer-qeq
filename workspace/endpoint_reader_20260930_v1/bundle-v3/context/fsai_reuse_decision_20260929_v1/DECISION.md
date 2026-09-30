# E1 kararı — sayısal başarı, güçlü host performans kapısı geçilmedi

29 Eylül2026. İlk dört saatlik fazın hazırlık, tam altı-kollu deney ve bağımsız
kabul işleri tamamlandı. Dört saatlik üst sınırı doldurmak için yeni deney
eklenmedi. Sonraki CHO/native fazı başlatılmadı; uzak VM'ye işlem yapılmadı.

**Karar: NO_NATIVE_GO. FSAI için yalnız koşullu sonraki-faz fizibilite incelemesi
mantıklı; sağlam host hızlanması veya publishable katkı ilan edilemez.**

## Tamamlanan deney ve bağımsız kabul

Water997–1016 × Jacobi/fixed-G/fresh-G × cold/cubic ×3 tekrar =360 çözüm.
360/360 endpoint bağımsız olarak kabul edildi; eksik frame, online failure,
gizli tekrar, cap uzatma veya protokol değişikliği yok.

- En kötü original-H32 projected residual:4.449909732349011e-7 (kapı1e-6).
- En kötü max charge error:4.501267464318559e-7 (kapı1e-6).
- En kötü scaled neutrality:2.5788740969906498e-8 (kapı2^-24).
- Rep0'da1552 G/GT ürünü ve2446 constrained action bağımsız yeniden hesaplandı.
- Rep1/2'de tüm kaydedilmiş trace dizileri rep0 ile bit düzeyinde eşleşti;
  bu tekrarların endpoint'leri ayrıca bağımsız hesaplandı.
- Her cubic kol yalnız kendi online çıktılarından geçmiş oluşturdu; referanslar
  tüm aday dizileri terminal olduktan sonra ayrı denetleyicide açıldı.

Kampanya381.883s; supervisor dahil382.437s; audit106.286s (supervisor106.969s).
İşlem içi yöntem bileşenleri302.945s, kanıt serialization/hash74.695s,
kalan orkestrasyon4.243s. Örneklenmiş en yüksek RSS104,476,672B;
aday kanıtı1,092,073,058B. Bunlar host değerleridir, device cycle değildir.

## Kurulum dahil sonuçlar

Tablodaki süre20-frame toplamının üç tekrardaki medyanıdır. Köşeli aralık min–max.
Bu, Python/SciPy trace ve doğrulama yükleri bulunan **instrumented host model**;
optimize CPU benchmark'ı veya simulator/native süresi değildir. I/O girdi
yükleme, ordering, factor construction, operatör/w kurulumu, history ve solve
dahildir. Kanıt yazımı ve son bağımsız audit ayrı tutulmuştur; nested alt
zamanlar ikinci kez eklenmez. Ayrıntı: `summary-v1/COST_LEDGER.json` ve CSV'ler.

| Kol | Toplam H | G/GT ürünleri | Medyan saniye [min–max] |
|---|---:|---:|---:|
| Jacobi cold |1221|0|8.796 [6.791–9.068]|
| Jacobi cubic |776|0|7.431 [6.452–7.519]|
| Fixed-G cold |280|480|7.054 [6.529–7.223]|
| Fixed-G cubic |188|296|7.053 [6.147–7.207]|
| Fresh-G cold |280|480|35.939 [32.086–37.627]|
| Fresh-G cubic |188|296|36.729 [36.093–37.199]|

H/factor sayıları üç tekrarda aynı. Bu tekrarlar aynı20 frame'idir;60 bağımsız
frame veya üç bağımsız trajectory değildir. Zaman aralıkları güven aralığı değil.

### Güçlü karşılaştırma: fixed-cubic / jacobi-cubic

Güçlü kabul edilmiş Jacobi başlangıcı cubic. Buna karşı fixed-G cubic'in
medyanlar oranıyla farkı **%5.0976**; eşleşmiş tekrar kazanımları
%4.7193,%4.1575,%5.0976. Her eşleşmede toplam daha düşük olsa da bu fark
önceden konan>=10% kapısını geçmiyor; ayrıca tekrar süre aralıkları örtüşüyor.
**Önceden tanımlanan sağlam host faydası kapısı FAIL.** Üç tekrar ile
istatistiksel anlamlılık veya üretim performansı iddiası kurmuyoruz.

Gerçek dizi üzerinde ilk maliyet geri-kazanımı rep0/1/2'de frame1013/1014/1013:
17/18/17'nci çözüm. Bu noktalardan son frame'e kadar avantaj korunmuş. Bu
ölçülmüş kısa dizinin sonucu; uzun MD'de kalıcı reuse veya daha önceki8-reuse
senaryosunun doğrulanması değildir.

### Cold karşılaştırma ve fresh-G kontrolü

Fixed-cold / Jacobi-cold medyanlar oranıyla%19.7951 daha düşük, fakat eşleşmiş
kazançlar%3.8511,%22.2089,%17.8819; aralıklar örtüşüyor. Bu kol da sağlam-fayda
kapısını geçmedi. Cold sonucunu güçlü cubic kontrolün yerine koymak yanıltıcı.

Fresh-G aynı H ve factor işlem toplamlarını elde ediyor, ancak tekrar tekrar
yapım maliyetiyle çok daha pahalı. Fresh-cubic medyanı Jacobi-cubic'in4.94245
katı. Bu yalnız incelenen20-frame dizisinde fresh rebuild'in desteklenmediğini
gösterir; değişken diğer sistemlerde yeniden kurulum hiçbir zaman gerekmez demek değil.

Fixed-G'de cubic, H'yi280→188 düşürdü; medyan toplam maliyet farkı yalnız%0.0274
ve eşleşmiş tekrarlardan birinde kaybetti. **H sayısındaki ek düşüş, ek toplam
hızlanma demek değil.** Bu da birleşik FSAI×predictor yaklaşımını otomatik olarak
tek başına iki ayrı başarının toplamı saymamamız gerektiğini gösteriyor.

## Ne öğrendik, ne hâlâ açık?

Olumlu bilimsel kanıt: bu kısa, zaten kullanılmış dizide ilk-frame faktörü
değişmeden bütün endpoint kapılarını korudu. Fresh faktörle aynı H sayıları,
her frame yeniden yapımın bu dizide gereksiz maliyet olduğunu gösteren somut
bir kontrol sağlıyor. Kurulumun20 frame içinde gözlenen amortizasyonu artık
bir tahmin değil. Bunlar yararlı sonuçlar; kendi başına özgün bir makale değil.

Ölçülebilir kalan native hipotez: host mantıksal izinde cubic-Jacobi663 Hp,
113Hq,7501 SUM; fixed-cubic128 Hp,60Hq,1780 SUM ve296 G/GT ürünü kullanıyor.
Yeni native uygulamada G/GT iletişimi, yerel hesap, w/setup ve factor yükleme
tasarrufu yiyebilir. **Bu host sayılarını eski iki-H cycle ölçümüne çarpıp
native hızlanma veya süre tahmini üretmiyoruz.** Native aritmetik/ordering
yakınsamayı değiştirebilir; bütün sayılar ve accepted-solution costs yeniden
ölçülmek zorunda. İki politikaya aynı Hp/Hq ve SUM sınırı uygulanmalı.

Bu nedenle tek uygun devam, ayrı yetki verilirse planın4–6h kısmı:
aynı frozen-rule CHO host ekranı ve gerçek factor/controller buffer-lifetime/
fit değerlendirmesi. Bunlar geçmeden küçük matched native çift dahi kabul
edilmiş plan sayılmaz. Full3000 tekrar koşusu, yeni pattern sweep, ordinary
kontrolü eleme veya yeni uzun simulator koşusu için gerekçe oluşmadı.

## Denetim sınırları

Tam PCG recurrence, bütün H ürünlerinin bitwise replay'i, factor-construction
algoritmasının bağımsız yeniden yürütülmesi ve global SPD sertifikası yok.
Kaydedilmiş local construction certificate'ları incelendi; bunlar bağımsız
construction replay değildir. Source/reference erişim sırası kontrol edildi,
OS düzeyi erişim izi yok. Zaman bileşenleri kaynak ve defter tutarlılığıyla
denetlendi; bağımsız bir kronometreyle yeniden ölçülmedi.

Native sonuç, yeni kimya/size holdout, closed-loop MD veya novelty doğrulaması
yok. Diğer yayın boşlukları `PUBLICATION_GAPS.md` içinde. Eski<=12H ve10%
kapıları başarısız olarak korunuyor. Yeni veriler o eski sonuçları değiştirmiyor.

## Kanıt girişleri

- Önceden dondurulmuş sözleşme: `PROTOCOL.md`, `FREEZE.json`.
- Root admission: `PREPARATION.json`, `LAUNCH_REVIEW.md`.
- Tek kampanya: `evidence-v1/candidates-terminal.json`, `campaign-capture-v1/result.json`.
- Bağımsız kabul: `audit-v1/audit.json`, `audit-capture-v1/result.json`.
- Karşılaştırma: `summary-v1/COST_LEDGER.json`, `COST_LEDGER.csv`, `FRAME_LEDGER.csv`.
- Aday/auditor source ve bütün frame×arm×repeat ham trace/factor'ları korunuyor.
