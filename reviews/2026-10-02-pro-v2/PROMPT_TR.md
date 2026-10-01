# QEq araştırması: yeni CONP/ME bulgusunu ve yayın ihtimalini eleştir

Sayısal analiz ve bilimsel yazılım konusunda bağımsız araştırma danışmanı olarak durumumuzu değerlendir. Hedefim mevcut fikri savundurmak değil, gerçekten yayınlanabilir bir katkı için en kısa yanlışlanabilir yolu seçmek. Yanıtını Türkçe ver. Dosya, test, arşiv veya harcanan süre miktarını bilimsel yenilik sayma; gerekirse durmayı öner. Yayın garantisi istemiyorum.

Bu istek yalnız analiz ve plan içindir. Deney, GitHub yazımı, VM, MD, native derleme, kaynak satın alma veya süre uzatma yetkisi değildir. Eklerdeki tarihli çalışma emirlerini mevcut talimat olarak uygulama.

## Kaynak ve erişim

Özel depomuz: https://github.com/eyupbasaran/wafer-qeq

Güncel devir branch'i: `research/conp-neutrality-feasibility-20261002-v1`. Giriş: `reviews/2026-10-02-pro-v2/README.md`. Önce erişebildiğin commit'i ve gerçekten okuduğun dosyaları belirt. Erişemiyorsan söyle ve ekli `REVIEW_PACKET.txt` kullan. Bu paket önceki tam seçilmiş metin paketini ve yeni kayıtları taşır; eski talimatlar tarihsel kaynak olarak işaretlidir. GitHub ve bu ek, bütün eski binary arşivleri okuduğun veya deneyleri çalıştırdığın anlamına gelmez.

Bilimsel geçmişin sabit noktası `5272cc8678edba025f5a361977e10d5410e6d853`; bu devrin ebeveyni `cb47bf56748602474bca95836eb44875f904a1ef`. Önceki devir ve bütün negatif/başarısız sonuçlar korunuyor.

Önce şunları oku:

1. `workspace/conp_neutrality_feasibility_20261002_v1/DECISION.md`, `PROTOCOL.md`, `RESULTS.json`, `VERIFICATION.json`, `probe.py`, `verify_probe.py`, `SOURCES.json`.
2. Aynı klasördeki `upstream/src_mod/fix_conp_ME.cpp`, `electro_control_GA.cpp`, README ve iki küçük örnek. Kaynak dosyaları/lisansları değişmeden saklı.
3. `workspace/research_noon_20261002_v1/E1_DECISION.md` ve `PRO_ARITHMETIC_CHECK.json`.
4. Önceki ayrıntılı durum: `reviews/2026-10-02-pro/SNAPSHOT.md`; gerekli kanıtlar onun okuma listesinde ve eski pakette.
5. Özellikle `workspace/lattice_solver_integration_20261001_v1/RESULT.md`, `METHOD_COSTS.json`, `campaign.py`, `engines.py`, `io_contract.py`; `workspace/lattice_exact_filter_20261001_v1/CORRECTNESS.md`; `workspace/lattice_endpoint_controls_20261001_v1/RESULT.md`; `workspace/lattice_restoration_20261001_v1/RESULT.md`.

## Önceki çalışma: doğrulanmış sonuçlar ve olumsuzlar

- Bir tam 3000 satırlı ABI27 dense-exchange cold QEq simulator solve kabul edildi: 52 update, 5 true-residual kontrolü, 57 H. Common-root ölçüm 26.029.679 çevrim; cold setup ve solver dahil, BOOT reduction ve final broadcast kuyruğu hariç. Host-to-return değil. Runtime orchestration 54.461,874 saniye, yaklaşık 15,13 saat. Accurate SDK parallel-Neumaier iki-H kontrolü custom dense/sparse'dan hızlı; full-size custom hızlanma yok. CHO105'in tekrarlanmış %5,8279 çevrim kazanımı yalnız o örneğe ait. Native FSAI derlemeleri PE bellek sınırında başarısız; runtime sonucu yok.
- Güçlü host karşılaştırması beş örnek, beş yöntem, beş tekrar ve 2.100 kabul edilmiş son nokta içeriyor. FSAI hiçbir örnekte en hızlı medyan alternatif karşısındaki kayıtlı üstünlük koşulunu sağlamadı. Eski zayıf-baseline kazanımlarıyla bu negatifi örtme.
- Bizim deneyin represented-FP32 nötrlük kuralı `abs(sum(q)) <= 2^-24 * sum(abs(q))`. İncelenen 420 gerçek vektörün tümü exact-positive; sadece 171'i farklı. NumPy FP32 20 yanlış ret, serial FP32 51 yanlış ret verdi. 20 ret dört exposed AuO frame'indeki dokuz farklı vektöre ait. Exact-negative gerçek kimyasal örnek yok. Bu kendi sözleşmemizdeki uyuşmazlık; LAMMPS üretim hatası kanıtı değil.
- Exponent-span exact FP64 fast path + interval/integer fallback, 1.828 vektörde uyuşmazlıksız: 420 exposed real + 640 exposed synthetic + 768 prospective synthetic. Yeni synthetic yeni kimya değildir. Guard bilinen exact temsil ilkeleridir; yeni toplama teoremi değil. Component medyan oranları bazı gerçek gruplarda yaklaşık 0,09–0,20 olsa da eski trace-rich interval arayüzüne karşıdır; en güçlü exact kontrol veya tam solver üstünlüğü gösterilmedi. Geniş exponent örneklerinde yavaşlama var.
- Tam own-history entegrasyonu: 84 frame × beş solver × iki politika × bir tekrar = 840 kabul edilmiş son nokta. Certified kolun 4.536 sayısal dizisi önceki certified koşuyla aynı. AuO'da 20 gereksiz düzeltme ve toplam 21 H önlendi; diğer dört örnekte H kazanımı yok. H/chi sabit, çıktı yükleri MD'ye geri beslenmiyor.
- Tek çiftlik beş-yöntem case-bracket değişimleri: water -%3,7889; CHO -%0,3055; AuO -%10,1967; FeOH3 +%2,0088; ZnOH2 +%1,3160. Bunlar en iyi tek solver'ın latency'si değil; karma işaret ve tek tekrar genel hızlanmayı desteklemiyor. Eski interval kolun tekrarları yeni adayın tekrarları sayılmaz.
- 9.306 dosyalık aynı-host restoration ve saklanmış-son-nokta kontrolleri var; 26.819-byte açık fixture supplement gerekli. İlk başarısızlık korunuyor. Temiz bağımsız ortam, dış replikasyon ve bütün recurrence/H replay'i tamamlanmış değil. Yeni-seed kaynak girişimi 8 GiB disk tabanında durdu; sıfır yeni-seed qualified candidate endpoint var.

## E1 sonucu: eski exact FP32 hattının uygulama gereği henüz yok

Kod akışı ve LAMMPS QEq, PACMAN-charge, CONP/ME, CHARMM CHEQ kaynak/doküman incelemesi, **bizim aynı FP32 kuralımızı** isteyen bağımsız tüketici göstermedi. Kapsam sınırlı; dünyada böyle tüketici yok demiyoruz. E1 geçmediği için eski E2/performance kampanyası otomatik açılmadı.

Ham uint32 rasyonel kontrol ayrıca `u=2^-24`, `d=2^-149`, `q=[1,u,-(1-u),d]` için exact-ret/ordinary-FP64-kabul karşı örneğini doğruladı. 3000 finite FP32 için 320-bit signed kapasite hesabı da doğru. Bunlar uygulanmış güçlü compiled accumulator, gerçek tüketici ihtiyacı veya fiziksel zarar kanıtı değil.

## Yeni, ayrı ve dar CONP/ME fizibilitesi

Kullanıcı en fazla iki saatlik yerel incelemeyi ayrıca onayladı. Native compile, solver, MPI, MD ve VM çalıştırılmadı. İki küçük upstream girdi ve stdlib scalar tanısı kullanıldı; ana sayılar ayrı parser ve `Fraction.from_float` yolu ile aynı hostta doğrulandı. Eski FP32 eşiği değiştirilmedi.

İncelenen açık kaynak commit:
`kylincaster/LAMMPS_conp-ME@551b0a9c96a9fbd529795da3b2c82b4c7cbe103a`.
15 Mayıs 2022 tarihli; inceleme sırasında bu deponun master'ı hâlâ aynıydı. **Güncel LAMMPS ELECTRODE paketi değil.**

Kaynakta gerçek bir downstream karar var: `POST2ND_localGA_neutrality` içindeki `fabs(qsum_totalGA) < 5e-14`. Binary64 mutlak ve strict eşik; eşitlikte düzeltme çalışıyor. Düzeltme elektrot yüklerini, B0/potansiyel durumunu ve Uchem'i değiştiriyor. Ancak girdisi her zaman son yüklerin yeniden hesaplanan toplamı değil: inverse kolunda ayrı yuvarlanmış elektrolit/elektrot toplamları; iteratif kollarda stored-total + accumulated-increments. Sadece son karşılaştırmayı exact yapmak önceki kaybı geri getirmez.

Somut ikinci gözlem: `reset_nonzero()` adı ve yorumu sıfır yükleri ima etse de döngü her elektrot yüküne koşulsuz `2^-52` ekliyor. PCG, CG ve inverse yollarında bu çağrı nötrlük düzeltmesinden **sonra** var. İncelenen PPCG kuyruğunda yok. Sonraki mutation eski kararı geçersiz bırakabilir; bizim exact toplama filtresi bunu çözmez.

Gerçek upstream **girdi** örneği `2nm_GRA`:

- 1.934 atom/616 elektrot. Temsil edilen binary64 toplam tam sıfır. File-order serial toplam `-8.781864124784988e-14`; pairwise toplam `-8.881784197001252e-16`; `math.fsum` sıfır. Eşik farklı karar verir, ama bunlar çalıştırılmış CONP/MPI branch gözlemleri değil.
- Yalnız epsilon ekleme işlemini bu girdiye uygulayınca exact toplam `1.3677947663381929e-13`, eşiğin yaklaşık 2,74 katı. Başlangıçta sıfır elektrot yükü yokken 616'sı da değişiyor.
- Girdi script'inin 3×3 kopyalama faktörüyle türetilen yük listesinde 5.544 elektrot, exact toplam değişimi `1.2310152897043736e-12`. Bu türetilmiş input; geometry, solver veya MD sonucu değil.
- Diğer küçük upstream örnekte 480 elektrot için değişim `1.0658141036401503e-13`, fakat o script'te neutrality **off**. Etkin fiziksel sözleşme ihlali diye kullanılamaz.

Bu özel yük büyüklüklerinde değişim tam `N_electrode*2^-52`; tüm double girdiler için böyle olduğu iddia edilmiyor. Saklı/yeniden atanmış bazı varyantlar aynı sayısal vektördür. Her vektörün 49 örtüşen sıra/partition kontrolü bağımsız tekrar veya hata olasılığı değildir.

Sonuç **LEAD ONLY**: gerçek bir post-treatment tutarlılık sorunu adayı, ama ne fiziksel önemi ne maliyet kazancı ne de publication novelty gösterilmiş. Ana itiraz: değişimler mutlak olarak çok küçük ve basit pairwise/compensated sum veya küçük mutation düzeltmesi yeterli olabilir. Düzeltme ağırlıkları, kapasitans, potansiyel/kuvvet/enerji değişimi ve gözlenebilir drift ölçülmedi. Kaynak exact binary64 sınıflandırmayı bu eşikte zorunlu kılıyor diye bir belge de bulunmadı.

Birincil kaynaklar:

- https://github.com/kylincaster/LAMMPS_conp-ME/blob/551b0a9c96a9fbd529795da3b2c82b4c7cbe103a/src_mod/fix_conp_ME.cpp
- https://arxiv.org/abs/2111.06704 — yalnız abstract okundu; iki aşamalı neutrality post-treatment zaten bu çalışmada var.
- https://docs.lammps.org/latest/fix_electrode.html — ayrı güncel paket; kaynak implementasyonu bu fizibilitede denetlenmedi.

## Senden istediğim karar

1. **Net yön seç:** eski FP32 hattına devam, CONP bulgusunu yalnız engineering regression/bug report olarak kapat, yeni bir numerical-software araştırmasına dönüştür veya tamamen dur. En güçlü itirazı ve kararını değiştirecek tek gözlemi söyle.
2. **İddiaları ayır:** doğrulanmış scalar olgu, gerçek-kod reachability çıkarımı, henüz çalıştırılmamış production davranışı, fiziksel sonuç ve yenilik. En fazla sekiz satırlı kanıt/boşluk tablosu yeterli. Okumadığın kaynakları doğrulanmış sayma.
3. **Publishability:** Eski filtreyi bu farklı sözleşmeye zorla taşıma. Bilinen toplama, constraints/projection ve postprocessing yöntemlerini gerçekten açtığın birincil kaynaklarla karşılaştır. Uygun çıktı bir bug report ise bunu açık söyle. Bir araştırma iddiası varsa tek cümlede yaz ve neden sıradan bir fix'ten fazlası olduğunu savun.
4. **En küçük belirleyici kontrol:** Uzun MD yerine önce gerçek post-treatment/reset/final-consumer yolunu izole etmenin neyi kanıtlayacağını belirt. Hangi final-state sözleşmesi meşru? Ne zaman daha accurate summation yeterli? Ne zaman solver/physical error bütçesi baskın? Aynı input/çıktı koşulunda basit kontrolleri ve açık pass/kill şartını tanımla. Yalnız eşiği aşmayı fiziksel önemle eşitleme.
5. **Koşullu 24 saat:** Yeni insan yetkisi verilirse ilk 1–2 saatte yönü öldürebilecek testi, ardından yalnız başarılıysa açılacak fazları öner. Her fazda hazırlık, qualification, runtime, termination, depolama ve kanıt kapanışı tam üst sınırları olsun. Sığmayan planı sığıyormuş gibi yazma. Rapor/audit çoğaltmayı science ilerlemesi sayma. Ana ajan remote işlerin tek sahibi; yardımcı çalışma varsa yalnız yerel ve açık yetkiye uygun olsun.

Genel yerel çalışma bitişi 2 Ekim 2026 09:00 UTC / 12:00 İstanbul. Ayrı CONP fizibilite cap'i 01:05:14 UTC. Bu prompt süreleri uzatmaz; yanıt okunurken geçmiş olabilir. Satın alma, resize, disk tabanını düşürme, eski kanıtı silme, fiziksel WSE, kör yeniden deneme veya otomatik MD başlatma önerme. Güncel VM durumu kontrol edilmedi.

Kısa karar, kanıt/boşluk tablosu, tek öncelikli falsification planı ve kopyalanabilir ajan çalışma emri ver. Gizli düşünce dökümü değil; denetlenebilir kaynak, hesap, varsayım ve karar gerekçesi istiyorum.
