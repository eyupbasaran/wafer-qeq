# E2 planı: CHO aktarım ekranı ve native uygulanabilirlik

29 Eylül 2026. **Yalnız plan; yürütme başlamadı.** Yeni deney, derleme, VM,
otomasyon veya 24 saatlik pencere açmaz. Önerilen sonraki yetki: en çok iki
saat yerel host hazırlığı/deneyi ve native tasarım incelemesi. Yeni T0 ancak
açık yürütme yetkisiyle başlar; eski deadline kullanılmaz.

## 1. Hedef ve temel karar

FSAI'ye bir küçük, karar değiştirici faz daha ayırmayı öneriyorum. İki soru:

1. Kare0'da kurulan aynı mutual-top31 faktör, CHO105'in gerçek16 karelik dizisinde
   değiştirilmeden sayısal kabulü ve makul toplam maliyeti koruyor mu?
2. G/GT işlemleri için güçlü SDK kontrolüne eklenebilecek somut bellek,
   iletişim ve bağımsız denetim tasarımı var mı?

Çıktı **GO_TO_COMPILE_REVIEW / STOP / UNRESOLVED**. GO yalnız sonraki sınırlı
uygulama/derleme teklifini incelemeye değer demektir; runtime izni, native fit,
hızlanma veya yayın kabulü değildir. Yeni uzun koşu ve parametre taraması yok.

E1 korunur:360/360 sayısal kabul; fixed-cubic/Jacobi-cubic medyan host maliyet
farkı%5.0976; >=%10 sağlam-fayda kapısı FAIL; gözlenen geri-kazanım17/18/17'nci
çözüm. Bunlar instrumented host sonuçlarıdır. Eski olumsuz kapılar değişmez.

## 2. Veri ve önemli holdout düzeltmesi

CHO105 exact-v1:105 atom,16 ardışık kare0..15, toplam yük sıfır; tam fiziksel
sistem. Atom sayısı yerine timestep, molekül veya altmatris boyutu konmaz.

**Bütün0..15 kareler daha önce kullanılmış.**
`wafer-qeq/experiments/006_cho105_sparse_wse/M2_FULL_RESULT.json` aynı payload'ın
eski native deneyini içeriyor. Frame7/15 de untouched holdout değil. O deneyin
eski kabul ve solve-only zamanlama sözleşmesi yeni hız karşılaştırmasına uymaz.
E2 kullanılmış ikinci kimyada yöntem aktarım ekranıdır; bağımsız genelleme değil.

Manifest/payload/raw-export hash'leri, her karenin atom kimliği, boyutu,
simetrisi, sonlu değerleri ve temsil edilen pozitif köşegeni doğrulanır.
Periyodik kenarlar tekilleştirilmez; self-edge çift katkısı korunur.
Frame0 NNZ sınırı diğer karelere varsayılmaz.

CHO için özgün atom sırası, tag1..105 ve identity permutation sabit seçilir;
bütün kare/kol/tekrarlarda aynıdır. Mevcut native CHO yerleşimiyle uyumludur.
Water geometrik sırasıyla aynı sıralama örneği değildir: iki sistem arasındaki
fark yalnız kimyaya bağlanmaz. Builder'ın özgün-sıra-indeksi tie-break kuralı
korunur; tag/index eşlemesi doğrulanır, sonuç sonrası ordering taraması yapılmaz.

## 3. Tek host kampanyası

| Boyut | Önceden sabit seçim |
| --- | --- |
| Veri | CHO105 kare0..15, gerçek kronoloji |
| Preconditioner | Jacobi / kare0 fixed-G / her kare fresh-G |
| Başlangıç | q=0 / yalnız kendi çıktılarından cubic history |
| Tekrar | 3; her tekrarda factor/history sıfırlanır |
| Kapsam | 16×3×2×3 =288 amaçlanan endpoint |
| Bootstrap | 0..3; evaluation4..15; birincil maliyet bütün16 |
| Kol sırası | E1 sırası ve offset0/2/4 rotasyonu |
| Tuning | Yok; k31, ordering, tolerans ve checkpoint sabit |

E1 dosyaları yerinde değiştirilmez. Yeni adapter/auditor; n3000,997..1016,
360 kayıt, bootstrap1000, Water faktör hash'i/permutation ve eski deadline
bağımlılıklarını açık CHO şemasıyla değiştirir. Sadece path değiştirmek yetmez.

Jacobi B, temsil edilen H32 köşegeninden E1 ve Sept28 CHO referans-maker
kuralıyla FP32 reciprocal olur. Korunmuş uyumlu fixture ile bit eşitliği
gerekir. Eski yardımcı FP64 reciprocal sonra cast kullanıyorsa eşitliği
doğrulanır; uyuşmazlıkta fixture üzerine yazılmaz, admission durur.

Faktör: H32'nin FP64'e tam yükseltilmiş hali, aynı mutual-top31 normalize
coupling, alt üçgen yerel Cholesky ve tek FP32 cast. CHO kare0 faktörünün
fixed/fresh, cold/cubic ve tekrarlar arası bit eşitliği gerekir; Water
faktörüyle eşitlik aranmaz. G/GT aynı saklanmış katsayıları kullanır.
Yerel solve/normalization<=1e-10, sonlu pozitif G köşegeni, degree sınırları
korunur. Failure halinde shift, regularization veya başka fill yok.

Host core her kolda E1 ile aynı: ordinary CSR Hp, Kahan Hq, FP32 SUM, iki-pass
projeksiyon, period16, 200 update/400H sınırı. Native SDK SUM/Neumaier ile
bitwise eşdeğer olduğu iddia edilmez; bu host aritmetik modelidir. Native
fiziksel geometri açıkça width=5, height=7; dizi şekli [7,5,...] ve owner
eşlemesi kaynak parent'tan dondurulur. "7×5" sözünden yön çıkarılmaz.

Cubic katsayıları [1],[2,-1],[3,-3,1],[4,-6,4,-1], en yeniden eskiye, ayrı
FP32 çarpım ve soldan sağa toplama. Her kol kendi provisional online history'sini
tutar. Başka kol, kaynak q/s/t, gelecek kare veya referans kullanılamaz.
Bağımsız endpoint failure'ı sonraki history zincirini de kabul edilmemiş yapar.

## 4. Referans, kabul ve maliyet

Solver-only paket ham arşivden allowlist ile ayrılır. Ham q/s/t/history ve
referans dosyaları adaya verilmez. Source/dosya denetimi OS-seviyesi erişim
izolasyonu diye sunulmaz. Kampanya terminal ve kalıcı olduktan sonra ayrı süreç,
`cho105_review_v1/prepare_reference.py` temsil edilen-H32 KKT/math.fsum yönteminin
incelenmiş16-kare uyarlamasıyla referansları oluşturur/doğrular. Uyumlu korunmuş
frame0 referansı ayrıca bağlanır. Kaynak LAMMPS charge'ı H32 referansı değildir.
Bu faza ayrı source-H64 referans kampanyası eklenmez.

- Online projected residual<=5e-7, scaled neutrality<=2^-24.
- Bağımsız original-H32 projected residual ve max charge error<=1e-6;
  scaled neutrality<=2^-24.
- Referans residual/neutrality<=1e-11, KKT infinity residual<=1e-10.
- Bütün288 endpoint; history bağları; ilk geçen checkpoint; sayımlar/custody.
- Rep0'ın bütün kaydedilmiş G/GT ve constrained action'ları bağımsız replay;
  rep1/2 trace-array bit eşitliği ve ayrıca her endpointin yeniden hesabı.
- Full PCG recurrence, bütün H bitwise replay, bağımsız construction replay ve
  global SPD kanıtı yapılmadıysa yapılmış gibi yazılmaz.

Ön-testler: generic shape, tie/transpose, negatif bileşenleri olabilen geçerli
w, iki factor çarpımı, chronology, yasak reference alanı, atom/permutation
uyuşmazlığı, eksik frame, bozulmuş trace, cap ve owned-process timeout.
Candidate implementer kendi kabulünü tek başına imzalayamaz.

Birincil maliyet E1'in ayrık bileşenleri:input load, permutation, Jacobi setup,
factor conversion, pattern/build, operator/GT/group/w setup, history prediction,
solve, history commit. Nested H/factor/SUM tanı süreleri ikinci kez eklenmez.
Evidence, reference/audit ve orchestration ayrı defterlerdir.

Fixed katsayılar süreçte kalsa bile her karede yapılan setup ödenir; native
residency veya bedelsiz upload varsayılmaz. Bütün16, bootstrap4, evaluation12,
bütün tekrarlar ve ilk kurulumdan itibaren kümülatif fark raporlanır. Crossover
yoksa "16 karede amortize olmadı" denir. Water17–18 sayısı CHO'ya aktarılmaz;
dizi uzatılmaz, aynı kareler yinelenerek yapay amortizasyon yaratılmaz.

Öncelik fixed-cubic/Jacobi-cubic; cold eşleşmesi ve fresh kontroller eksiksiz.
CHO'da cubic en hızlı varsayılmaz: iki kabul edilmiş Jacobi başlangıcının daha
iyisi de gösterilir; yalnız zayıf paydaya karşı üstünlük ilan edilmez.
Güçlü host kapısı aynıdır: bütün paired total16 tekrarları hızlı; en yavaş
aday en hızlı baselinedan hızlı; medyan düşüş>=%10. Üç tekrar confidence
interval veya bağımsız trajectory değildir. Kapı geçmezse eşik düşürülmez.
Host-gate FAIL ile native performans UNRESOLVED ayrı sonuçlardır.

Pratik host-GO için bu kapı yalnız matched Jacobi başlangıcına değil, kabul
edilmiş Jacobi-cold ve Jacobi-cubic kontrollerinin ikisine karşı da ayrı ayrı
geçilmelidir; böylece en güçlü kontrol sadece gösterilmiş olmaz. Bir Jacobi
kolu tamamlanmaz/kabul edilmezse mevcut paired sonuç korunur, fakat güçlü
kontrolün tamamlandığını varsayan üstünlük kararı UNRESOLVED kalır.

## 5. Paralel yerel native uygulanabilirlik dosyası

### Eşlenmiş güçlü kontrol ve controller

Gelecekteki ilk çiftin source parent'ı SDK-derived ABI30 policy1:
ordinary Hp + parallel-Neumaier Hq, **hem Jacobi hem FSAI için aynı**.
Bu frame0'daki en hızlı korunmuş kabul edilmiş CHO politikasıdır; frame7'de
de öyle olacağı varsayılmaz. ABI29/policy0 entegrasyon referansıdır, yavaş
kontrolü yenmek pratik üstünlük değildir. All-ordinary full solve hazır üçüncü
switch değil. H fiziksel mode0 ve mantıksal Hp/Hq selector ayrımı korunur.

`pilot_b_times_r`/`pilot_begin_precondition` çevresinde yeni operator/lifecycle
tasarımı:gerçek FP32 w=GT(G1), d=SUM(w)>0, y=GT(Gr), z=y-w*SUM(y)/d.
w bileşenleri tek tek pozitif olmak zorunda değil. P precondition action için
2P+2 factor ürününün tamamı sayılır. Factor FP32 çarpım/toplama sırası ve
derleyici FMA/reassociation davranışı qualified edilmeden hostla aynı denmez.

### Bellek ve yaşam süresi

Her PE için byte/alignment/sahip/first-last-use/alias koşulu tablosu:
H; G/GT katsayı-indeks-rowptr; route/task/queue; send/receive staging;
r/Gx/y/z; persistent w; q/p/v; scalar/timestamp/readback; code/stack/reserve.
r rho bitene, Gx bütün GT transferi bitene kadar canlıdır. Tamamlanmamış
DMA/task üzerine scratch alias yapılamaz.

Gerçek policy1 CHO static audit maksimumu43,264B;48,128B reserved sınıra
kadar4,864B var. Bu yeni kodun fit kanıtı değil. Full3000 dense için eski
1,182B data-only tahmini bu küçük SDK image'ın headroom'u değildir. Eski
full-size analizindeki 610B birleşik factor veri hesabı CHO için doğrulanmış
allocation değildir; CHO row/owner düzeninde ayrıca hesaplanır ve her durumda
code/route/staging/stack'i içermez. Ancak
gelecekteki yeni linked image ve bütün-PE audit gerçek fit kanıtı verebilir.

### İletişim ve denetim

G ve GT için ayrı per-PE remote index/source-owner listesi, mesaj/kelime,
epoch, completion, task/queue/color haritası. G r'yi, GT ise G r sonucunu
taşır; farklı veriler aynı gather ile elde edilmez. H halo planını kullanmak
değerlerini bedelsiz tekrar kullanmak değildir. NNZ/mesaj sayısı cycle değildir.
Mevcut transport kaynakları somut eşlenmeli; yeni router/tarama kapsam dışı.

Yeni ABI/readback:gerçek w/d, factor purpose/epoch/counters, input/middle/output
tanıkları, ilk/son factor/H kimliği, terminal q, aynı root timestamp sınırı.
First Hp gerçek p'ye, son Hq gerçek post-P2 operandına bağlanır. Eski ABI PASS
yeni ABI'ye kopyalanmaz; bütün initializers/owners yeniden denetlenir.

Gelecekte eşlenmiş kabul edilmiş full-solve cycle bracket birincil device
ölçümüdür. Ayrık G/GT/setup/H/SUM alt maliyetler zaten bracket içindeyse tekrar
eklenmez. Host factor-build saniyesi cycle'a çevrilip eklenmez. Host setup/load,
device cycle ve simulator orchestration ayrı kalır. Compile-initialized factor
bedelsiz kurulmuş sayılmaz. Ortak gerçek zaman ölçümü olmadan end-to-end üretim
hızlanması yok; BOOT/final-tail dışarıdaysa kapsam açıkça yazılır.

Sembolik soru:aynı birimde, ayrık kapsamda kurtarılan H/SUM/diğer solver
maliyeti ek G+GT+setup+transfer'den büyük mü? Host counts sadece ölçülecek
terimleri gösterir; eski iki-H cycle'larına çarpılıp native forecast veya
runtime bound üretilmez. Ölçülmeyen terimler sıfır varsayılmaz.

## 6. Önerilen iki saatlik bütçe

T0 yeni yürütme izniyle başlar; T0+120 dakika kapanış, son20 dakika yeni
science yok. Bu süre bölmeleri tamamlanma garantisi değildir.

| T0'dan | Host/root hattı | Paralel yerel inceleme |
| --- | --- | --- |
| 0–30 dk | Input/exposure, adapter ve reference sözleşmesi | Native kaynak/kontrol, memory/lifetime |
| 30–45 | Sentetik test, source/auditor review, freeze/admission | G/GT iletişim ve readback |
| 45–65 | Tek host kampanyası, en çok20 dakika | Ağır compute/rakip science olmadan source review |
| 65–85 | Ayrı reference en çok4 + audit en çok16 dakika | Statik incelemeyi kapatma |
| 85–100 | Maliyet/feasibility bulguları ve karar | Root çapraz kontrolü |
| 100–120 | Kanıt bütünlüğü ve terminal/partial teslim | Yeni deney/derleme yok |

Önerilen üst sınırlar, yeni payload üzerinde source ve sentetik qualification
gerektirir; ölçülmüş CHO süreleri değildir:

- Candidate1200s envelope:internal1140; active child1170+15 owned termination+15 publication.
- Reference240s:internal180; active child210+15+15.
- Audit960s:internal900; active child930+15+15.
- RSS2GiB, evidence4GiB, sürekli free-space tabanı4GiB; başlangıçta paylar yeterli olmalı.
- Tek science süreci/attempt; automatic relaunch yok. Başka solver/reference
  kampanyasıyla overlap yok. Tam bilinmeyen termination halinde retry yok.

Launch'ta en az20+4+16+10+20=70 dakika kalmalı; admission en geçT0+50'de biter.
Yetişmezse288 kayıt hedefi küçültülmez; NOT_LAUNCHED/UNRESOLVED kapanır.
Hazırlık işlemleri de ayrı timeout'larla kalan pencereye sığmalı. Root
launch/custody/kararı; yerel reviewer'lar native memory/transport ve bağımsız
source/audit incelemesini yönetir. Bu plan turunda yalnız read-only inceleme yapıldı.

## 7. Karar matrisi

| Bulgular | Karar | Yapılmayacak çıkarım/eylem |
| --- | --- | --- |
| Factor/endpoint/history failure | STOP_CURRENT_FROZEN_RULE; nedeni ayır ve koru | Tolerans/pattern değiştirip aynı deney diye tekrar |
| Kabul + güçlü host faydası + somut native tasarım | GO_TO_COMPILE_REVIEW | Runtime izni, fit veya publishable sonuç |
| Kabul; host kapısı FAIL; somut dar native hipotez | En çok bounded implementation/compile teklifine koşullu review | Ölçülmemiş cycle kazancını olmuş saymak |
| Kesin transport/lifetime/kapasite çatışması | STOP_NATIVE_VARIANT | Bütün FSAI/SDK için imkânsızlık kanıtı |
| Source/audit/reference/süre/memory belirsiz | UNRESOLVED; eksik karar sorusunu yaz | En iyi birkaç frame'i seçerek GO |

Native cycle terimleri ölçülmediyse performans UNRESOLVED kalır; statik
uygulanabilirlik kararı ayrı verilir. Otomatik selective pivot yok: ayrı
qualification ve zaman bütçesi olmadan yedeğe geçilmez.24 saati doldurmak amaç değil.

## 8. Olumlu sonuçtan sonraki teklif — bu faza dahil değil

Yeni yetkiyle önce bounded operator/compile qualification:matched iki kol,
factor arithmetic/GT/w, all-PE linked fit, initializer ve frozen auditor.
Eski compiler1200s/complete-compile1680s veya runtime4800s paketi yeni FSAI
için bound kanıtı değildir; transport, termination, publication, retrieval ve
ayrı scientific audit yeniden bütçelenir. Eski payload'ın gerçek~460s wall'ı
yeni üst sınır değildir. Yeni compile/runtime penceresi ve VM politikası açık olmalı.

Yalnız mevcut pinned VM; root bütün remote eylemleri yönetir, güncel
boot/process/guard kimliklerini doğrular, tek aktif science işi. Bu tur VM
canlı durumu kontrol edilmedi; SSH, açma/kapama veya kaynak eylemi yapılmadı.

İlk gelecek full native hedef:önceden seçili frame7'de cold Jacobi vs kare0
faktörlü FSAI; her iki kolda aynı policy1 ve kabul edilen sonuç. Tek cold çift
**cubic history, native sequence reuse veya amortizasyonu kanıtlamaz**. Bunlar
için gerçek kronolojik native dizi/kendi geçmişi ve bütün setup/load maliyeti
gerekir. Frame15 yalnız koşullu ikinci vaka, untouched holdout değil. İlk çift
kapanmadan tekrar/ikinci vaka yok. Full3000 tekrar veya yeni router bu planda yok.

## 9. Yayın yönü ve bitiş ölçütü

Olası araştırma sorusu:sabit PE belleği ve G/GT iletişimi altında factorized
preconditioning hangi rejimde kabul edilmiş QEq çözümünün device maliyetini
düşürür; önceden ölçülebilir bir uygulanabilirlik/maliyet sınırı bunu açıklayabilir mi?
Bu henüz hipotez. İki örneğe sonradan eşik uydurmak yeterli değil; dondurulmuş
kural gerçekten ayrılmış başka trajectory/sistem/ölçekte sınanmalı.

FSAI/SAI, construction+solve maliyeti ve communication/architecture-aware
pattern'ler zaten literatürde. Bu tur SISC2020 yayıncı özeti ve HPDC2022/2024
kurumsal indekslenmiş metinleri kontrol edildi; tam yöntem karşılaştırması yok.
"FSAI+Cerebras+reuse" tek başına özgünlük sayılmaz:

- [O'Hearn vd., SISC2020](https://epubs.siam.org/doi/10.1137/18M1224684).
- [Laut vd., HPDC2022](https://upcommons.upc.edu/entities/publication/1c8a7882-038e-4bb3-8a12-d90e9bb2ec37).
- [Laut vd., HPDC2024](https://upcommons.upc.edu/bitstream/2117/419540/1/GFSAI___HPDC24___Camera_Ready.pdf).

Kalanlar:native matched accepted maliyet, gerçek yeni validation, açıklamanın
out-of-sample testi, birden fazla ölçek, MD force/energy/trajectory geçerliliği
ve veri hakları. CHO local-only-pending-review durumu değişmez; private saklama
public dağıtım izni değildir. Bunlar kapanmıyorsa kapsamı açık teknik
rapor/artifact uygun sonuç olabilir; performans makalesi zorlanmaz.

## 10. Teslim ve kaynaklar

Bu plan yeni yerel namespace'te, eski E1 değişmedi. Yetki sonrası önerilen
branch:`research/fsai-cho-feasibility-v1`, E1 base
`55a55265569df4286265e63d8483d0772698de88`. Bu tur branch açılmadı/push yapılmadı.

Gelecek teslim:PROTOCOL/FREEZE, INPUT_EXPOSURE, solver-only/reference manifestleri,
test/admission, bütün288 intended records/failures, audit, COST_LEDGER,
NATIVE_FEASIBILITY, MEMORY_LIFETIMES, COMMUNICATION_SCHEDULE, DECISION,
PUBLICATION_GAPS. Yerel kanıt doğrulaması kapanışa dahil. Repo/asset aktarımı
yalnız tam üst sınırı kalan zamana sığıyorsa; belirsiz upload körlemesine
tekrarlanmaz. Yetişmezse doğrulanmış yerel paket publication-pending olarak teslim.

Workspace kökü:`C:/Users/eyupa/Documents/Cerebras 2/`. İncelenen temel kaynaklar:

- `fsai_reuse_decision_20260929_v1/{PROTOCOL.md,DECISION.md,PUBLICATION_GAPS.md,candidate.py,common.py}`.
- `pro_review_20260929_v1/{DEGERLENDIRME_VE_KOSULLU_PLAN.md,sources.json}`.
- `wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1/manifest.json`.
- `wafer-qeq/experiments/006_cho105_sparse_wse/M2_FULL_RESULT.json`.
- `continuation_research_20260928/cho105_review_v1/{prepare_reference.py,audit_terminal.py,ADMISSION_PLAN.md}`.
- `continuation_research_20260928/research_redteam_v1/fsai_screen_v1/screen.py`.
- `continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py`.
- `continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1/source/`.
- `continuation_research_20260928/selective_admission_v1/actual-selective-v1/static-audit.json`.
- `continuation_research_20260928/selective_compile_selective_v1/retrieval-v1/result.json`.
- `continuation_research_20260928/selective_runtime_tools_v1/README.md`.

Bu tur yalnız yerel kaynak incelemesi, birincil literatür kontrolü ve plan
yazımı yapıldı. Solver/reference solve, compiler, simulator, SSH/VM ve yeni
bilimsel kampanya çalıştırılmadı. Eski otomasyon/pencere açılmadı.
