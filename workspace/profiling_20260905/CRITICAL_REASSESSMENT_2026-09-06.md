# Eleştirel araştırma değerlendirmesi ve güncellenmiş karar planı

Tarih: 6 Eylül 2026. Kapsam: hocanın geri bildiriminden sonra yapılan QEq profil, kontrol, çoklu satır ve optimizasyon çalışmaları. Bu belge bir plan güncellemesidir; yeni VM, derleme, simülatör, veri edinme veya fiziksel donanım çalıştırması değildir. Eski kaynaklar, başarısızlık kayıtları, sonuçlar ve sunum sürümleri korunur.

## 1. Karar

Uygulama ve ölçüm altyapısında gerçek ilerleme var. Mevcut sonuçlar güçlü bir haricî yönteme üstünlüğü veya genellenebilir bir araştırma katkısını henüz göstermiyor. Bu, projenin yayımlanamayacağının kanıtı değildir; şu anki performans iddiasının kanıt sınırıdır.

Bir sonraki ana iş, resmî genel SDK SpMV ile eşit işi karşılaştıracak adaptörü ve ölçüm sözleşmesini hazırlamaktır. Paralelde daha büyük, gerçekten kimyasal sistemlerin veri ve kaynak gereksinimleri çözülmelidir. R1 unroll denemesi ana sıradan çıkarılır; yalnızca güçlü karşılaştırmaya hazırlık için gerekirse tek, sınırlı temel-uygulama iyileştirmesi olarak geri alınabilir. Yeni unroll faktörleri, geniş yerleşim taramaları ve daha ayrıntılı profil kampanyaları şimdilik bekler.

Bu güncelleme, `NEXT_EXPERIMENTS.md` sonundaki “önce R1 unroll” önerisinin yerine geçer. Temmuzdaki soyut çizelgeleme/CMPS araştırması ayrı bir kanıt hattıdır: aşağıdaki solver sonuçları o hattın teoremlerini doğrulamaz veya çürütmez; mühürlü kampanyalarını da etkinleştirmez.

## 2. Sonuçların gerçek değeri

| Kanıt | Değerlendirme | İzin vermediği sonuç |
|---|---|---|
| Tampon sıfırlama: 1.196.301 → 781.717 çevrim, %34,6555 azalma | Büyük ve tekrarlanmış bir uygulama kazanımı. Standart vektör işleminin etkisini gösteriyor ve sonraki karşılaştırmaların temelini güçlendiriyor. | Yeni iletişim algoritması veya mevcut iyi uygulamalara %34,66 üstünlük. Eski temelde kolay giderilebilir maliyet vardı. |
| R3 unroll2: 988.488 → 925.451 çevrim, %6,3771 azalma | Daha küçük fakat gerçek tam-çözüm kazanımı; 22 zamanlama-dışı alan bit düzeyinde aynı. Kazanç mevcut tam çözüm zarfında ölçüldü. | R1'den hızlı olma, ölçeklenebilirlik veya tek başına araştırma yeniliği. Mekanizmanın komut düzeyinde açıklaması henüz yok. |
| Optimize kontrol/exact: 781.717 / 822.868 çevrim | Test edilen eski exact yolunun kontrolü geçemediğini gösteren yararlı negatif sonuç: %5,2642 daha uzun. Bu yolun genişletilmesine karşı kanıt. | Bütün sonraki co-pack yollarının veya seçici halo yöntemlerinin kötü olduğu. Test edilen eski yol hâlâ tam vektörleri yayıyor. |
| Aynı toleranslı R1/R3: 832.521 / 988.488 çevrim | Daha kısa P-gather aralığının tam çözüm avantajına yetmediğini bu uygulamada gösteriyor. PE sayısı, yerel iş, topoloji ve FP32 gruplama birlikte değişiyor. | Ağ gecikmesinin tek başına açıklanması veya “çoklu satır yanlış fikirdir” hükmü. |
| Eski toleransta R3 host referansı: yardımcı residual geçiyor, scaled KKT 5,5233e-6 ile 5e-6 sınırını aşıyor | Kimyasal kabul doğruluğuna kadar geçen sürenin neden gerekli olduğuna somut örnek. Ortak rtol=5e-6 ile iki geometri de 46 güncellemede kabul edildi. | Yeni bir nümerik teorem veya orijinal toleransla başarısız bir cihaz çözümü iddiası; ilk başarısızlık host referansındaydı. |
| Daha düşük etkili SpMV profili: %2,6557 ek süre | Optimizasyonu seçmek için daha kullanılabilir ölçüm. Önceki R3 geniş profilinin %19,13 etkisiyle yapılan ayrıntılı atıfları sınırlandırıyor. | Solver hızlanması veya bütün fazların nedensel olarak açıklanması. |

Yüzdeler farklı temel sürümlere ve solver ayarlarına ait. Toplanamaz veya çarpılarak tek bir toplam hızlanma diye sunulamaz. %34,66 sonucu 43 güncellemeli eski koşuldadır; eşleştirilmiş çoklu satır sonuçları daha sıkı ortak toleransla 46 güncellemelidir.

Kanıt kaynakları: [tampon optimizasyonu](zero_fill_v1/README.md), [eski yolların eşleştirilmiş karşılaştırması](matched_paths_v1/README.md), [R1/R3 çözümü](multirow_v1/solve_v1/README.md), [nümerik bulgu](multirow_v1/device_v1/README.md), [SpMV profili](multirow_v1/spmv_profile_v1/README.md), [unroll sonucu ve analiz düzeltmesi](multirow_v1/unroll2_v1/README.md).

### Kaynak kullanımı bakımından önceki yorumun düzeltilmesi

R1 tek çözüm gecikmesinde daha iyi. R3, 105 yerine 35 aktif hesaplama PE'si kullanıyor. Güncel R3 unroll sürümü tarihsel R1'den %11,1625 daha uzun sürerken aktif hesaplama PE sayısı üçte bir. R3'ü bütünüyle başarısız saymak bu dengeyi gözden kaçırır.

Yalnızca tanımlayıcı `aktif hesaplama PE × çevrim` çarpımı R1 için 87.414.705, orijinal R3 için 34.597.080, unroll R3 için 32.390.785'tir. Sonuncu tarihsel R1'in yaklaşık %37,05'idir. Bu çarpım I/O/servis PE'lerini, toplam ayrılmış fabric alanını, eşzamanlı yönlendirme kısıtlarını ve enerji tüketimini içermez. Ölçülmüş throughput, üç eşzamanlı çözüm veya enerji verimliliği sonucu değildir. Uygulama çok sayıda bağımsız küçük QEq çözümü gerektiriyorsa araştırmaya değer bir hipotez olur; mevcut tek MD sistemi bunu varsayılan hedef yapmaz.

## 3. Hocanın eleştirilerinin yeniden değerlendirilmesi

**Güçlü olduğu noktalar:** SpMV olgun bir alandır; resmî/yerleşik uygulamaları karşılaştırmadan kendi kontrolümüze göre kazanımın rekabet değerini bilemeyiz. Partition, vektör sahipliği ve fiziksel yerleştirme ayrı kararlardır. Yalnızca iletişim aralığını kısaltmak yeterli değildir. Tam solver ve hazırlık maliyetlerine bakmak somut olarak işe yaradı: %34,66 kazanım bu incelemeden çıktı.

**Koşullu öneriler:** RCM bant genişliği sezgisidir, iletişim hacmini optimize eden bir graph/hypergraph partitioner değildir. Bizim 35-PE grafında toplam uzak-x ihtiyacını 1.643'ten 1.665'e çıkarırken en kötü PE ihtiyacını 84'ten 72'ye indiriyor. Hangi ölçütün işe yaradığı rota ve çalışma süresiyle sınanmalı. Sadece daha dar banttan hızlanma çıkaramayız.

Overlap da otomatik kazanç değildir. 35-PE identity yerleşiminde 4.239 nonzero'nun yalnızca 289'u (%6,82) yerel girdilerle hesaplanabiliyor. Bu, örtülebilecek işin sınırlı olabileceğine işaret eder; çevrim payı veya Amdahl üst sınırı değildir. Önce seçici halo, sonra aynı sahiplikle overlap ölçülmelidir. [Partition kanıtı](partition-audit-v1/audit-v1.md)

**Fazla kesin yorumlanmaması gereken nokta:** Zamanın çoğu SpMV olsa bile uygulama kimya açısından önemli olabilir. QEq'yi hızlandıran bir HPC çalışmasının yeni kimya üretmesi şart değildir. Araştırma iddiası, gerçek iş yüküne faydayı ve teknik katkıyı göstermelidir. Buna karşılık “kimyaya özgü yöntem” dersek iki RHS, doğruluk, değişen H, tekrarlanan çözümler veya fiziksel yapıdan hangi ek faydayı aldığımızı ölçmeliyiz.

Bizde “%99 SpMV” iddiasını destekleyen kanıt yok. R3 odaklı profilde yerel aritmetiğin ortalama PE-yerel zaman payı %28,78; vektör alışverişi bu aralığın dışında. Kalanı saf iletişim diye adlandıramayız. Güncel R1 için aynı odaklı ölçüm bulunmuyor ve faz ortalamaları tam çözümün kritik yoluna doğrudan çevrilemez.

## 4. En büyük araştırma riskleri

1. **Temsil gücü:** CHO105 frame sıfırda 4.239/11.025 matris girdisi nonzero, yani doluluk %38,44898. Seyrek saklama geçerlidir, fakat bu oldukça küçük ve görece yoğun örneğin büyük yerel-etkileşimli sistemleri temsil ettiği gösterilmiş değildir. Sürekli bu örneği ayarlamak yanlış uygulama rejimine uyum sağlayabilir. Küçük N için dense/blok yaklaşımının uygulanabilirliği de kontrol edilmeli; resmî hypersparse çekirdek otomatik olarak her boyutta en iyi yöntem sayılmamalı.
2. **Dağıtım:** Mevcut ölçülmüş kontrol bütün iki vektörü her PE'ye yayıyor. FP32 vektör staging tek başına PE başına 8N byte, tüm P hesaplama PE'sinde 8NP byte gerektirir; diğer durum ve izler buna eklenir. Mevcut uygulama N=105, R=1/3 ve identity sahipliğine kısıtlıdır; daha büyük veri yalnızca komut satırı parametresi değiştirerek çalıştırılamaz. Seçici veri iletimi henüz performansla doğrulanmış değil.
3. **Yanlış temel karşılaştırması:** Bizim SpMV + SDK AllReduce, resmî genel SDK SpMV değildir. Güçlü haricî karşılaştırma eksikliği doğrulama testleriyle kapatılamaz.
4. **Zamanlama sınırı:** Mevcut solver süresi çalışma içindeki kontrolleri ve kayıtları içerir. Bunu minimal SDK çekirdeğiyle doğrudan karşılaştırmak adil olmaz. Host aktarımı, derleme, matris kurma ve çizelge hazırlığı da mevcut solver çevriminin dışında kalır.
5. **Gelecek bilgisi:** 16 frame'in union grafını önceden bilmek offline replay avantajıdır. Canlı MD için yalnızca o ana kadar bilinen neighbor-list/skin bilgisi, yeniden kurma sıklığı ve maliyeti hesaba katılmalı.
6. **Yenilik:** Loop unroll, vektör sıfırlama, iki RHS, standart halo ve overlap bilinen araçlardır. Bunların iyi bir sistem tasarımında birleşmesi değerli olabilir; şu an açıklanmış ve genişçe sınanmış bir rekabet üstünlüğü yok.

CHO17 aynı CHO kuvvet alanını kullanan farklı, daha küçük bir doğruluk örneğidir; daha büyük sistemlerde genellenebilirliği göstermez. Mevcut 16 frame de 16 bağımsız sistem sayılmaz. Daha büyük veri için mevcut lisans/uygulanabilirlik/kimya ve exporter yeterlilik kapıları korunur; bu plan onları geçmiş saymaz.

## 5. Birincil kaynakların karara etkisi

- **Resmî genel SDK SpMV:** 2-D matris ve vektör dağıtımı kullanıyor, nonzero yük dengesini dikkate alan yeniden sıralama öneriyor. İlk haricî WSE çekirdek karşılaştırmamız olmalı; yedi-noktalı stencil CG örneği QEq'nin yerine kullanılamaz. [SDK 2.10 SpMV](https://raw.githubusercontent.com/Cerebras/sdk-examples/rel-sdk-2.10.0/benchmarks/spmv-hypersparse/README.rst), [SDK CG](https://raw.githubusercontent.com/Cerebras/sdk-examples/rel-sdk-2.10.0/benchmarks/conjugate-gradient/README.rst)
- **Adaptasyon gereği:** Standart SDK sürücüsünün katsayıları rastgele değiştiren dalı ve kendi ürettiği x, bizim gerçek H ve vektörlerle değiştirilmelidir. `is_weight_one` adından semantik çıkarılmamalı; veri yolunun gerçek davranışı doğrulanmalı. Girdi/çıktı sahipliği farkı hesaba katılmalı. [Sabit sürüm sürücü](https://raw.githubusercontent.com/Cerebras/sdk-examples/rel-sdk-2.10.0/benchmarks/spmv-hypersparse/run.py)
- **QEq geçmişi:** Pipelined CG ve sparse approximate inverse preconditioning QEq için çalışılmıştır. Bunların WSE'de kurulum, ek vektörler ve doğruluk dahil üstün olduğu ayrıca sınanmalı. [O'Hearn ve diğerleri, ICS 2019](https://par.nsf.gov/servlets/purl/10110353)
- **Uygulama araçları:** LAMMPS iki sistemin paralel çözümünü ve Kokkos'ta matrix-free seçeneğini belgeliyor. PETSc yerel blok hesabını veri transferinin başlangıcı ve tamamlanması arasına yerleştiriyor. Bu tekniklerin adları yenilik iddiamız olamaz. [LAMMPS](https://docs.lammps.org/fix_qeq_reaxff.html), [PETSc MatMult_MPIAIJ](https://petsc.org/release/src/mat/impls/aij/mpi/mpiaij.c.html)
- **Wafer collectives:** Daniele'nin ortak yazarlı çalışması collective modelleri ve algoritmaları için karşılaştırmadır; bütün seyrek halo veya tam QEq çözümünü kapsayan tek baseline değildir. Oradaki hızlanma oranları bizim SDK/cihaz koşullarımıza aktarılamaz. [Near-Optimal Wafer-Scale Reduce](https://arxiv.org/html/2404.15888v4)

Bu kaynaklar 6 Eylül'de hedefli olarak yeniden kontrol edildi. Bu bir tam literatür taraması veya bütün yenilik ihtimallerini dışlayan inceleme değildir.

## 6. Güncellenmiş aşamalar ve karar kapıları

### A. Önce karşılaştırma sözleşmesi ve haricî çekirdek adaptörü

İlk somut çıktı: yeni, sürümlenmiş bir SDK-baseline sözleşmesi ve host-only adaptasyon/doğrulama testleri. Tek geometri ve dondurulmuş H ile başla. Daha fazla tuning sonucu görmeden girdileri ve karşılaştırma sınırlarını sabitle.

- Aynı gerçek FP32 H, diagonal, iki RHS yön vektörü, boyut, PE sayısı ve mimari/derleyici sürümü. Kayıtlı başlangıç/orta/son yön vektörleri ve inaktif RHS durumu ile kontrol; seçim performansa göre yapılmaz.
- Bir RHS'li resmî çekirdek için iki çarpımın toplam işini ölç; bizim iki-RHS işimizi tek çarpımla karşılaştırma. Matris kurulumu paylaşılabiliyorsa maliyeti iki kez yazma.
- İki ayrı ölçüm: **native çekirdek** kendi yerleşiminde; **PCG'ye hazır işlem** aynı dağıtılmış p durumundan aynı dağıtılmış Ap durumuna, gereken yeniden dağıtım dahil. Bizim tarafta gather + yerel SpMV aynı sınır içinde. Var olan gather ve aritmetik faz maksimumlarını toplayıp yeni ölçüm üretme.
- Giriş/çıkış doğrulaması iki tarafta eşdeğer; timer, senkronizasyon ve timed kontrol politikası açık. Eski tam solver kontrolleri silinmez. Minimal benchmark ayrı bir kaynak/çıktı sürümüdür; tam QEq hızlanması sayılmaz.
- Tam solver karşılaştırmasından önce, gerekirse ayrı bir düşük-kayıtlı performans modu tanımla ve mevcut denetimli sürüme karşı doğrula. Yalnızca tanısal kayıtları kaldırmak için açık bir değişiklik listesi gerekir; breakdown/nonfinite kontrolleri, collective-safe hata iletimi, convergence/refresh ve son bağımsız doğruluk kontrolleri korunur. Flag collective'leri pahalı göründükleri için kaldırmak güvenli bir varsayım değildir. Bu mod henüz uygulanmadı ve eski sonuçların yerine geçirilmez.
- Farklı toplama düzeninde bitwise tarihsel eşitlik şartı koyma. Bağımsız FP64 ürün doğrulaması kullan; tam solver aşamasında mevcut gerçek residual ve kimyasal kabul sınırları geçerli. Yöntem karşılaştırmasında aynı iterasyon sayısı şart değil, aynı kabul doğruluğuna ulaşma şart.
- Sıfır değerli union slotlarını kaldırmak ayrı bir değişikliktir. Her iki uygulamanın matematiksel nonzero'su ve saklanan slotları raporlanır; union'dan vazgeçmenin kurulum/yenileme etkisi gizlenmez.
- Tam image bellek, servis/rota kaynakları, SDK uyumu ve sahipsiz veri/eksik çıktı kontrolleri runtime'dan önce tamamlanır. Uygun adaptasyon yoksa “karşılaştırılamadı” denir; stencil veya yanlış veriler ikame edilmez.

**Karar:** Resmî yöntem PCG'ye hazır işlemi eşit veya daha iyi yapıyorsa, onu güçlü solver temeli olarak ele al. Mevcut özel iletişim yolunu sonuç elde etmek için genişletme. Bizim yöntem kazanırsa, önce boyut/yoğunluk etkisini sınayıp sonra üstünlük iddiasına geç.

### B. A ile paralel: temsil edici veri ve ölçek yeterliliği

İlk çıktı: bir gerçek daha büyük aday için veri kaynağı, kuvvet alanı/koşul uygunluğu, exact exporter, per-PE bellek ve yaklaşık simülasyon iş yükü kontrol listesi. Henüz edinilmemiş veriyi var sayma; gerekli dış onayları kullanıcıya tek bir somut liste olarak sun.

Yeterlilikten sonra küçük ilk pilot; olumluysa araştırma setini CHO105 + en az iki daha büyük gerçek boyut + bağımsız ikinci yapı/trajectory yönünde genişlet. Bunlar gelecekteki kabul hedefidir, hazır veri değildir. Yalnızca N artışına değil derece, yoğunluk, koşulluluk, neighbor değişimi ve PE başına işe bak. Fiziksel sınır etkileşimlerini yeniden oluşturmadan matrisi kopyalamak ölçek kanıtı sayılmaz.

Sabit N'de değişen P ile aynı N/P'de değişen N deneylerini ayır. Bellek nedeniyle çalışmayan vakalar ve başarısız doğruluk sonuçları rapordan çıkarılmaz. Gelecek 16 frame'in union'u kullanılıyorsa yalnızca offline replay sonucu olarak etiketlenir.

**Karar:** Daha büyük uygun veri veya ölçeklenebilir veri temsili yoksa “genellenebilir QEq hızlandırması” hedefini ilerlemiş sayma. Bu engeli çözmeden CHO105 ayar taramalarına dönme.

### C. Temsil edici veride bir partition ve iletişim hipotezi seç

Identity/RCM yanında yük ve halo hacmini dikkate alan tek basit dengeli yöntemi değerlendir. Aynı N, aynı P, fiziksel şekil ve doğruluk altında yerel nnz, en kötü PE işi, tekil halo, kaynak PE sayısı, link yükü ve bellekle aday seç. RCM tek başına güçlü partition baseline'ı değildir.

Sonra aynı sahiplikte optimize tam-gather veya güçlü SDK temeli ile basit doğru halo karşılaştırılır. İlk halo kazanmıyorsa rota/mesaj başlangıcı, packing veya düşük yerellik nedenleri incelenir; sonuçtan bağımsız yeni yol ailesi açılmaz. Overlap, bu doğru halo'nun üzerine ayrı müdahaledir. Asenkron kaynak kodu veya daha az word-hop, ölçülmüş örtüşme/hızlanma sayılmaz.

**Karar:** Hazırlık ve doğruluk dahil tam işlem avantajı yoksa aynı hipotezin geniş taramasını durdur. Basit partition/halo kazanıyorsa katkıyı buna uygun anlat; yalnızca karmaşık tasarımı önceden seçtiğimiz için koruma.

### D. Yalnızca kanıtlanan aday için tekrarlanan tam QEq

Eşit kabul doğruluğuna toplam süreyi ölç: H/neighbor güncelleme, predictor, preconditioner/rota hazırlığı, çözüm ve charge reconstruction. Derleme ve tek seferlik host aktarımı ayrı gösterilir; amortizasyon ufku belirtilir. Host saniyeleriyle simülatör çevrimlerini toplayıp fiziksel çalışma süresi üretme.

Setup tekrar kullanımının başabaş koşulu, aynı zaman biriminde `ek setup maliyeti < birikmiş çözüm tasarrufu` olmalıdır; gelecekteki frame bilgisi kullanılamaz. CPU/GPU uygulama karşılaştırması gerekiyorsa aynı fizik ve kabul doğruluğu ile gerçek wall-clock ölçülür. Simülatör süresi CPU/GPU süresine bölünmez.

Bu aşamada QEq'ye özgü fayda için tek hipotez seçilebilir: örneğin değişen adımlarda geçerli setup/rota yeniden kullanımı. Warm start, iki RHS veya SAI'nın adı katkı değildir; güçlü mevcut yöntem üstündeki marjinal faydası, ek maliyeti ve doğruluğu gösterilmelidir.

## 7. Değerlendirme standardımız

- Başarı ölçüsü geçen test, paketleme veya kampanya sayısı değildir. Bunlar güvenilirlik koşullarıdır. Araştırma ilerlemesi bir belirsizliği kapatmalı veya güçlü karşılaştırmada fayda göstermelidir.
- Her sonuç için temel sürüm, matematiksel iş, zaman sınırı, doğruluk, kaynak kullanımı ve veri kapsamı yanında yazılır. Mevcut ham simülatör sonuçlarına güven yüksek; rekabet üstünlüğü ve genellik değerlendirmesi eksik kanıt nedeniyle açıktır.
- İki aynı simülatör tekrarı deterministik yeniden üretimi destekler. Dağılım, donanım gürültüsü veya fiziksel performans kanıtı değildir. Ölçüm etkisi ve derleyici-layout etkileri göz ardı edilmez.
- Sayısal doğrulama korunur; aynı-aritmetik optimizasyonda bitwise karşılaştırma güçlü bir kontrol, farklı geçerli algoritmada mutlak bir şart değildir. Kimyasal kapılar sonuca göre gevşetilmez. Host rapor uyumsuzluğu düzeltmeleri ayrı sürümde ve açık kayıtta tutulur.
- Evrensel “%X olursa yayınlık” eşiği yoktur. Güçlü temel üzerinde küçük ama tutarlı, açıklanmış, yaygın bir kazanç; zayıf temele karşı büyük tek-vaka yüzdesinden daha ikna edici olabilir. Bu karşılaştırmalı bir değerlendirmedir, kabul garantisi değildir.
- Mevcut sistem mühendisliği, sağlam ve genellenebilir bir çalışma haline gelebilir. Bugünkü iki standart optimizasyon ve tek-vaka negatif bulgular böyle bir makalenin bütün kanıtı değildir.

**Durdurma/yön değiştirme koşulu:** Güçlü genel baseline bütün işlemde eşit veya daha iyi kalırsa ve gerçek tekrarlanan QEq'den doğrulanmış ek fayda bulunamazsa, özel çizelge kampanyalarını genişletme. Güçlü baseline'ı kullanarak daha somut bir solver sorusuna dön veya çalışmayı açıkça karşılaştırmalı yöntem/ölçek analizi olarak yeniden çerçevele. Kazanç yalnızca CHO105'teyse bunu teşhis örneği olarak koru; genel hızlanma diye sunma.

Bu turda yapılan işlem: mevcut kayıtların yeniden okunması, ana oranların yeniden hesaplanması, üç bağımsız eleştirel inceleme ve hedefli birincil kaynak kontrolü. Yeni performans sonucu üretilmedi. Aktif plan bu belgeye göre güncellendi.
