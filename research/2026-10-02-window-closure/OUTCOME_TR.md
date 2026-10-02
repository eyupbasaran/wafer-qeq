# 2 Ekim araştırmasının sonucu

Bu çalışma boş sonuçlanmadı: güncel OpenMM Reference uygulamasında belgelenen yakınsama koşuluyla çelişen dönüşler ve eski CONP/ME bütünleştirmesinde eksik statik bağ kuvvetleri gösterildi. Yayın açısından değerlendirmem, **güçlü bir hata raporu ve kısa bir sayısal yazılım doğrulama makalesi adayı** elde ettiğimiz yönünde. Tam araştırma makalesi için yeterli özgünlük ve pratik önem henüz gösterilmiş değil. Bu değerlendirme hakem veya bakımcı kararı değildir.

## En güçlü kanıtlar

OpenMM 8.6.1'in resmi Reference uygulamasında, üç pertürbasyonlu elektrot geometrisinin her birinde bütün yükler sıfır dönerken gerçek projekte artık, istenen toleransın tam sekiz katı oluyor. Sabit yük veya dış alan bulunmadığı için bu özel karşı örnek ikinci bir elektrostatik uygulamaya ihtiyaç duymuyor. Test edilen yarım potansiyel yalnız yaklaşık 8,29 mikrovolt; büyük fiziksel etki çıkarılamaz.

Ayrı ana gruptaki 504 seçilmiş statik uç noktanın yerel PME kontrolünde 44 tolerans ihlali var. Bunlar 504 bağımsız kimyasal sistem veya rastgele üretim örneği değil. Kaynak kodundan türetilen boyut sınırı, daha önce çalıştırılmamış iki boyuttaki 12 kayıtlı yöntem–boyut–tekrar sonucunu doğru öngördü. Son tam rasyonel model de küçük bir `||Ap||` değerini yakınsama sayan kuralın yuvarlama olmadan yanlış sonuç verebileceğini gösteriyor; kullanılan matematik yeni bir yöntem olarak sunulmuyor.

Eski CONP/ME'deki ayrı statik vakada, bilerek denge konumundan uzaklaştırılmış bağlı molekülün yaklaşık 105,9 kcal/mol/angstrom büyüklüğündeki kuvvet bileşeni eksik kalıyor. Tek kaynak dosyasındaki onarım bu bileşeni geri getirirken yük, konum ve elektrostatik enerji sözcüklerini değiştirmiyor. Ayrı enerji türevi kontrolü mekanizmayı destekliyor. Bu, eski bir eklentinin uyumluluk bütünleştirmesine ait `run 0` sonucu; güncel LAMMPS ELECTRODE veya MD yörüngesi hatası değil.

## İddiayı sınırlayan sonuçlar

- Pertürbasyonlu geometrilerde ±1 V hedefler çevresindeki sıcak başlangıcın aynı yük vektörünü döndürme öngörüsü üç örnekte de başarısız oldu; altı yük karşılaştırma kontrolünün beşi sınırı aştı. Sonraki küçük hedefli soğuk başlangıç sonucu bunu kurtaran bağımsız doğrulama sayılmıyor.
- Dört kaynak sıralı yeniden oynatmanın biri, önceden sabitlenen artık uyum sınırını geçemedi. Başarısızlık korunuyor.
- OpenMM'nin başarılı koşuları tek makine ve Reference kapsamındadır. Optimize CPU ve su yanıtı çalışmaları işletim sistemi uygulama denetiminde engellendi; bu engel aşılmadı.
- MD etkisi, üretim platformu başarısızlığı, bağımsız araştırmacı tekrarı ve bütün platformlarda güvenli bir onarım gösterilmedi. Kamuya sorun kaydı, PR veya makale gönderilmedi.
- İngilizce LaTeX taslağı var, fakat derleyici altyapı hatası nedeniyle PDF ve sayfa düzeni doğrulanamadı. İnsan yazar incelemesi bekliyor.

Eski QEq/Cerebras kolu doğru bir 3000 satırlık tam çözüm üretmişti; en güçlü doğru SDK kontrolüne karşı özel tam boyut hızlanması göstermedi. CHO105'teki yüzde 5,8279 çevrim kazancı yalnız o örneğe aittir. Bu sınırlar yeni bulgularla değiştirilmedi.

## Makale için tercih edilen çerçeve

Ana taslağı OpenMM'nin başarılı dönüş ile gerçek artık koşulu arasındaki uyuşmazlığına odaklı tutmak daha savunulabilir görünüyor. Eski kuvvet birleştirme vakası ayrı denetlenebilir bir eşlikçi olabilir. İki hatayı bir araya getirmek kendi başına yeni bir doğrulama yöntemi oluşturmaz; alternatif iki vakalı makalenin tutarlılığı dışarıdan eleştirel değerlendirme gerektiriyor.

Kararı en çok değiştirecek sonraki kanıt, küçük resmi API yeniden üreticisinin farklı bir makinede bağımsız çalıştırılması ve bakımcının mevcut başarı/bozulma sözleşmesini değerlendirmesidir. Bunlar aynı makinedeki daha çok koşu veya bu ajanın ek denetimleriyle sağlanmış sayılmaz. Sonuç tekrarlanmazsa çevre farkı incelenmeli; bu da tek başına toleransın sağlandığı anlamına gelmez. Yeni bir çalışma penceresi veya dış iletişim bu metinle başlatılmıyor.

## Dosyalar ve erişim

[Özel GitHub deposu](https://github.com/eyupbasaran/wafer-qeq) ve [küçük inceleme paketi](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-review-handoff-20261002-v1) güncellendi. Paket 129.888 bayttır; Pro promptu, makale kaynağı, tam rasyonel model ve küçük yeniden üretici dahil 31 belirtilmiş dosyayı içerir. Bütün tarihsel ham verilerin bu küçük ZIP içinde olduğu iddia edilmiyor; büyük, tam deney arşivleri ayrı özel Releases altında korunuyor.

[İki vaka karşılaştırması ve koruma denetimi](https://github.com/eyupbasaran/wafer-qeq/blob/main/research/2026-10-02-openmm-review-handoff/ADDENDUM_README.md), küçük paket dondurulduktan sonra eklenmiştir ve ZIP'in içinde değildir. Pro'ya iki vaka değerlendirmesi yaptırılacaksa bu ek de verilmelidir. Özel depoya erişimi olmayan bir modelin bağlantıları okuduğu varsayılmamalıdır.

08:27 UTC'de tamamlanan koruma kontrolü beş arşiv ve 84.679 manifest kaydında değişmiş, eksik veya kontrol edilen tam deney dizinlerinde listelenmemiş dosya bulmadı. Bu, yerel bayt bütünlüğü denetimidir; bağımsız bilimsel tekrar değildir.

## Çalışma sınırı

Verilen yetki 2 Ekim 2026 saat 12.00 İstanbul, yani 09.00 UTC'de biter. Bu özet sınırdan önce hazırlandı. Gerçek kapanış zamanı, yerel süreç gözlemi ve kritik dosya kimlikleri ayrı `CLOSURE.json` kaydında yer alır; erken hazırlanmış bu metin daha sonraki süreç durumunu doğruladığını iddia etmez. Rutin iş için beklenen yeni bir kullanıcı onayı yoktu; yayın niteliğindeki açıklar kanıt ve dış değerlendirme eksikleridir.
