# QEq kabul arayüzü için 2 Ekim karar planı

Amaç, Pro'nun yeni değerlendirmesini kaynak kodu ve birincil literatürle sınamak ve gerçekten yayınlanabilir bir katkıya doğru ilerlemektir. Yayınlanabilirlik hedefi korunur; dosya sayısı, başarılı doğrulama veya bir mühendislik notu bu hedefin gerçekleştiği anlamına gelmez. Yeni sonuç olumlu olmak zorunda değildir.

## Yetki ve süre

Kullanıcı, yeni Pro yanıtını analiz edip planlamayı ve bugün öğlen 12:00'ye kadar çalışmayı istedi. Yanıt dosyası 1 Ekim 2026 22:29:55 UTC'de, yani 2 Ekim 01:29:55 İstanbul'da oluşturuldu. Başlangıçta gözlenen saat 22:30:07 UTC. Bu çalışmanın bitişi 2 Ekim 2026 09:00 UTC, yani 12:00 İstanbul'dur. Bu, önceki 1 Ekim penceresinden ayrı bir yetkidir; sonraki günlere taşınmaz.

Pro yanıtının SHA-256 kimliği: `6f4782f36e08ed352f007baf1cdb92098dd27e5d9646a395bd58f0669352d8c4`. Önceki bilimsel durum `5272cc8678edba025f5a361977e10d5410e6d853`, son dokümantasyon güncellemesi `ccf4fbf921d63cc22757f95ed806cc3f80383fca` commit'idir. Yeni çalışma önceki kanıtları değiştirmez.

İlk aşama yalnız yerel kaynak incelemesi ve birincil literatürdür. Yeni makine, resize, satın alma, saklanan kanıtı silme, disk tabanını düşürme veya fiziksel WSE yetkisi yoktur. Native derleme ve simulator işi bu planda yoktur. Mevcut VM'nin 1 Ekim öğlenki durumu güncel canlı durum değildir. Bir remote işlem gerekirse root önce kimlik, boot, süreç, guard ve kaynak durumunu doğrular; belirsiz işi yeniden başlatmaz. Süre sonunda yeni science başlamaz; kanıt ve açık sorunlar kapatılır.

## Pro yanıtını nasıl sınayacağım

Ana öneri makul: genel FSAI veya Cerebras hızlanması iddiasına geri dönmek yerine exact kabul arayüzünün gerçek ihtiyacını test etmek. Ancak önerilen uygulama ihtiyacı, exact aritmetiğin doğruluğundan ve filtre hızından ayrı bir önkoşuldur. Bir tüketicinin aritmetik olarak tutarlı karar istemesi ile bizim bu tüketiciyi varsaymamız aynı şey değildir.

1. Mevcut kodda `q`'nun üreticiden tüketiciye akışını izleyeceğim. Yalnız history predictor, deney acceptance gate'i ve kanıt yazımı varsa bunları gerçek MD tüketicisi gibi sunmayacağım.
2. Pinned upstream kaynak ve birincil dokümanlardan uygulama sözleşmesini kontrol edeceğim. Genel yük korunumu, tam olarak bizim FP32 `2^-24` scaled-neutrality kararını gerektirdiğini kanıtlamaz.
3. Pro'nun guard ve 320-bit kapasite hesabını bağımsız matematiksel kontrolle değerlendireceğim. Bilinen exact summation tasarımı yeni bir teorem sayılmaz. Bu kontrol bir benchmark değildir.
4. Zaman ve kaynak önerilerini mevcut tam rezervlerle karşılaştıracağım. Kısa eski gözlemlerden yeni dar timeout çıkarmayacağım.

## E1 gerçek kullanım gerekliliği

En geç başlangıçtan iki saat sonra, 2 Ekim 00:30:07 UTC'de karar verilecek; yeterli kanıt daha erken oluşursa iki saat doldurulmayacak.

Geçiş koşulu: exact represented-FP32 neutrality kararını gerektiren tanımlı bir tüketici ve yanlış kararın bu tüketici açısından anlamlı maliyet veya doğruluk sonucu. Dış tüketici bulunmadıysa bunun bulunmadığı incelenen kapsam açıkça yazılacak; dünyada hiç bulunamayacağı iddia edilmeyecek.

Durdurma koşulu: gerekçe yalnız kendi deneyimizin eşiği olarak kalıyorsa genel uygulama/performance araştırması durur. Bu durumda E2 veya yeni trajectory kampanyası otomatik başlamaz. Eldeki dar mühendislik bulgusu korunur, fakat yayın hedefi tamamlandı denmez. Kullanım gerekliliği icat edilmez ve eşiği değiştirmek için geriye dönük onay üretilmez.

Çıktı: tek bir karar notunda kaynak-kod bağlantıları, birincil kaynaklar, geçiş/durma kararı ve bu kararı değiştirecek somut eksik gözlem.

## E2 güçlü exact kontrol

Yalnız E1 geçerse açılır. En çok üç saatlik geliştirme ve qualification rezervi; bütün qualification, termination ve kanıt kapanışı bitiş saatine sığmalıdır.

Kollar: korunmuş lattice filtre; sade outward-rounded FP64 hata sınırı ve integer fallback; exact karşılaştırmayı son yuvarlamadan önce yapan pratik integer kontrol. Mevcut ortamda güvenli biçimde derlenebiliyorsa küçük compiled accumulator dahil edilir. Derlenemezse güçlü compiled kontrol yenildi denmez. Ordinary FP64 ve fsum yalnız tanı kontrolüdür.

Aynı finite native contiguous FP32 domain, aynı predicate ve refusal/zero davranışı korunur. Boolean üretim arayüzü ile audit arayüzü ayrı değerlendirilir. Girdi hazırken çağrı, allocation ve çıktı serbest bırakılması aynı sınırda ücretlendirilir. Candidate decoder/float dönüşümünü paylaşmayan ham-kelime integer oracle ve yeni guard/boundary/subnormal fixture'ları kullanılır. Synthetic başarı kimyasal genelleme değildir.

Exact mismatch qualification'ı durdurur. Daha sade güçlü kontrol aynı gereği daha ucuza karşılarsa lattice performance yönü durur. Uygulama ihtiyacı varsa daha sade çözüm tercih edilebilir; bu tek başına yeni araştırma katkısı değildir.

## E3 için bugünkü admission sınırı

Pro'nun önerisi üç politika, beş solver, bütün önceden belirlenen trajectory'ler ve altı dengelenmiş tam tekrardır. Her kampanya için önerilen tam rezerv 4.950 saniye; altısı 29.700 saniye, yani 8 saat 15 dakikadır. Bu rezerv henüz uygulanmış harness için doğrulanmış değildir.

E1'in iki saatlik ve E2'nin üç saatlik üst sınırları eklendiğinde yeni source qualification hariç 13 saat 15 dakika gerekir. Başlangıçtaki pencere yaklaşık 10 saat 30 dakikadır. Dolayısıyla Pro'nun tam programı bugün için baştan kabul edilmiş değildir. Eski 3.960 saniyelik iki-kol rezervi azaltılmaz; daha az tekrar veya kolay frame seçimi tam E3'ün yerine geçirilmez. Geçerli yeni prospective sınırlar ve tüm kaynak hazırlığı gerçekten fit etmedikçe E3 başlamaz.

Eski remote new-seed attempt disk tabanında durdu ve ACK edildi. Tekrar çalıştırılmaz. Yeni source namespace'i bile ancak 8 GiB taban üzerine retained, temporary, archive büyümesi ve güvenlik payı karşılanıyorsa düşünülebilir. Bütçe/depola­ma değişikliği kullanıcı kararı gerektirir.

## Başarı ve kapanış

Yayın hedefinin karşılanması; gerekçeli kullanım, önceki yöntemlerden ayrılan katkı, güçlü kontrollere karşı doğruluk/maliyet kanıtı ve tekrar üretilebilir deney gerektirir. Bu öğelerin biri yoksa hedef tamamlanmış değildir. Somut negatif E1/E2 kararı yine gerçek araştırma ilerlemesidir; ancak daha dar başarı diye yeniden adlandırılmaz.

Bir ana protokol, bir karar/sonuç tablosu ve gerekli bağımsız reconciliation yeterli hedeflerdir. Yeni audit yalnız devam/durma kararını değiştiren bir açığı kapatıyorsa yapılır. Bu yeni plan veya nihai makale taslağı için eski GitHub geçmişi otomatik değiştirilmez; önce sonuçlar doğrulanır.
