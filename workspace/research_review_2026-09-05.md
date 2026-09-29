# Hocanın geri bildirimi üzerine araştırma değerlendirmesi

Tarih: 5 Eylül 2026. Bu belge yerel kaynakların ve mevcut sonuç kayıtlarının salt okunur incelenmesine dayanır. Yeni deney sonucu veya uzaktan çalıştırma izni değildir. Eski kaynak, protokol, sonuç ve sunum sürümleri değiştirilmemiştir.

## Karar önerisi

QEq araştırma hedefi korunmalı; öncelik sırası değişmeli. Yeni iletişim çizelgelerini genişletmeden önce tam solver profili, iyi kurulmuş seyrek iletişim baseline'ı ve birden fazla satır/PE eşlemesi değerlendirilmelidir. CHO105 doğruluk ve mekanizma kontrolü olarak tutulmalı, ölçeklenebilirliğin ana kanıtı olmamalıdır.

Mevcut çalışma güvenilir bazı dar karşılaştırmalar içeriyor. Bunlar güçlü bir SpMV veya QEq performans katkısının henüz kanıtı değil. SDK AllReduce kullanan kontrol bütün ölçülmüş dikdörtgenlerde en hızlı kalıyor. Bunun nedenini ayrıntılı profil olmadan genel bir donanım veya kimya açıklamasına bağlayamayız.

## Kaynaklardan doğrulanan mevcut durum

- Her PE bir atom ve H'nin bir satırını tutuyor. Eşleme kaynak atom indeksinden row-major PE indeksine yapılıyor.
- H için diagonal değer, satır uzunluğu ve en çok 66 kolon/değer çifti tutuluyor. Yerel çarpım seyrek; iki RHS aynı satır döngüsünde işleniyor.
- Birleşik 16-frame komşuluk yapısı kullanılıyor; o frame'de bulunmayan birleşik kenarların katsayısı sıfır olabiliyor.
- Hem SDK-AllReduce kontrolü hem ölçülmüş özel 2-D gather yolu iki tam vektörü PE'lere yayıyor. Mevcut ölçülmüş iletişim yalnızca satırın ihtiyaç duyduğu girdilerle sınırlı değil.
- Kontrol, bizim SpMV hesabımız ile SDK'nın AllReduce modülünün birleşimidir. SDK'nın genel SpMV algoritmasıyla yapılmış bir karşılaştırma değildir.
- Gather tamamlandıktan sonra SpMV başlıyor. Ölçülmüş M3 yolunda gather ile yerel SpMV örtüşmüyor.
- Birleşik grafın 2.074 yönsüz kenarı var; ortalama derece 39,505. Bu, ölçülmüş mesaj sayısı veya fiziksel komşu sayısı değildir. Frame sıfır için yönsüz etkileşim sayısı 2.067, ortalama derece yaklaşık 39,37'dir.
- Yeni seçici M4 yolu için kabul edilmiş performans sonucu bu incelemede bulunmadı. Eski kaynak ledger'ları sonraki başarısız girişimleri açıklamadığından, bunlardan uzak makinenin mevcut durumu çıkarılmadı.

Temel kaynaklar:

- [M3 kaynak kodu](wafer-qeq/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve.csl), rank:64, veri yapısı:69, SpMV:308, gather:617.
- [CHO105 açıklaması](wafer-qeq/experiments/006_cho105_sparse_wse/README.md), girdi:32–46, mimari:56–67.
- [Tam solver ölçümü](wafer-qeq/experiments/006_cho105_sparse_wse/M3_PCG_FULL_SOLVE_RESULT.md).
- [Eski araştırma planı](wafer-qeq/docs/research-plan.md). Burada zaten spatial mapping, iki RHS, trajectory ve tam solver hedefleri bulunuyor; uygulanabilir güncel çalıştırma protokolü yerine geçmez.

## Profilin söylediği ve söylemediği

M3 Gate C, aynı binary'deki kontrol için 1.196.301 toplam cycle ve 43 gather_p aralığının toplamında 255.162 cycle raporluyor. Oran %21,329'dur. Bu toplamlar referans saatle düzeltilmiş PE'ler arası zaman zarflarıdır; ağ donanımının tek başına süresi değildir.

Kalan süre ayrı ayrı ölçülmüş değil: dokuz gather_x çağrısı, scalar allreduce'lar, sparse çarpım, vektör güncellemeleri, Jacobi uygulaması, residual yenilemeleri, başlangıç/son doğrulaması ve charge reconstruction içeriyor. Dolayısıyla ne '%99 SpMV' ne de 'iletişimin tamamı %21' diyebiliriz.

Yalnızca bu %21,329'luk bölümü değiştirip diğer her şeyi sabit tuttuğumuz basit Amdahl hesabında, gather iki kat hızlanırsa yaklaşık 1,119 kat toplam hızlanma; tamamen ortadan kalkarsa yaklaşık 1,271 kat hızlanma olur. Bunlar yeni mapping/solver için üst sınır değildir. Mevcut zaman zarflarını ideal, ayrışabilir maliyetler gibi alan önceliklendirme hesaplarıdır.

Yeni profilin ayrı göstermesi gerekenler:

1. Vektör girdilerinin gather/halo ile elde edilmesi ve bekleme.
2. Yerel sparse aritmetik, mümkünse yerel/uzak kolona bağımlı işler.
3. Scalar reduction'lar ve çağrı sayıları.
4. Vektör güncellemeleri ve preconditioner uygulaması.
5. Residual replacement, convergence ve charge reconstruction.
6. Başlangıç, validasyon ve tanısal ölçüm maliyeti.
7. Her PE'nin süre dağılımı ve bitişi geciktiren kritik yol.

Yeni barrier'lar ekleyerek mevcut akışı değiştirmemek, timer overhead'ini ölçmek, iç içe zamanları iki kez toplamamak gerekir. İletişim beklemesi geç üreten PE'den de kaynaklanabilir; yalnızca ağ maliyeti diye adlandırılmamalıdır. Tanısal binary ile performans referansının farkı açık tutulmalıdır. Host aktarımı ve kurulum ayrı raporlanmalı; tam uygulama hızlanması iddiasında bunlar da hesaba katılmalıdır.

## Partition ve reordering yorumu

Partition üç karar içerir: satırların PE'lere sahipliği, girdilerin hangi PE'de tutulduğu ve bu grupların fiziksel 2-D mesh'e yerleşimi. Eşit satır sayısı eşit iş anlamına gelmez; nonzero sayısı ve yerel bellek yükü de dengelenmelidir.

PE p için hesap:

    y_p = H[p, local] x_local + H[p, remote] x_halo

Buradaki diagonal blok, PE'nin sahip olduğu kolonları ifade eder; yalnızca H_ii elemanları değildir. Birden fazla atom/PE, aynı PE'deki farklı atomların etkileşimlerini de yerel hesaba dönüştürebilir.

Bir atom/PE ile reordering off-diagonal bağımlılıkları yerel yapmaz; iletişim mesafesini veya yoğunluğunu değiştirebilir. Yerellikten fayda için atomları gruplamak ve bu grupları uygun PE'lere yerleştirmek gerekir. Daha çok atom/PE'nin her durumda daha hızlı olacağı da varsayılamaz: paralellik, bellek ve yük dengesi maliyetleri vardır.

RCM matrisi diagonal hale getirmez; indeks sırasını değiştirerek bant genişliğini azaltmayı hedefler. Simetrik permütasyon H' = P H P^T nonzero sayısını ve spektrumu korur. Kolonlar, tüm RHS'ler, atom özellikleri ve sonuçların ters eşlemesi tutarlı permüte edilmelidir. Daha dar bant, daha az halo veya daha kısa WSE süresi garantisi değildir. Yeni toplama sırası f32 sonuçlarını değiştirebileceğinden genel doğruluk karşılaştırması bitwise eşitliğe dayanamaz; bağımsız residual ve kimyasal toleranslar korunmalıdır.

Ölçülecek partition çıktıları: PE başına satır/nonzero/bellek, yerel nonzero payı, tekil halo girdisi sayısı, farklı uzak veri sahibi sayısı, gönderilen kelime/mesaj sayısı, fiziksel hop uzunlukları, en yoğun link ve yerleştirme/çizelge kurulum maliyeti. Graph edge-cut tek başına yeterli değildir; aynı vektör girdisi bir PE'deki çok sayıda nonzero tarafından yeniden kullanılabilir. Hypergraph tabanlı iletişim hacmi modelleri bu yüzden anlamlı bir karşılaştırmadır.

## Overlap önerisi

Denenecek temel sıra: halo transferini başlat; yerel kolonlara bağlı çarpımları yap; gerekli uzak girdiler hazır olduğunda uzak terimleri tamamla. Daha ileri sürümde gelen paketlerin hazır ettiği satırlar kademeli işlenebilir.

Bu yaklaşım yerleşik bir yöntemdir. PETSc MPIAIJ MatMult kodu VecScatterBegin, yerel blok çarpımı, VecScatterEnd, uzak blok katkısı sırasını kullanır. WSE üzerinde fayda ayrıca gösterilmelidir; asenkron çağrı yazmak örtüşmenin gerçekleştiğini kanıtlamaz. Aynı PE'nin işlem kaynakları, buffer'lar ve task bağımlılıkları çakışabilir. Bir atom/PE'de iki RHS için yalnızca iki diagonal çarpımın hazır olması, gizlenebilecek işi çok sınırlar.

## İlgili çalışmalar ve doğru baseline'lar

- [Cerebras genel hypersparse SpMV](https://github.com/Cerebras/sdk-examples/tree/master/benchmarks/spmv-hypersparse): 2-D matris blokları, dağıtılmış x/y, nonzero dengesizliği için reordering önerisi. Aynı H üzerinde incelenmesi gereken temel baseline. Kaynak sürümü ve mimari uyumu doğrulanmadan mevcut WSE-3 binary'sine hazır kabul edilmemeli.
- [SDK CG](https://sdk.cerebras.net/csl/code-examples/benchmark-conjugate-gradient): 7-point stencil. Genel QEq grafıyla aynı veri bağımlılıklarına sahip değildir; scheduling ve reduction incelemesi için yararlıdır.
- [Near-Optimal Wafer-Scale Reduce](https://arxiv.org/html/2404.15888v4): genel reduction modeli ve algoritmaları. Scalar reduction tarafı için doğrudan ilgili; sparse halo exchange'in bütün karşılaştırmalarını tek başına karşılamaz.
- [PETSc MPIAIJ kaynak kodu](https://petsc.org/release/src/mat/impls/aij/mpi/mpiaij.c): yerel/uzak blok ayrımı ve örtüşmeye izin veren SpMV düzeni; MatMult_MPIAIJ fonksiyonu.
- [O'Hearn, Alperen, Aktulga, ICS 2019](https://par.nsf.gov/servlets/purl/10110353): dinamik yük modelleri için iletişim azaltan pipelined CG ve sparse approximate inverse preconditioning. QEq iletişimi ve preconditioner yeniliği iddiaları için doğrudan ilgili.
- [LAMMPS QEq](https://docs.lammps.org/fix_qeq_reaxff.html): iki RHS'nin paralel çözümü mevcut; Kokkos'ta matrix-free seçenek de var. Bunları tek başına yenilik sayamayız.

Bu inceleme hedefli bir kaynak taramasıdır; kapsamlı bir yenilik taraması veya yayımlanabilirlik garantisi değildir.

## Kimya bağlantısının sınanması

Zamanın çoğunun SpMV'de geçmesi QEq'nin uygulama önemini ortadan kaldırmaz. Araştırma katkısı açısından belirleyici soru, yöntemin QEq'nin yapısından ne ölçülebilir fayda sağladığıdır: aynı H için iki RHS, tekrarlanan MD adımları, komşuluk ve katsayı değişimleri, charge constraint, conditioning ve fiziksel doğruluk.

İki RHS ve warm start zaten bilinen tekniklerdir. Mevcut kod da iki RHS'yi aynı sparse traversal'da işler. İleri çalışma, bunların WSE'deki ek faydasını güçlü baseline'a karşı ve maliyetleri dahil ölçmelidir. Bir frame üzerindeki charge/enerji doğrulaması tam MD trajectory kararlılığının kanıtı değildir.

16-frame birleşik grafı önceden bilmek offline replay'e özgü bir avantajdır. Canlı MD'ye genellemede gelecekteki frame'lerin komşuluğu bilinemeyeceğinden, güncel neighbor list/skin, yeniden çizelgeleme sıklığı ve amortizasyon açıkça hesaba katılmalıdır.

## Yenilenmiş çalışma sırası

| Aşama | Somut çıktı | Sonraki karar |
|---|---|---|
| 1. Mevcut solver profili | Cycle dökümü, PE dağılımları, instrumentation etkisi | En büyük azaltılabilir maliyet hangi işlem? |
| 2. Offline partition analizi | İndeks, mekânsal sıralama, RCM ve dengeli graph partition; birden çok satır/PE için bellek/halo raporu | Hangi eşleme yerel işi artırıp kritik iletişimi azaltıyor? |
| 3. Basit güçlü baseline | Satır blokları ve yalnızca gereken girdileri taşıyan halo; uygun sürümde SDK genel SpMV karşılaştırması | Özel çizelge temel algoritmadan daha iyi mi? |
| 4. Ölçüme göre tek müdahale | Halo baskınsa paketleme/overlap; reductions baskınsa fusion veya numerik olarak doğrulanmış pipelining; iterasyon baskınsa predictor/preconditioner | Tam QEq çözümü, eşit doğrulukla hızlanıyor mu? |
| 5. Gerçek genelleme | Birden fazla gerçek boyut, en az ikinci yapı/trajectory, sabit N ve sabit PE deneyleri, kurulum maliyeti | Sonuç tek CHO105 vakasının ötesinde tekrarlanıyor mu? |

İlk atom/PE adayları küçük bir k taramasıyla seçilebilir; örneğin 1, 4, 16. Bunlar deney tasarım adaylarıdır, mevcut ABI'nin desteklediği seçenekler değildir. Bellek ölçümü daha büyük değerleri gerekçelendirirse tarama genişletilir. Aynı N üzerinde değişen k, PE sayısını da değiştirir; buna saf reordering kazancı denmemelidir. Sıralama yöntemleri sabit N, PE sayısı, k ve solver ayarları altında karşılaştırılmalıdır.

Daha büyük kimya testi, küçük H'nin block-diagonal kopyalarından oluşmamalıdır. Fiziksel yoğunluk/cutoff korunarak sınır etkileşimleri yeniden kurulmuş gerçek sistem veya gerçek dış kaynaklı snapshot gerekir. Her yeni H için solver varsayımları ve bağımsız numerik doğruluk kontrol edilir.

Önce bütün kombinasyonları kapsayan büyük bir compiler/scheduler kampanyası başlatmak yerine, bu aşamaların ilk üçü sonuçlanmalıdır. Profil başka bir darboğaz gösterirse öncelik oraya kaydırılır. Sağlam doğruluk kontrolleri korunur; bilimsel ilerlemenin ölçütü geçen paketleme testlerinin sayısı değil, güçlü baseline'a karşı açıklanmış ve tekrarlanmış çözüm avantajıdır.

## Yayın için karar ölçütü

Bir atom/PE eşlemesi, standard reordering veya bilinen overlap tek başına yeterli katkı değildir. Savunulabilir ilerleme; uygun baseline üzerinde eşit doğrulukta tam QEq maliyetini azaltmalı, mekanizması ayrı deneylerle açıklanmalı ve birden fazla gerçek problemde sınanmalıdır. Simülatör çalışması fiziksel donanım sonucuyla eş tutulmamalı; CPU/GPU karşılaştırmasında doğrudan cycle sayıları oranlanmamalıdır.

Profil ve güçlü baseline'lardan sonra QEq'ye özgü ek fayda çıkmazsa, çalışma açıkça genel sparse solver/iletişim yönüne yeniden çerçevelenebilir. O durumda literatür ve yayın iddiası da buna göre değiştirilmelidir.
