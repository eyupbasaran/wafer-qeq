# Tam Araştırma Kaydı: Cerebras Üzerinde f32 BiCGStab, CG ve Kolektifler

Son birleştirme: 3 Ağustos 2026  
Ana deney dönemi: 15-21 Temmuz 2026  
SDK: Cerebras SDK 2.10.0  
Çalıştırma hedefi: WSE-3 fabric simülatörü  
Aritmetik: float32 (`f32`)

## Teknik özet

Bu araştırma dört pratik soruyla başladı: SDK'nın f32 BiCGStab örneği derlenip çalıştırılabilir miydi; hangi sayısal ve iletişim işlemlerini içeriyordu; indirgemeleri PE satırları/sütunları içinde mi, yoksa iki boyutlu PE bölgesinin tamamında mı çalışıyordu; matris boyutu ve PE yapılandırması değiştiğinde davranış nasıl değişiyordu?

Çalışma sonunda doğrulanmış dört deney, eksiksiz bir eğitim paketi ve SDK ile gelen iki farklı kolektif uygulamasına ilişkin kaynak kodu düzeyinde bir açıklama ortaya çıktı.

Başlıca sonuçlar şunlardır:

1. **Resmî f32 BiCGStab örneği, SDK 2.10.0 WSE-3 simülatöründe başarıyla derlenip çalışmaktadır.** Resmî sürücüyü kullanan iki SPD temel durum ve kasıtlı olarak simetrik olmayan bir durum altı iterasyonda yakınsadı ve bağımsız sayısal kontrolleri geçti.
2. **Örnek; SpMV, AXPY tarzı vektör güncellemeleri, yerel iç çarpımlar ve küresel toplam indirgemelerinden oluşmaktadır.** Altı iterasyonda 13 çözücü SpMV'si, zamanlamaya dâhil 31 çözücü iç çarpım/allreduce dizisi ve 36 iteratif vektör güncelleme geçişi ile bunlara ek üç başlangıç kalıntısı vektör geçişi gerçekleştirir.
3. **“SDK kolektifi” ifadesi fazlasıyla belirsizdi.** f32 BiCGStab örneği normal `collectives_2d` API'sini içe aktarmaz. Bunun yerine daha düşük seviyeli fabric denetimleriyle satır indirgeme, sütun indirgeme ve dikdörtgen yayını işlemlerini açıkça gerçekleştiren ayrı bir örnek kitaplığı olan `benchmarks/benchmark-libs/allreduce`'u içe aktarır.
4. **Örneğe özgü `benchmark-libs/allreduce`, PE dikdörtgeninin tamamı üzerinde tek bir sonuç döndürür.** Satır, sütun ve yayın işlemleri, dikdörtgenin tamamını kapsayan tek bir allreduce işleminin aşamalarıdır. Kare PE ızgaralarıyla sınırlı değildir.
5. **Derleyici tarafından sağlanan normal `collectives_2d` ilkel işlemleri tek boyutludur.** Bir x örneği tek bir satırda, bir y örneği ise tek bir sütunda çalışır. Dikdörtgen genelinde bir sonuç elde etmek için iki eksen açıkça birleştirilmelidir.
6. **Normal `collectives_2d` ilkel işlemlerini kullanan ayrı bir BiCGStab varyantı uygulandı ve doğrulandı.** Değiştirilmemiş hesaplama PE'lerinde memcpy ve standart stencil ile birlikte hem x hem de y örnekleri için yeterli statik kuyruk kaynağı bulunmadığından, nihai tasarım sıfır katkılı bir yardımcı sütun kullandı.
7. **Eşleştirilmiş SPD problemlerinde CG, daha fazla iterasyon yapmasına rağmen BiCGStab'dan daha az çevrim kullandı.** Sabit 4'e 6 ölçekleme taramasında CG, toplamda daha az SpMV, küresel indirgeme ve vektör geçişi yaptığı için %15,70-%23,36 daha az cihaz çevrimi kullandı.
8. **Birleştirilmiş `collectives_2d` BiCGStab varyantı, eşleştirilmiş dört durumun tamamında örneğe özgü allreduce kontrolünden daha yavaştı.** Yerel z uzunlukları 4, 8, 16 ve 32 için ek yük sırasıyla %65,4, %52,6, %37,7 ve %23,9 oldu. Mutlak fark yaklaşık 41.000 çevrim düzeyinde kaldı.
9. **Bütün zamanlama sonuçlarının kapsamı dardır.** Bunlar küçük problemler ve sabit PE yerleşimleri üzerinde tekil, deterministik simülatör gözlemleridir. Fiziksel wafer ölçümleri, varyans tahminleri, genel ölçekleme yasaları veya yalıtılmış kolektif mikrobenchmark sonuçları değildir.

## 1. İlk araştırma özeti ve nihai durum

| İlk veya sonradan eklenen hedef | Nihai durum | Ana kanıt |
|---|---|---|
| BiCGStab kolektiflerinin yalnızca satır/sütun içinde mi, yoksa 2B alan genelinde mi olduğunu belirlemek | İki kitaplık arasındaki önemli ayrımla birlikte tamamlandı | Deney 007 ve 010 ile kaynak incelemesi |
| SDK'nın f32 BiCGStab örneğini derlemek ve çalıştırmak | Tamamlandı | Deney 007 |
| SpMV, AXPY, iç çarpım ve indirgeme bileşenlerini belirlemek | Tamamlandı | Deney 007 uygulama anatomisi ve eğitim paketi |
| En az iki yapılandırma çalıştırıp yakınsama, iterasyon, hata ve çalışma süresini kaydetmek | Tamamlandı | 5'e 5'e 5 ve 4'e 6'ya 8 resmî temel durumları |
| Gerçek anlamda simetrik olmayan bir matrisi test etmek | Tamamlandı | Deney 007 simetrik olmayan uzantısı |
| Aynı SPD sistemlerinde CG ile BiCGStab'ı karşılaştırmak | Tamamlandı | Deney 008 |
| Sabit bir PE ızgarasında problem boyutu artışını incelemek | Tamamlandı | Deney 009 |
| Normal `collectives_2d`'yi ayrı bir BiCGStab varyantına entegre etmek | Tamamlandı | Deney 010 |
| Bunu örneğe özgü allreduce ile karşılaştırmalı olarak ölçmek | Tamamlandı | Deney 010 |
| Başlangıçtan ileri seviyeye eğitim materyali hazırlamak | Tamamlandı | `teaching/bicgstab-on-cerebras` |

## 2. Araştırma zaman çizelgesi

| Tarih | Aşama | Gerçekleştirilen çalışma |
|---|---|---|
| 15 Temmuz 2026 | Resmî örneğin ilk çalıştırılması | Hazırlanan iki f32 BiCGStab temel durumu başarıyla derlendi ve çalıştırıldı. |
| 20 Temmuz 2026 | Bağımsız yeniden üretim | İki resmî temel durum mevcut SDK makinesinde yeniden çalıştırıldı; iterasyon sayıları, son özyinelemeli kalıntılar, çevrimler, cihaz çalışma süreleri ve sayısal kontroller yeniden üretildi. |
| 20 Temmuz 2026 | Simetrik olmayan uzantı | Batı/doğu katsayıları kontrollü biçimde farklı olan bir stencil üretildi ve BiCGStab çalıştırılmadan önce gerçekten simetrik olmadığı kanıtlandı. |
| 20 Temmuz 2026 | Eşleştirilmiş CG karşılaştırması | Resmî CG ana makine girdileri, CG ve BiCGStab'ın aynı iki SPD problemini çözmesini sağlayacak en küçük değişikliklerle uyarlandı. |
| 20 Temmuz 2026 | Sabit ızgara ölçeklemesi | Sabit 4'e 6 PE ızgarasında yerel z = 4, 8, 16 ve 32 için yeni oluşturulmuş dört eşleştirilmiş CG/BiCGStab çifti çalıştırıldı. |
| 21 Temmuz 2026 | Normal `collectives_2d` entegrasyonu | Normal x/y kolektif ilkel işlemlerinden ayrı bir skaler toplam-allreduce bağdaştırıcısı oluşturuldu, BiCGStab'a entegre edildi ve örneğe özgü allreduce ile karşılaştırıldı. |
| 3 Ağustos 2026 | Birleştirme | Bu tek rapor; kaynak kodu, sözleşmeler, özetler, ham kayıt doğrulaması ve eğitim paketi kullanılarak hazırlandı. |

### 2.1 Proje uygulamada nasıl ilerledi?

Çalışma belirgin aşamalar hâlinde ilerledi:

1. İlk yapılacaklar listesini dört somut çıktıya dönüştürdük: kolektif kapsamı analizi, resmî örneğin derlenip çalıştırılması, kaynak bileşenleri haritası ve birden fazla durumu içeren benchmark kaydı.
2. Yerel Windows bilgisayarın kaynak hazırlama ve analiz için uygun, ancak mevcut Cerebras SDK çalıştırma akışı için uygun olmadığını belirledik. Bu nedenle mevcut ve yapılandırılmış Ubuntu bulut makinesi pratik hedef oldu.
3. Başka bir bulut makinesi oluşturmayı veya başlatmayı değerlendirdik; ancak kurulum tekrarını ve maliyeti önlemek için hâlihazırda yapılandırılmış makineyi kullandık. Makine bu çalışma alanının dışından başlatıldı ve ardından SSH üzerinden erişildi.
4. Makine yeniden başlatıldıktan sonra genel adresi değiştiği için ilk SSH hedefi geçersiz kaldı. Doğru mevcut kimliği seçtik, güncel adrese yeniden bağlandık ve adreslerle anahtar malzemelerini araştırma çıktılarının dışında tuttuk.
5. Simülatörü çalıştırmadan önce SDK örneklerini, betikleri, sözleşmeleri ve doğrulayıcıları hazırladık. Böylece hesaplama süresi harcanmadan önce kurulum incelenebilir hâle geldi.
6. Doğrusal sistemler, seyrek matrisler, SpMV, AXPY, iç çarpımlar, indirgemeler, CG, BiCGStab, kaynak eşlemesi, deneyler, alıştırmalar ve sonuç yorumlamayı kapsayan başlangıçtan ileri seviyeye bir eğitim paketi oluşturduk.
7. Ardından resmî BiCGStab temel durumlarını çalıştırıp doğruladık, gerçekten simetrik olmayan bir durum ekledik, SPD girdilerinde CG ile BiCGStab'ı eşleştirdik ve dört boyutlu sabit ızgara taramasını çalıştırdık.
8. Bir takip sorusu önemli bir adlandırma belirsizliğini ortaya çıkardı: BiCGStab örneğinin allreduce'u ile normal `collectives_2d` API'si farklı SDK bileşenleridir. Bu ayrımı ifade etmeden önce içe aktarma grafiklerini ve uygulamalarını yeniden kontrol ettik.
9. Son olarak normal `collectives_2d` x/y ilkel işlemlerinden ayrı bir BiCGStab arka ucu oluşturduk, kuyruk kaynağı sorununu yardımcı sütunla çözdük, dört kontrollü arka uç çiftini çalıştırdık ve kanıt kümesinin tamamını doğruladık.

Her aşamada çalışmaya ilişkin iletişim, haricî bir kanala gönderilmek yerine yerel olarak inceleme için taslak hâlinde hazırlandı.

## 3. Çalıştırma ortamı ve neden uzak bir Linux makinesi kullandığımız

### 3.1 Yerel ve uzak sistemlerin rolleri

Yerel bilgisayar Windows kullanıyordu. Kaynak incelemesi, deney yazımı, sonuçların alınması, doğrulama, raporlama ve eğitim materyalleri için kullanıldı. Cerebras SDK derleyicisi/çalışma zamanı ve konteynerleştirilmiş araç zinciri mevcut bir Ubuntu bulut makinesinde bulunuyordu; bu nedenle derleme ve WSE-3 simülasyonu orada gerçekleştirildi.

Mevcut makinede gerekli SDK kurulumu zaten bulunduğu için bu, pratik ve düşük maliyetli seçimdi. Bulut sunucusunun türü ve ücretlendirme oranı kaydedilmiş araştırma verilerinin parçası olmadığından yeni bir ortam oluşturmadık ve kesin bir bulut maliyeti iddiasında bulunmadık. Operasyonel öneri yalnızca yapılandırılmış makineyi kullanmak ve boşta kaldığında durdurmaktı.

Bulut makinesinin genel adresi bir durdurma/başlatma döngüsünden sonra değişti. Güncellenmiş adresi ve mevcut SSH kimliğini kullanarak yeniden bağlandık. Bu araştırma belgelerinde özel anahtar malzemesi veya makine kimlik bilgisi saklanmamaktadır.

### 3.2 Doğrulanan SDK ortamı

Deneylerde şunlar kullanıldı:

- SDK sürümü 2.10.0;
- resmî temel durum çalışmaları için SDK imaj derlemesi `sdk-202604101435-4586d3f0d8`;
- `cslc` derleyicisi;
- SDK çalışma zamanı ve simülatörü için `cs_python`;
- WSE-3 mimarisi seçimi;
- çevrimden mikrosaniyeye dönüşüm için 850 MHz cihaz saati.

Uzak ortam küçük bir ortam dosyasından yüklendi. Her deneyin kurulum betiği, kaynağı deneye özel çalışma ağacına kopyalamadan önce gerekli komutları doğruladı ve eşleşen SDK örneklerini buldu.

### 3.3 Kurulum ile çalıştırmanın ayrılması

Her deney aynı güvenlik düzenini izledi:

1. `setup_remote.sh` SDK'yı buldu, kaynağı kopyaladı veya üretti, hash'leri hesapladı ve statik doğrulama yaptı.
2. Kurulum aşaması kasıtlı olarak derleme yapmadı ve simülatörü başlatmadı.
3. Ayrı bir çalıştırma betiği benzersiz bir sonuç dizini oluşturdu; derledi, çalıştırdı ve kanıtları kaydetti.
4. Özetleyiciler tabloları ham günlüklerden yeniden oluşturdu.
5. Doğrulayıcılar sayısal koşulları, yapılandırmayı, zamanlamayı ve veri kökenini kontrol etti.

Bu ayrım önemliydi; çünkü pahalı simülatör çalışmasının ne zaman başladığını açıkça gösterdi ve bir kurulum komutunun fark edilmeden uzun bir çalıştırma başlatmasını önledi.

### 3.4 Kanıt disiplini

Araştırma betikleri, deneye bağlı olarak şunları sakladı:

- tam derleme ve çalıştırma komutları;
- kaynak ve üretilmiş sürücü hash'leri;
- SDK ve kitaplık hash'leri;
- girdi problemi parmak izleri;
- derleyici ve çalışma zamanı günlükleri;
- çıkış kodları ve başarı işaretleri;
- simülatör yapılandırması/istatistikleri;
- nihai test düzeneğinin serileştirdiği durumlarda sonuç vektörleri;
- özet CSV/Markdown dosyaları;
- doğrulama kayıtları ve sıkıştırılmış kanıt arşivleri.

Büyük simülatör `stream0` izleri çalışma başına genellikle 0,6-1,6 GB büyüklüğündeydi. Sıkıştırılmış yerel arşivler bu büyük akışları dışarıda bırakırken kaynak kodunu, komutları, günlükleri, meta verileri, ELF/simülatör meta verilerini ve özetleri sakladı. Tam iz ağaçları uzak makinede bırakıldı.

## 4. Çalışmayı anlamak için gerekli kavramlar

### 4.1 `A x = b` doğrusal sistemi

Amaç, aşağıdaki eşitliği sağlayan bir `x` vektörü bulmaktır:

```text
A x = b
```

`A`, operatörü tanımlayan matris; `b`, bilinen sağ taraf; `x` ise bilinmeyen çözümdür. Mevcut bir `x_k` yaklaşımı için kalıntı şöyledir:

```text
r_k = b - A x_k
```

Kalıntı, hesaplanan vektörün denklemleri ne kadar iyi sağladığını ölçer. İleri yönlü çözüm hatası `x_exact - x_k` ile aynı değildir. Küçük bir kalıntı genellikle iyi bir çözüme işaret eder; ancak kalıntı büyüklüğünün ileri yönlü hataya ne ölçüde doğrudan dönüştüğü koşullanmaya bağlıdır.

### 4.2 Seyrek matrisler ve yedi noktalı stencil

SDK örneği, üç boyutlu bir en yakın komşu operatörünü temsil eder. Her bilinmeyen şu değerlerle etkileşir:

- kendi merkez değeri;
- batı ve doğu komşuları;
- güney ve kuzey komşuları;
- alt ve üst komşuları.

Bu, yedi noktalı bir stencil'dir. Matris girdilerinin çoğu sıfır olduğundan yoğun bir `N` çarpı `N` matris saklamak belleği boşa harcardı. Ana makine, referans ve doğrulama için bir CSR matrisi oluşturur; ancak WSE çekirdeği genel CSR dizileri üzerinde gezinmez. Her hesaplama PE'si yedi stencil katsayısı saklar ve yapılandırılmış operatörü doğrudan uygular.

Her PE, yerel bir z parçasına sahiptir. `height` satır, `width` sütun ve PE başına `z` değerinden oluşan bir ızgara için:

```text
N = height * width * z
```

Ölçekleme çalışmasında kullanılan sabit 4'e 6 ızgara için:

```text
N = 24 z
```

### 4.3 SpMV

SpMV, seyrek matris-vektör çarpımı anlamına gelir:

```text
y = A x
```

Bu deneyde SpMV'yi yapılandırılmış stencil gerçekleştirir. PE x/y düzlemindeki komşu alışverişleri standart stencil kitaplığı tarafından yürütülür; z komşuluğu işlemleri ise bir PE'nin sahip olduğu vektör parçasında yerel olarak kalır.

SpMV, vektör değerlerini ve komşu verilerini taşıyıp değer başına görece az aritmetik işlem yaptığı için genellikle baskın çözücü maliyetlerinden biridir.

### 4.4 AXPY tarzı vektör güncellemeleri

AXPY, BLAS'ta şu işlemin kısa adıdır:

```text
y = a*x + y
```

CSL çekirdekleri bu işlemleri DSD vektör taşıma, çıkarma ve `@fmacs` gibi kaynaşık çarp-topla işlemleriyle ifade eder. BiCGStab her iterasyonda AXPY/FMA tarzı altı vektör geçişi, CG ise üç geçiş kullanır.

### 4.5 İç çarpımlar ve neden iletişim gerektirdikleri

Bir iç çarpım şöyledir:

```text
x dot y = sum_i x_i*y_i
```

Her PE yalnızca kendi yerel z parçasının katkısını hesaplayabilir. Bu yerel kısmi skalerler, katılan bütün hesaplama PE'leri arasında toplanmalıdır. Bunun için küresel bir toplam indirgemesi ve ardından sonucun skalere ihtiyaç duyan tüm PE'lere dağıtılması gerekir. Birleşik işlem allreduce'dur.

### 4.6 Reduce, broadcast ve allreduce

- **Reduce**, değerleri birleştirir ve sonucu bir kök düğümde bırakır.
- **Broadcast**, kökteki bir değeri bütün katılımcılara gönderir.
- **Allreduce**, bütün katılımcıların değerlerini birleştirir ve birleşik sonucu bütün katılımcılara geri verir.

Bu araştırmada birbirine karıştırılmaması gereken iki farklı SDK mekanizmasıyla karşılaşıldı:

1. BiCGStab örneğinin kaynak düzeyindeki `benchmark-libs/allreduce` uygulaması;
2. derleyici tarafından sağlanan normal `collectives_2d` API'si.

Aralarındaki ilişki ve farklılıklar Bölüm 11 ve 12'de açıklanmaktadır.

### 4.7 Deneylerde kullanılan kalıntı ölçütleri

Özyinelemeli kalıntı, Krylov yinelemesi içinde güncellenir. SDK skaleri şöyledir:

```text
xi = r dot r = ||r||_2^2
```

Bu değer yakınsama kontrolleri için ana makineye kopyalanır. Durdurma koşulu:

```text
sqrt(xi) / ||b||_2 <= 1e-3
```

ve buna eşdeğer olarak:

```text
xi <= (1e-3 * ||b||_2)^2
```

f32 yineleme aritmetiği kayabileceğinden, sonraki sürücüler döndürülen çözümden yeni bir kalıntıyı da yeniden hesapladı:

```text
r_fresh = b - A*x_returned
```

Göreli geri yönlü hata şöyleydi:

```text
eta_inf = ||b-Ax||_inf / (||A||_inf*||x||_inf + ||b||_inf)
```

Bu ölçüt, hesaplanan çözümü tam hâle getirmek için ölçeğe göre ne kadar küçük bir pertürbasyon gerektiğini sorar. Ana makine/WSE sonsuz norm farkı, ana makine ile cihazdaki yaklaşık uygulamalar arasındaki uyumu ölçer; tam çözüme göre hata değildir.

## 5. CG ve BiCGStab

### 5.1 Conjugate Gradient (CG)

CG, simetrik pozitif tanımlı (SPD) matrisler için tasarlanmıştır. SPD şu anlama gelir:

```text
A = A^T
```

ve:

```text
z^T A z > 0 for every nonzero z
```

CG bu yapıdan yararlanarak kısa ve düşük maliyetli bir yineleme kullanır. Burada incelenen SDK uygulamasında `k` iterasyondan sonra şu işlemleri gerçekleştirir:

| İş kalemi | CG toplamı |
|---|---:|
| SpMV'ler | `1+k` |
| Zamanlanan çözücü bölgesindeki küresel indirgemeler | `1+2k` |
| İteratif vektör güncelleme geçişleri | `3k` |

Baştaki `1`, ilk kalıntının oluşturulmasını ve ilk karesel normunu hesaba katar.

### 5.2 BiCGStab

BiCGStab, genel simetrik olmayan sistemler için kararlılaştırılmış bir iki-eşlenik gradyan yöntemidir. Sabit bir gölge kalıntıyı korur ve BiCG ile sıklıkla ilişkilendirilen düzensiz yakınsamayı yumuşatmak için `omega` tarafından denetlenen ikinci bir düzeltme kullanır.

SDK örneğinin kullandığı önkoşullandırılmamış yineleme şöyledir:

```text
Given b, x0, and tolerance
r_hat = b - A*x0
r = r_hat
p = r_hat
rho = r_hat dot r_hat

repeat:
    v = A*p
    alpha = rho / (r_hat dot v)
    s = r - alpha*v
    t = A*s
    omega = (t dot s) / (t dot t)
    x = x + alpha*p + omega*s
    r = s - omega*t
    rho_old = rho
    rho = r_hat dot r
    beta = (rho/rho_old)*(alpha/omega)
    p = r + beta*(p - omega*v)
    xi = r dot r
until converged
```

Tamamlanmış `k` iterasyon için incelenen uygulama şu işlemleri gerçekleştirir:

| İş kalemi | BiCGStab toplamı |
|---|---:|
| SpMV'ler | `1+2k` |
| Zamanlanan çözücü bölgesindeki küresel indirgemeler | `1+5k` |
| İteratif vektör güncelleme geçişleri | `6k` |

İlk kalıntı kurulumu ayrıca bir vektör çıkarma ve iki vektör kopyalama işlemi gerçekleştirir. Bu üç başlangıç geçişi zamanlanan aralığın içindedir, ancak `6k` iteratif geçiş sütununa dâhil değildir.

### 5.3 İterasyon sayıları neden doğrudan karşılaştırılamaz?

Bir CG iterasyonu ile bir BiCGStab iterasyonu aynı miktarda işi temsil etmez. Bu SDK uygulamalarında:

| Eklenen her iterasyon için | CG | BiCGStab |
|---|---:|---:|
| SpMV'ler | 1 | 2 |
| Küresel iç çarpım/indirgeme dizileri | 2 | 5 |
| Vektör güncelleme geçişleri | 3 | 6 |

Eşleştirilmiş SPD deneylerinde dokuz veya on CG iterasyonunun altı BiCGStab iterasyonundan daha ucuz olmasının nedeni budur.

## 6. Resmî f32 BiCGStab örneğinin kaynak anatomisi

| Kaynak | Sorumluluk |
|---|---|
| [`benchmarks/bicgstab/run.py`](../sdk-examples-v2.10.0/benchmarks/bicgstab/run.py) | Problemi oluşturur, ana makine referansını çalıştırır, verileri aktarır, cihaz aşamalarını başlatır, yakınsamayı kontrol eder, doğrular ve zamanlamayı raporlar. |
| [`benchmarks/bicgstab/bicgstab.py`](../sdk-examples-v2.10.0/benchmarks/bicgstab/bicgstab.py) | NumPy/SciPy ana makine referans yinelemesi. |
| [`benchmarks/bicgstab/src/layout.csl`](../sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl) | PE dikdörtgenini, stencil kitaplığını, memcpy'yi ve örneğe özgü allreduce'u oluşturur. |
| [`benchmarks/bicgstab/src/kernel.csl`](../sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl) | Ana makineden çağrılabilen f32 BiCGStab aşamaları. |
| [`benchmarks/bicgstab/src/blas.csl`](../sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl) | Yerel f32 iç çarpım ve norm ilkel işlemleri. |
| `benchmark-libs/stencil_3d_7pts` | Yapılandırılmış yedi noktalı SpMV ve PE komşu alışverişi. |
| [`benchmark-libs/allreduce`](../sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl) | Örneğe özgü dikdörtgen allreduce durum makinesi. |

### 6.1 Başlatma yolu

Ana makine şunları başlatır:

```text
f_bicgstab_init
f_spmv_Ax
f_residual
f_init_rho
```

Cihaz yerel vektör uzunluklarını ayarlar, `v=A*x0` hesaplar, `r_hat=b-v` oluşturur, bunu `r` ve `p` içine kopyalar, yerel `r dot r` değerini hesaplar ve kısmi değerleri küresel olarak toplar.

### 6.2 Bir iterasyonun çekirdeklere eşlenmesi

| Çekirdek aşaması | Ana işlem |
|---|---|
| `f_spmv_Ap` | `v=A*p` |
| `f_r0_dot_v` | yerel `r_hat dot v`, ardından küresel toplam |
| `f_update_alpha_s_t` | `alpha` hesapla, `s`'yi güncelle, ardından `t=A*s` |
| `f_t_dot_s` | yerel `t dot s`, ardından küresel toplam |
| `f_t_dot_t` | yerel `t dot t`, ardından küresel toplam |
| `f_update_w_x_r_rho` | `omega` hesapla, `x` ve `r`'yi güncelle, ardından küresel `r_hat dot r` |
| `f_update_beta_p_xi` | `beta` hesapla, `p`'yi güncelle, ardından küresel `r dot r` |

Son aşamadan sonra ana makine `xi` değerini cihazdan kopyalar ve başka bir iterasyon başlatıp başlatmayacağına karar verir.

### 6.3 Zamanlama kapsamı

Ana makine tarafından yönetilen sürücüler saatleri eşzamanlar, `f_tic` çağrısını yapar, başlatma ile yakınsama döngüsünü çalıştırır ve ardından `f_toc` çağrısını yapar. Bu nedenle raporlanan cihaz çevrimlerine şunlar dâhildir:

- `tic` sonrası yerel DSD başlatması;
- ilk kalıntı işlemleri;
- zamanlanan bütün çözücü çekirdekleri;
- ana makine tarafından yönetilen komut sıralaması;
- yakınsama için kullanılan, her iterasyondaki cihazdan ana makineye `xi` aktarımları.

Zamanlayıcıdan önceki `f_sync` allreduce işlemi zamanlanan bölgenin dışındadır. Derleme, simülatörün başlatılması, sonraki doğrulama ve günlük toplama cihaz çevrimlerinin dışındadır; ancak daha geniş duvar saati alanlarında yer alır.

Mikrosaniye cinsinden cihaz çalışma süresi çevrimlerden türetilir:

```text
device_runtime_us = device_cycles / 850
```

Bu değer bağımsız bir zamanlama örneği değildir.

## 7. Deney 007: resmî f32 BiCGStab'ın yeniden üretilmesi

### 7.1 Amaç

İlk deney, değiştirilmemiş SDK 2.10.0 f32 BiCGStab örneğini hazırlayıp iki farklı PE/problem yapılandırmasında çalıştırarak güvenilir bir temel oluşturdu. Ayrıca kaynağı SpMV, vektör güncellemeleri, iç çarpımlar ve küresel indirgemelerle eşledi.

Ana kayıt: [Deney 007 README](experiments/007_official_bicgstab_f32/README.md).

### 7.2 Resmî sürücü temel durumları

Standart katsayı profili şöyleydi:

```text
west, east, south, north, bottom, top, center
-1,   -1,   -1,    -1,    -1,     -1,  6+j
```

Sağ taraf deterministikti, başlangıç tahmini sıfırdı, tolerans `1e-3*||b||_2` ve iterasyon sınırı 20 idi.

| Durum | PE ızgarası | PE sayısı | Yerel z | N | Sıfır olmayanlar | İterasyon | Özyinelemeli göreli L2 | Geri yönlü hata | Çevrim | Cihaz süresi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 x 5 | 25 | 5 | 125 | 725 | 6 | 6.53038e-4 | 1.42005e-4 | 69,223 | 81.4388 us |
| `rectangle_4x6_z8` | 4 x 6 | 24 | 8 | 192 | 1,136 | 6 | 6.88694e-4 | 2.34419e-4 | 77,222 | 90.8494 us |

İki çalışma da `SUCCESS!` üretti, sıfır çıkış koduyla tamamlandı ve `xi <= tol^2` koşulunun ilk sağlandığı iterasyonda durdu. Ana makine/WSE çözüm farklarının sonsuz normları `7.6294e-6` ve `1.5259e-5` idi.

20 Temmuz yeniden üretimi; 15 Temmuz'daki iterasyon sayılarını, son cihaz değerlerini, çevrimleri, cihaz çalışma sürelerini, kalıntıları, geri yönlü hataları ve ana makine/WSE farklarını eşleştirdi. Yalnızca daha geniş duvar saati süresi değişti; ana makine ve simülatör düzenlemesini içerdiği için bu beklenen bir durumdu.

### 7.3 İlk matris sınıfı bulgusu

BiCGStab simetrik olmayan matrisleri çözebilen bir algoritmadır; ancak resmî sürücüyle oluşturulan iki matris SPD idi. Tam simetri, Cholesky ayrıştırması, pozitif en küçük özdeğerler ve orta düzey koşul sayıları doğrulandı. Dolayısıyla bu çalışmalar BiCGStab'ın doğru çalıştığını gösterdi, ancak algoritmayı gerçekten simetrik olmayan bir matriste henüz test etmedi.

Bu gözlem iki takip çalışmasına yol açtı:

1. kontrollü, simetrik olmayan bir durum oluşturmak;
2. SPD yapısının garanti edildiği durumda doğal ve daha ucuz yöntem olan CG ile karşılaştırmak.

### 7.4 İlk kolektif bulgusunun gerçek anlamı

Kaynak incelemesi, örneğin içe aktardığı `benchmark-libs/allreduce`'un şu işlemleri yaptığını gösterdi:

```text
satır indirgemesi
-> son sütunda indirgeme
-> son sütunda yukarı doğru yayın
-> her satırda batıya doğru yayın
```

Dolayısıyla **örneğe özgü allreduce**, dikdörtgen PE ızgarasının tamamını kapsar. Başarılı 4'e 6 durum, uygulamanın yalnızca kare değil dikdörtgen ızgaraları da desteklediğini gösterdi.

Bu aşamada ona yalnızca “SDK kolektifi” demek belirsizlik yarattı. Sonraki çalışma, normal `collectives_2d` API'sinin eksen-yerel ilkel işlemlere sahip ayrı bir SDK bileşeni olduğunu ortaya koydu. Bölüm 11 bu terminolojiyi kesin biçimde açıklamaktadır.

## 8. Deney 007 uzantısı: gerçekten simetrik olmayan BiCGStab

### 8.1 Bu durum neden gerekliydi?

Resmî temel durumlar SPD olduğu için BiCGStab'ın CG yerine seçilmesinin temel nedenini sınamıyordu. Resmî Python sürücüsünden oluşturulan bir kopyada yalnızca batı/doğu katsayıları değiştirildi ve matris özellikleri doğrulaması eklendi. CSL çözücüsü, stencil çekirdeği ve kolektif topolojisi değiştirilmedi.

### 8.2 Kontrollü simetrik olmayan yapı

Yeni katsayılar şöyleydi:

```text
west, east, south, north, bottom, top, center
-0.75, -1.25, -1, -1, -1, -1, 6+j
```

Karşılıklı x-komşu girdilerinde bir yön `-0.75`, transpozdaki karşılığı ise `-1.25`'tir. Dolayısıyla `A != A^T` olur. Ortalamaları `-1` olduğundan simetrik kısım `(A+A^T)/2`, SPD temel durumuyla tam olarak aynıdır. Bu durum ilişkisiz bir matris değil, kontrollü bir çarpık-simetrik pertürbasyondur.

Kaydedilen matris kontrolleri şunları içeriyordu:

| Kontrol | Değer |
|---|---:|
| N / sıfır olmayanlar | 192 / 1,136 |
| `A-A^T` içindeki sıfır olmayanlar | 320 |
| `max(abs(A-A^T))` | 0.5 |
| `A-A^T` sonsuz normu | 1.0 |
| Göreli Frobenius simetri kusuru | 0.0720844 |
| En küçük katı köşegen baskınlığı marjı | 0.75 |
| Simetrik kısmın temel durumdan farkı | 0.0 |
| 2-norm koşul sayısı | 8.62353 |

### 8.3 Simetrik olmayan durumun sonucu

| Ölçüt | Sonuç |
|---|---:|
| PE ızgarası / yerel z / N | 4 x 6 / 8 / 192 |
| İterasyon | 6 |
| Yeni hesaplanan göreli L2 kalıntısı | 7.325754e-4 |
| Göreli geri yönlü hata | 2.60531e-4 |
| Ana makine/WSE sonsuz norm farkı | 1.52588e-5 |
| Cihaz çevrimi | 77,221 |
| Cihaz çalışma süresi | 90.8482 us |
| Süreç / SDK durumu | 0 / `SUCCESS!` |

5. iterasyon karesi alınmış toleransın üzerinde kaldı, 6. iterasyon ise altına indi. Yeni hesaplanan kalıntı yakınsamayı bağımsız olarak doğruladı; dolayısıyla sonuç yalnızca özyinelemeli kalıntı kaymasından ibaret değildi.

Eşleştirilmiş SPD temel durumuna göre bir çevrimlik fark, performans sonucu olarak değerlendirilmedi. Tek bir çalışma, matris pertürbasyonunun zamanlamaya etkisi olmadığını gösteremez.

Ana kayıt: [Simetrik olmayan durum sonuçları](experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md).

## 9. Deney 008: eşleştirilmiş CG ve BiCGStab karşılaştırması

### 9.1 Standart CG örneği neden doğrudan karşılaştırılamadı?

Standart SDK CG ana makine örneği şunları kullanıyordu:

- normalize edilmiş, sıfır olmayan bir başlangıç tahmini;
- sabit `6` merkez katsayısı.

BiCGStab temel durumu sıfır başlangıç tahmini ve `6+j` merkez katsayısı kullanıyordu. Bunları doğrudan karşılaştırmak, çözücü seçimi ile problem seçimini birbirine karıştırırdı.

Bu nedenle korumalı bir üretici, resmî CG sürücüsünden `run_spd_comparison.py` dosyasını oluşturdu ve yalnızca bu iki ana makine girdisini değiştirdi. Resmî CG CSL çekirdekleri bayt düzeyinde değiştirilmeden kaldı. Ortaya çıkan CG ve BiCGStab durumlarında matris, sağ taraf, başlangıç tahmini, hassasiyet, tolerans, azami iterasyon, PE ızgarası, stencil, örneğe özgü allreduce, mimari ve zamanlama düzeni eşleştirildi.

### 9.2 Tam karşılaştırma

| Durum | Çözücü | İterasyon | SpMV | Küresel indirgeme | İteratif vektör geçişi | Çevrim | Cihaz süresi |
|---|---|---:|---:|---:|---:|---:|---:|
| 5 x 5, z=5, N=125 | CG | 9 | 10 | 19 | 27 | 53,065 | 62.4294 us |
| 5 x 5, z=5, N=125 | BiCGStab | 6 | 13 | 31 | 36 | 69,223 | 81.4388 us |
| 4 x 6, z=8, N=192 | CG | 9 | 10 | 19 | 27 | 59,176 | 69.6188 us |
| 4 x 6, z=8, N=192 | BiCGStab | 6 | 13 | 31 | 36 | 77,222 | 90.8494 us |

CG, %23,342 ve %23,369 daha az cihaz çevrimi kullandı. Üç iterasyon daha fazla gerektirmesine rağmen üç daha az SpMV, on iki daha az küresel indirgeme ve dokuz daha az iteratif vektör geçişi gerçekleştirdi.

### 9.3 Sayısal karşılaştırma

| Durum | Çözücü | Özyinelemeli göreli L2 | Yeni/yeniden hesaplanan kalıntının sonsuz normu | Göreli geri yönlü hata |
|---|---|---:|---:|---:|
| N=125 | CG | 8.92065e-4 | 0.335216 | 3.56405e-4 |
| N=125 | BiCGStab | 6.53038e-4 | 0.133587 | 1.42005e-4 |
| N=192 | CG | 9.34363e-4 | 0.389361 | 2.87029e-4 |
| N=192 | BiCGStab | 6.88694e-4 | 0.317873 | 2.34419e-4 |

BiCGStab eşiği daha fazla aştığı için bu iki çalışmada daha küçük son kalıntılarla tamamlandı. Bu, durdurma eşiğinin aşılmasıdır; BiCGStab'ın özünde daha doğru olduğunun kanıtı değildir. İki çözücü de aynı yakınsama hedefini karşıladı.

### 9.4 Çözücü seçimi sonucu

Bu SPD sistemlerinde CG, matris yapısından yararlanıp daha az toplam iş tamamladığı için algoritmik olarak daha iyi seçimdir. Matris simetrik olmadığında veya SPD olduğu garanti edilemediğinde BiCGStab değerini korur.

Ana kayıt: [CG ve BiCGStab karşılaştırması](experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md).

## 10. Deney 009: sabit ızgarada yerel uzunluk ölçeklemesi

### 10.1 Deney tasarımı

4'e 6 PE ızgarası, 24 PE sayısı, çözücü kaynakları, mimari, hassasiyet, tolerans, başlangıç tahmini, matris ailesi ve kolektif yolu sabit tutuldu. Yalnızca yerel z uzunluğu değişti:

| Yerel z | N | Sıfır olmayanlar | Koşul sayısı |
|---:|---:|---:|---:|
| 4 | 96 | 544 | 7.425 |
| 8 | 192 | 1,136 | 8.679 |
| 16 | 384 | 2,320 | 9.181 |
| 32 | 768 | 4,688 | 9.335 |

Her CG/BiCGStab çifti yeniden üretildi ve çalışma zamanındaki iki problem parmak izinin de bağımsız olarak sabitlenmiş bir sözleşmeyle eşleşmesi zorunlu tutuldu. Sistematik sıra yanlılığını azaltmak için çözücü sırası durumlar arasında dönüşümlü olarak değiştirildi.

Bu, sabit ızgarada yerel iş/problem boyutu ölçeklemesidir. PE sayısı değişmediğinden ne güçlü ölçekleme ne de zayıf ölçeklemedir.

### 10.2 Tam eşleştirilmiş sonuçlar

| z | N | İterasyon CG/BiCG | SpMV CG/BiCG | İndirgeme CG/BiCG | Vektör geçişi CG/BiCG | Çevrim CG/BiCG | CG tasarrufu |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 9 / 6 | 10 / 13 | 19 / 31 | 27 / 36 | 47,561 / 61,970 | 23.2516% |
| 8 | 192 | 9 / 6 | 10 / 13 | 19 / 31 | 27 / 36 | 59,180 / 77,222 | 23.3638% |
| 16 | 384 | 10 / 6 | 11 / 13 | 21 / 31 | 30 / 36 | 90,811 / 107,723 | 15.6995% |
| 32 | 768 | 10 / 6 | 11 / 13 | 21 / 31 | 30 / 36 | 141,961 / 168,726 | 15.8630% |

CG her çiftte daha hızlı kaldı. z=16 ve z=32'de onuncu iterasyona ihtiyaç duyup toplam işi arttığı için avantajı daraldı.

### 10.3 Tarama genelinde sayısal geçerlilik

| z | Yeni göreli L2, CG | Yeni göreli L2, BiCGStab | Geri yönlü hata, CG | Geri yönlü hata, BiCGStab |
|---:|---:|---:|---:|---:|
| 4 | 4.37608e-4 | 3.12145e-4 | 1.04759e-4 | 8.66318e-5 |
| 8 | 9.34392e-4 | 6.88697e-4 | 2.87029e-4 | 2.34418e-4 |
| 16 | 7.57959e-4 | 9.75346e-4 | 2.67363e-4 | 2.68104e-4 |
| 32 | 7.02141e-4 | 8.72952e-4 | 3.21721e-4 | 2.45925e-4 |

Yeni hesaplanan bütün göreli kalıntılar en fazla `1e-3` idi. Yeniden oluşturulan gösterimde her matris tam olarak simetrikti, Cholesky kontrolünü geçti ve pozitif bir en küçük özdeğere sahipti. Sekiz çalışmanın tamamı `SUCCESS!` üretti, sıfır çıkış koduyla tamamlandı ve 20 iterasyondan önce yakınsadı.

### 10.4 Ne büyüdü, ne büyümedi?

N'nin 96'dan 768'e sekiz kat artması, bu dört durumda CG çevrimlerini 2,984 kat, BiCGStab çevrimlerini ise 2,723 kat artırdı. Bu sonuç, alt-doğrusal asimptotik karmaşıklık kanıtlamaz. Daha fazla yerel vektör işi eklendikçe sabit başlatma/iletişim maliyetlerinin amorti edilmesiyle tutarlıdır; ancak dört gözlem genel bir model kurmak için yetersizdir.

Ana kayıt: [Sabit ızgara ölçekleme sonuçları](experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md).

## 11. Kritik kolektif açıklaması

### 11.1 İki farklı SDK bileşeni

SDK aşağıdakilerin ikisini de içerir:

| Bileşen | Bulunduğu yer | Çağırana sunduğu kapsam | Bu çalışmadaki kullanımı |
|---|---|---|---|
| Örneğe özgü `benchmark-libs/allreduce` | SDK benchmark örnekleri | Dikdörtgenin tamamında tek bir allreduce | Resmî f32 BiCGStab örneği ve CG örneği tarafından içe aktarılır |
| Normal `collectives_2d` | Derleyici tarafından sağlanan CSL kitaplığı | Her PE örneği için seçilen tek bir x satırı veya y sütunu | Yeni Deney 010 bağdaştırıcısı tarafından kullanılır |

Resmî BiCGStab çekirdeği şunu içe aktarır:

```text
../../benchmark-libs/allreduce/pe.csl
```

`<collectives_2d/pe>` veya `<collectives_2d/params>` içe aktarılmaz.

Örneğe özgü allreduce'un tam içe aktarma listesinde `<time>`, `<math>`, `<memcpy/memcpy_switches>` ve `<tile_config>` gibi daha düşük seviyeli modüller bulunur; ancak `collectives_2d` referansı yoktur. Kendi durum makinesi satır indirgeme, sütun indirgeme ve yayın durumlarını açıkça kurar; ardından fabric yollarını ve anahtarları doğrudan yapılandırır.

Bu nedenle en doğru ifade şöyledir:

> SDK, `collectives_2d`'yi içerir; ancak f32 BiCGStab örneği ayrı, örneğe özgü bir allreduce uygulaması kullanır. İkisi de SDK bileşenidir, fakat örnek allreduce'u CSL kaynak/API düzeyinde normal `collectives_2d` API'si üzerine kurulmamıştır.

### 11.2 İlk ve sonraki bulgular neden çelişmiyor?

İlk kaynak incelemesi, `benchmark-libs/allreduce`'un PE dikdörtgeninin tamamı üzerinde tek bir sonuç döndürdüğü sonucuna doğru biçimde ulaştı. Daha sonraki normal API incelemesi de her `collectives_2d` ilkel işleminin tek bir eksen boyunca çalıştığı sonucuna doğru biçimde ulaştı.

Bunlar farklı kitaplıklar hakkındaki farklı ifadelerdir:

```text
örneğe özgü allreduce çağrısı
    = önceden birleştirilmiş, dikdörtgen geneli işlem

normal collectives_2d ilkel işlemi
    = satır-yerel x işlemi VEYA sütun-yerel y işlemi
```

## 12. Deney 010: normal `collectives_2d` entegrasyonu

### 12.1 Amaç

Amaç, BiCGStab'ın indirgeme arka ucunu normal, derleyici tarafından sağlanan `collectives_2d` API'sini kullanan ayrı bir varyantla değiştirmek ve ardından aynı kontrollü SPD durumlarında örneğe özgü `benchmark-libs/allreduce` ile karşılaştırmalı olarak ölçmekti.

Yeni bağdaştırıcı kasıtlı olarak bu BiCGStab çözücüsünün gereksinimleriyle sınırlandırıldı:

- tek bir f32 skaler;
- yalnızca toplama işlemi;
- `n == 1` ve `op == ADD` doğrulamaları.

Bu, yeni bir yerel SDK allreduce'u veya genel bir vektör/tür kolektif uygulaması değildir.

### 12.2 İlk tasarım ve kuyruk kaynağı engeli

Doğrudan yaklaşım, her hesaplama PE'sinde hem x hem de y normal kolektif modüllerini oluşturmaktı. Sabit WSE-3 kaynak atamaları altında bu sığmadı:

| Tüketici | Bir hesaplama PE'sindeki statik kuyruklar |
|---|---|
| memcpy | 0, 1 |
| normal `collectives_2d` eksenlerinden biri | 2, 3 |
| standart yedi noktalı stencil | 4, 5, 6, 7 |

Bir `collectives_2d` ekseni iki kuyruk gerektirir. Her iki eksen için dört boş kuyruk gerekirken memcpy ve standart stencil değiştirilmeden tutulduğunda yalnızca 2 ve 3 numaralı kuyruklar boşta kalıyordu.

Bu durum düşünülebilecek her yeniden tasarımın imkânsız olduğunu kanıtlamaz. İki eksenin doğrudan eklenmesinin bu sabit standart atamalarla sığmadığını gösterir. Stencil'i yeniden yazmak/eşlemek veya daha geniş bir kaynak yeniden tasarımı yapmak kontrollü karşılaştırmanın kapsamı dışındaydı.

### 12.3 Yardımcı sütun çözümü

Her hesaplama satırının doğusuna sıfır katkılı bir yardımcı PE eklendi:

```text
satır başına 6 hesaplama PE'si             yardımcı

C00 -- C01 -- C02 -- C03 -- C04 -- C05 --> H0
C10 -- C11 -- C12 -- C13 -- C14 -- C15 --> H1
C20 -- C21 -- C22 -- C23 -- C24 -- C25 --> H2
C30 -- C31 -- C32 -- C33 -- C34 -- C35 --> H3
                                             |
                                             v y kökü
```

Hesaplama bölgesi 4 satır ve 6 sütun, yani 24 PE olarak kaldı. İletişim bölgesi 4 satır ve 7 sütun, yani 28 PE oldu.

Kaynak yerleşimi şu hâle geldi:

- hesaplama PE'leri: memcpy kuyrukları 0/1, x kolektif kuyrukları 2/3, standart stencil kuyrukları 4-7;
- yardımcı PE'ler: memcpy kuyrukları 0/1, x kolektif kuyrukları 2/3, y kolektif kuyrukları 4/5, stencil yok.

Anahtarlama yeteneğine sahip nihai kolektif renk kimlikleri x = 8/9 ve y = 12/13 idi. 10/11 kimlikleri bu yerleşimde anahtarlama yeteneğine sahip geçerli seçimler olmadığından kullanılmadı.

### 12.4 Dikdörtgen genelinde toplamın oluşturulması

Her skaler allreduce dört eşzamansız aşamada ilerler:

1. `mpi_x.reduce_fadds`, her 7 PE'lik satırı doğudaki yardımcısına indirger. Yardımcı sıfır katkı verdiği için sonuç altı hesaplama PE'sinin toplamıdır.
2. `mpi_y.reduce_fadds`, dört satır toplamını yardımcı sütunda y köküne doğru indirger.
3. `mpi_y.broadcast`, küresel toplamı bütün yardımcı PE'lere geri gönderir.
4. `mpi_x.broadcast`, küresel toplamı her satırda batıya doğru bütün hesaplama PE'lerine gönderir.

Ana bağdaştırıcı dosyaları şunlardır:

- [hesaplama tarafındaki x uç noktası](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl);
- [yardımcı taraftaki x/y kökü](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl);
- [sıfır katkılı yardımcı program](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl);
- [kolektifler yerleşimi](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl);
- [bağdaştırıcıyı kullanan BiCGStab çekirdeği](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/kernel.csl).

### 12.5 Adil kontrol tasarımı

Yalnızca `collectives_2d` koluna yardımcı eklemek, arka uç seçimi ile topolojiyi birbirine karıştırırdı. Bu nedenle örneğe özgü allreduce kontrolü de aynı sıfır katkılı yardımcı sütunla aynı 4'e 7 iletişim dikdörtgenine genişletildi.

İki kol da şunları kullandı:

- aynı 4'e 6 hesaplama PE'leri;
- aynı 4'e 7 iletişim PE'leri;
- aynı matris, `b` ve sıfır `x0` parmak izi;
- aynı f32 BLAS ve standart stencil;
- aynı ana makine sürücüsü ve yakınsama kontrolleri;
- aynı zamanlama sınırları;
- aynı sıfır yardımcı davranışı;
- aynı iterasyon sayısı ve türetilmiş iş sayıları.

Arka uç çalıştırma sırası durumlar arasında dönüşümlü olarak değiştirildi.

### 12.6 Kapsam testi

Zamanlamadan önce hesaplama PE'si `(x,y)` şu katkıyı verdi:

```text
1 + x + 6*y
```

Bu ifade 1'den 24'e kadar olan tamsayıları atar. Yardımcılar sıfır katkı verdi. Tüm hesaplama ızgarası için doğru toplam şöyledir:

```text
1 + 2 + ... + 24 = 300
```

Nihai sekiz arka uç kaydının tamamında hesaplama PE'leri üzerinde minimum = maksimum = 300 sonucu elde edildi. Bu, birleştirilmiş skaler işlemin ayrı satır veya sütun sonuçları değil, dikdörtgen genelinde tek bir toplam ürettiğini kanıtladı.

Bu test, sınanan skaler ADD yolunun kapsamını kanıtlar. Bağdaştırıcının her tür, uzunluk veya işlem için genel bir allreduce olduğunu kanıtlamaz.

### 12.7 Tam performans sonuçları

Sekiz çalışmanın tamamı altı iterasyonda yakınsadı ve zamanlanan aynı çözücü işini gerçekleştirdi: 31 indirgeme, 13 SpMV, 36 iteratif vektör geçişi ve aynı üç başlangıç kalıntısı geçişi.

| z | N | Örnek allreduce çevrimi | c2d çevrimi | Fark | c2d/örnek oranı | c2d ek yükü | Örnek süresi | c2d süresi |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 63,775 | 105,511 | 41,736 | 1.6544 | 65.4% | 75.029 us | 124.131 us |
| 8 | 192 | 79,122 | 120,759 | 41,637 | 1.5262 | 52.6% | 93.085 us | 142.069 us |
| 16 | 384 | 109,839 | 151,268 | 41,429 | 1.3772 | 37.7% | 129.222 us | 177.962 us |
| 32 | 768 | 171,257 | 212,259 | 41,002 | 1.2394 | 23.9% | 201.479 us | 249.716 us |

Örneğe özgü allreduce kontrolü, eşleştirilmiş her durumda daha hızlıydı. Yaklaşık sabit mutlak fark ve küçülen yüzde farkı, daha fazla yerel iş eklendikçe sabit bir kolektif entegrasyon cezasının amorti edilmesiyle tutarlıdır. Bu, betimleyici bir yorumdur; uydurulmuş bir performans yasası değildir.

Bu kontrol değerleri, Deney 009'un özgün 4'e 6 BiCGStab değerleriyle doğrudan karıştırılmamalıdır. Deney 010, her iki kolu da kasıtlı olarak 4'e 7 iletişim dikdörtgenine dönüştürdü; ayrıca kapsam testi ve eşleştirilmiş yardımcı davranışı ekledi.

### 12.8 Sayısal eşdeğerlik

| z | Arka uç | Yeni göreli L2 | Göreli geri yönlü hata | En büyük ana makine/WSE farkı |
|---:|---|---:|---:|---:|
| 4 | Örnek allreduce | 3.1214066e-4 | 8.6635547e-5 | 3.8146973e-6 |
| 4 | `collectives_2d` | 3.1214074e-4 | 8.6636306e-5 | 3.8146973e-6 |
| 8 | Örnek allreduce | 6.8869645e-4 | 2.3442766e-4 | 7.6293945e-6 |
| 8 | `collectives_2d` | 6.8869950e-4 | 2.3441922e-4 | 1.5258789e-5 |
| 16 | Örnek allreduce | 9.7533565e-4 | 2.6812620e-4 | 3.0517578e-5 |
| 16 | `collectives_2d` | 9.7534389e-4 | 2.6810396e-4 | 3.0517578e-5 |
| 32 | Örnek allreduce | 8.7294901e-4 | 2.4590055e-4 | 9.1552734e-5 |
| 32 | `collectives_2d` | 8.7295868e-4 | 2.4595016e-4 | 6.1035156e-5 |

Arka uçlar arasındaki çözüm vektörlerinin en büyük farkı sonsuz normda `9.15527e-5` idi. Farklı kayan nokta indirgeme sırası, bit düzeyindeki küçük çözüm farklarını açıklar; iki sonuç da sayısal kontrolleri bağımsız olarak geçti.

Ana kayıtlar: [Deney 010 tasarımı](experiments/010_bicgstab_collectives_2d/DESIGN.md) ve [Deney 010 sonuçları](experiments/010_bicgstab_collectives_2d/RESULTS.md).

## 13. Karşılaşılan sorunlar ve çözümleri

| Sorun veya belirsizlik | Neden önemliydi? | Çözüm | Genel ders |
|---|---|---|---|
| Yerel Windows makinesi SDK'nın Linux çalıştırma ortamını sağlamıyordu | Derleyici/çalışma zamanı doğrudan yerel bir Windows programı gibi kullanılamıyordu | Derleme/simülasyon için mevcut yapılandırılmış Ubuntu bulut makinesi, analiz/raporlama için Windows kullanıldı | SDK platforma özgüyse kaynak hazırlama ile hedef araç zincirini ayırın |
| Bulut makinesinin genel adresi yeniden başlatma sonrasında değişti | Mevcut SSH hedefi çalışmayı durdurdu | Yeni atanan adres ve mevcut kimlikle yeniden bağlanıldı | Elastik/statik adres yapılandırılmadıkça genel bulut IP'lerini geçici kabul edin |
| “SDK All-Reduce” tek ve yerleşik bir API gibi duyuluyordu | Karşılaştırılan iki ayrı SDK mekanizması bulunduğunu gizliyordu | Kontrol, BiCGStab örneğinin `benchmark-libs/allreduce`'u olarak yeniden adlandırıldı | Yalnızca sağlayıcıyı veya SDK'yı değil, tam kitaplığı adlandırın |
| İlk “kolektif dikdörtgen genelinde” ifadesi, sonraki “collectives_2d eksen-yereldir” ifadesiyle çelişiyor gibi görünüyordu | İfadeler farklı kitaplıklara aitti | Ayrı içe aktarma grafikleri ve anlamları belgelendi | Görünen çelişkileri somut kaynak bağımlılığını kontrol ederek çözün |
| Resmî temel durum matrisleri SPD idi | BiCGStab'ın simetrik olmayan matris yeteneğini sınamıyorlardı | Kontrollü bir batı/doğu çarpık pertürbasyonu ve özellik doğrulamaları eklendi | Matris sınıfını çözücünün adından varsaymak yerine doğrulayın |
| Standart CG girdileri BiCGStab'dan farklıydı | Doğrudan zamanlama karşılaştırması eşleştirilmiş olmazdı | Yalnızca `x0` ve merkez katsayısını değiştiren hash korumalı bir CG sürücüsü üretildi | Çözücü karşılaştırmaları aynı A, b, x0, tolerans ve yerleşimi gerektirir |
| Hesaplama PE'lerinde doğrudan x+y `collectives_2d` sabit kuyruk eşlemesine sığmadı | Stencil, memcpy ve iki eksen mevcut statik kuyrukları aşıyordu | y eksenini barındıran, stencil içermeyen doğu yardımcı sütunu eklendi | Matematik değişmese bile iletişim topolojisi yardımcı kaynaklar gerektirebilir |
| 10/11 aday renk kimlikleri anahtarlama için uygun değildi | Birleştirilmiş kolektif, rastgele renk seçimleriyle doğru derlenemiyordu | Anahtarlama yetenekli x renkleri 8/9 ve y renkleri 12/13 kullanıldı | Donanım yönlendirme renkleri birbirinin yerine geçebilen etiketler değil, yeteneklerdir |
| Deney 010 özetleri doğrulanırken uzak sistem Python'ında NumPy yoktu | Yalnızca doğrulama için gereken bir bağımlılık nihai kaydı engelledi | NumPy tabanlı ikili çözüm yükleme, standart kitaplıktaki `struct` ayrıştırmasıyla değiştirildi | Denetim araçlarını mümkün olduğunca az bağımlılıkla tutun |
| İlk yerel özetleme geçişi kısa süreliğine kopyalanmış yalnızca yedi kayıt gördü | Dosyalar kopyalama tamamlanmadan özetlenmişti | Aktarım tamamlandıktan sonra yeniden çalıştırıldı ve eşleşen hash'lerle sekiz kaydın tamamı alındı | Kanıt aktarımı sürerken bir dizini doğrulamayın |
| Simülatör iz dosyaları çok büyüktü | Her izi yerel makineye kopyalamak zaman ve depolama tüketiyordu | Sıkıştırılmış kanıtlar yerelde saklandı, ham izler uzakta tutuldu | Büyük simülatör kampanyalarından önce sıkıştırılmış kanıt sözleşmesi tanımlayın |
| `setup-manifest.json`, `simulator_started:false` kaydını içeriyor | Sonraki başarılı çalışmaların ardından yanlış yorumlanabilirdi | Bunun nihai çalışma durumu değil, kurulum zamanı kaydı olduğu belgelendi | Meta veriyi yazıldığı yaşam döngüsü aşamasına göre yorumlayın |
| Aynı Deney 010 sonuç ağacına yeniden çalıştırma, yinelenen durum/arka uç anahtarları oluştururdu | Özetleyici belirsiz yinelemeleri kasıtlı olarak reddediyor | Tam yeniden çalıştırmadan önce yeni bir deney dizini veya güvenli arşiv zorunlu tutuldu | Değişmez sonuç grupları denetlenebilirliği kolaylaştırır |

## 14. Doğrulama ve sağlamlık stratejisi

### 14.1 Girdi kimliği

Sonraki deneyler, kanonik `A`, `b` ve `x0` verilerinin bağımsız problem sözleşmesini ve SHA-256 parmak izini serileştirdi. Bir çiftin çalışma zamanı parmak izleri birbirinden veya sabitlenen beklenen değerden farklıysa o çift geçersiz sayıldı.

Sabit ızgara parmak izleri şunlardı:

| z | N | Problem parmak izi |
|---:|---:|---|
| 4 | 96 | `ba6913d494f13a6e903bd183577250b61ad5c992ebd30004f273d32749ce769a` |
| 8 | 192 | `1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57` |
| 16 | 384 | `8db0f1355712b4241734977193a4039927cc0a906060bda6d2e5ee8403ecd41a` |
| 32 | 768 | `1e84892467ab8f1d6682de5896e55ea173af76c167f5e49465a37038f1ecc88b` |

### 14.2 Sayısal doğrulama kapıları

Deneye bağlı olarak doğrulayıcılar şunları zorunlu tuttu:

- sonlu değerler ve NaN/sonsuzluk bulunmaması;
- süreç çıkış kodunun sıfır olması;
- tam olarak bir SDK `SUCCESS!` işareti;
- kesintisiz iterasyon indisleri;
- iterasyon sınırından önce yakınsama;
- ilk doğru durdurma iterasyonu;
- özyinelemeli norm aritmetiğinin tutarlılığı;
- yeni hesaplanan göreli kalıntının en fazla `1e-3` olması;
- geri yönlü hatanın en fazla `1e-3` olması;
- ana makine/WSE çözüm uyumunun ilan edilen sınır içinde olması;
- SPD durumlarında tam simetri, başarılı Cholesky ve pozitif en küçük özdeğer;
- simetrik olmayan durumda sıfır olmayan `A-A^T`, değişmemiş simetrik kısım ve baskınlık/tekil olmama kontrolleri.

### 14.3 Performans atfetme kapıları

Zamanlama karşılaştırmaları yalnızca karşılaştırılan kayıtlarda şu koşullar sağlandığında kabul edildi:

- eşleşen problem kimliği;
- eşleşen yakınsama durumu;
- uygun iterasyon/iş hesabı;
- aynı zamanlama tanımı;
- çift içinde aynı hesaplama topolojisi ve arka uç-kontrol topolojisi;
- geçerli sayısal sonuçlar.

Deney 010 ayrıca çevrim farkının çözücü işine değil kolektif entegrasyona atfedilebilmesi için eşit iterasyon sayıları ile eşit türetilmiş SpMV, indirgeme ve vektör geçişi sayılarını zorunlu tuttu.

### 14.4 Bütünlük kontrolleri

Nihai Deney 010 denetimi; sekiz çözüm dosyası hash'ini kaydedilen SHA-256 değerleriyle, dört çift kimliğinin tamamını ve dönüşümlü çalışma sıralarını, çıkış kodlarını, belge bağlantılarını ve özet kayıt hash'lerini doğruladı.

Nihai doğrulama kaydı şunları bildirdi:

```text
valid: true
backend records: 8
matched pairs: 4
errors: []
```

ve şu hash'leri verdi:

```text
backend_summary.csv  af05de2126437acc6ef1aee6c5a2e603e34f96431e4d83a2c6953d8e30b396d1
paired_summary.csv   801027380f89cc9c3dc6b1c47743ecda1480b461afb432b73d1f7e35e93c7143
```

## 15. Kanıtların desteklediği sonuçlar

Tamamlanan kanıtlar şu ifadeleri desteklemektedir:

- SDK 2.10.0'ın ana makine tarafından yönetilen f32 BiCGStab örneği WSE-3 simülatöründe derlendi ve çalıştı.
- İki SPD temel durumda ve kontrollü, gerçekten simetrik olmayan bir durumda yakınsadı.
- Ana sayısal bileşenleri ve iterasyon başına tam işlem sayıları kaynak kodunda belirlendi.
- Örneğe özgü `benchmark-libs/allreduce`, açık satır, sütun ve yayın durumlarıyla uygulanmış, dikdörtgenin tamamını kapsayan eksiksiz bir allreduce'dur.
- Bu örnek kitaplığı CSL kaynak/API düzeyinde normal `collectives_2d` API'sini içe aktarmaz.
- Normal `collectives_2d` x/y ilkel işlemleri satır/sütun yereldir.
- Yeni dört aşamalı bağdaştırıcı, 24 hesaplama PE'sinin tamamında doğru skaler küresel toplamı üretir.
- CG, daha fazla iterasyon yapmasına rağmen eşleştirilmiş dört SPD ölçekleme durumunun tamamında BiCGStab'dan daha az cihaz çevrimi kullandı.
- Örneğe özgü allreduce kontrolü, eşleştirilmiş dört BiCGStab durumunun tamamında birleştirilmiş `collectives_2d` entegrasyonundan daha az çevrim kullandı.

## 16. Kanıtların desteklemediği sonuçlar

Tamamlanan kanıtlar şunları ortaya koymaz:

- fiziksel WSE donanımındaki performans;
- çalışmalar arası varyans veya güven aralıkları;
- CG'nin BiCGStab'dan her zaman daha hızlı olduğuna dair evrensel bir kural;
- simetrik olmayan sistemlerde CG kullanımı;
- PE sayısına göre genel güçlü veya zayıf ölçekleme;
- dört yerel z değerinden genel bir asimptotik yasa;
- tek bir kolektif ilkel işleminin yalıtılmış gecikmesi/bant genişliği;
- mümkün olan her iki eksenli `collectives_2d` entegrasyonunun yardımcılar gerektirdiği;
- skaler ADD bağdaştırıcısının genel bir allreduce yerine geçtiği;
- SPD ve simetrik olmayan durum arasındaki bir çevrimlik farkın anlamlı olduğu;
- kesin AWS maliyeti.

## 17. Yeniden üretim haritası

Aşağıdaki komutlar, yapılandırılmış bir Linux SDK makinesinde temiz bir kopya bulunduğunu varsayar. Kurulum betikleri güvenli olmayan üzerine yazma işlemlerini kasıtlı olarak reddeder ve bazı özetleyiciler yinelenen başarılı anahtarları kabul etmez.

### 17.1 Resmî BiCGStab temel durumları ve simetrik olmayan durum

```bash
cd ~/cerebras-lab/experiments/007_official_bicgstab_f32
./setup_remote.sh
./run_all.sh
./run_nonsymmetric.sh
```

### 17.2 Eşleştirilmiş CG karşılaştırması

```bash
cd ~/cerebras-lab/experiments/008_cg_vs_bicgstab_spd
./setup_remote.sh
./run_all.sh
```

### 17.3 Sabit ızgara ölçeklemesi

```bash
cd ~/cerebras-lab/experiments/009_cg_bicgstab_spd_scaling
./setup_remote.sh
./run_all.sh
```

### 17.4 `collectives_2d` arka uç karşılaştırması

```bash
cd ~/cerebras-lab/experiments/010_bicgstab_collectives_2d
bash setup_remote.sh
bash run_all.sh
```

Temiz bir Deney 010 sonuç kümesini derleme veya simülasyon yapmadan yeniden doğrulamak için:

```bash
python3 summarize_results.py --experiment-dir .
```

Beklenen sonuç:

```text
Validated 8 backend records and 4 pairs.
```

## 18. Çıktı dizini

### 18.1 Deney 007

- [Genel bakış](experiments/007_official_bicgstab_f32/README.md)
- [Uygulama anatomisi](experiments/007_official_bicgstab_f32/ANATOMY.md)
- [Resmî temel durum sonuçları](experiments/007_official_bicgstab_f32/RESULTS.md)
- [Simetrik olmayan durum sonucu](experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md)
- [Doğrulama kaydı](experiments/007_official_bicgstab_f32/VALIDATION_20260720.md)

### 18.2 Deney 008

- [Genel bakış](experiments/008_cg_vs_bicgstab_spd/README.md)
- [Teknik karşılaştırma](experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md)
- [Doğrulama raporu](experiments/008_cg_vs_bicgstab_spd/VALIDATION_REPORT.md)
- [Taşınabilir HTML raporu](experiments/008_cg_vs_bicgstab_spd/comparison/report/CG_vs_BiCGStab_SPD_report.html)

### 18.3 Deney 009

- [Genel bakış](experiments/009_cg_bicgstab_spd_scaling/README.md)
- [Ölçekleme sonuçları](experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md)
- [Girdi sözleşmesi](experiments/009_cg_bicgstab_spd_scaling/input_contract.json)
- [Doğrulama kaydı](experiments/009_cg_bicgstab_spd_scaling/report/VALIDATION_RECORD.md)
- [Taşınabilir HTML raporu](experiments/009_cg_bicgstab_spd_scaling/report/Fixed_Grid_CG_BiCGStab_Scaling_report.html)

### 18.4 Deney 010

- [Genel bakış](experiments/010_bicgstab_collectives_2d/README.md)
- [Tasarım](experiments/010_bicgstab_collectives_2d/DESIGN.md)
- [Sonuçlar](experiments/010_bicgstab_collectives_2d/RESULTS.md)
- [Deney sözleşmesi](experiments/010_bicgstab_collectives_2d/experiment_contract.json)
- [Girdi sözleşmesi](experiments/010_bicgstab_collectives_2d/input_problem_contract.json)
- [Arka uç özeti](experiments/010_bicgstab_collectives_2d/results/backend_summary.csv)
- [Eşleştirilmiş özet](experiments/010_bicgstab_collectives_2d/results/paired_summary.csv)
- [Doğrulama kaydı](experiments/010_bicgstab_collectives_2d/results/validation.json)

### 18.5 Eğitim paketi

Başlangıçtan uzmanlığa eksiksiz paket [Cerebras Üzerinde BiCGStab](teaching/bicgstab-on-cerebras/README.md) konumundadır. Paket şunları içerir:

- sekiz oturumluk plan ve bir günlük atölye;
- öğrenci rehberi ve eğitmen rehberi;
- laboratuvar kılavuzu;
- denklemden kaynak koduna adım adım inceleme;
- alıştırmalar ve çözümler;
- sözlük ve hızlı başvuru sayfası;
- sonuç yorumlama rehberi;
- eşleştirilmiş CG/BiCGStab dersi;
- sabit ızgara ölçekleme dersi;
- sunum dosyası ve ileri okumalar.

Gelecekteki her eğitim güncellemesine bir düzeltme aktarılmalıdır: Eski materyalde “SDK kolektifi dikdörtgen genelindedir” denilen yerlerde “BiCGStab örneğinin `benchmark-libs/allreduce`'u dikdörtgen genelindedir” denmelidir. Normal `collectives_2d` ilkel işlemleri eksen-yereldir.

## 19. Önerilen sonraki deneyler

En faydalı sonraki adımlar şunlardır:

1. **Yalnızca çalıştırma ölçümlerini tekrarlayın.** Simülatör değişkenliğini nicelendirmek ve zamanlama karşılaştırmalarını kararlı hâle getirmek için hücre başına birden fazla tekrar kullanın.
2. **Skaler bir kolektif mikrobenchmark oluşturun.** Aynı topolojiyi ve veri yükünü koruyarak çözücü olmadan örneğe özgü allreduce ile birleştirilmiş `collectives_2d` yolunu zamanlayın.
3. **PE topolojisini ayrı olarak tarayın.** Matris ailesini, koşullanmayı veya yerel z'yi aynı anda değiştirmeden PE sayısını ve dikdörtgen en-boy oranını değiştirin.
4. **Daha fazla matris sınıfını test edin.** Kontrollü simetri bozukluğu şiddeti, koşullanma ve seyreklik panelleri ekleyin.
5. **Önkoşullandırmayı inceleyin.** Bu deneylerde ne CG ne de BiCGStab önkoşullandırılmıştı.
6. **Kaynakların yeniden eşlenmesini araştırın.** Yeniden tasarlanmış bir stencil'in veya alternatif kuyruk atamasının iki `collectives_2d` eksenini yardımcılar olmadan hesaplama PE'lerinde barındırıp barındıramayacağını belirleyin.
7. **Daha büyük kolektif veri yüklerini test edin.** Mevcut bağdaştırıcı yalnızca tek bir f32 ADD skalerini destekler.
8. **Mümkünse fiziksel WSE donanımında çalıştırın.** Donanım performansına ilişkin kararlar alınmadan önce simülatör sonuçları yeniden doğrulanmalıdır.

## 20. İlk kolektif sorusunun nihai yanıtı

Doğru yanıt, hangi kolektif uygulamasından söz edildiğine bağlıdır:

> f32 BiCGStab örneği; satır indirgeme, sütun indirgeme ve yayını açıkça birleştirerek dikdörtgenin tamamında tek bir allreduce oluşturan kendi `benchmark-libs/allreduce` uygulamasını kullanır. Normal `collectives_2d` API'sini kullanmaz. Normal `collectives_2d` ilkel işlemlerinin kendileri ayrı PE satırları veya sütunları içinde çalışır; dikdörtgen genelinde bir allreduce iki eksenden açıkça oluşturulmalıdır.

Bu ayrım, araştırmanın kolektif iletişime ilişkin en önemli sonucudur.
