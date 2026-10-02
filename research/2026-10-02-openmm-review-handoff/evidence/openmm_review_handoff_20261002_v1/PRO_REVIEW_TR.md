# OpenMM bulgusunun araştırma değeri için bağımsız değerlendirme

Bir araştırma projesinin kritik değerlendirmesini istiyorum. Amacım mevcut sonucu olduğundan büyük göstermek değil; elimizdeki kanıtın makaleye dönüşebilecek bir katkı mı, yoksa güçlü ama dar bir hata raporu mu olduğunu anlamak. Aşağıdaki olumsuz sonuçları ve sınırlamaları atlama. Olmayan deney, dış tekrar, bakımcı onayı veya kimyasal etki varsayma.

## Proje ve okumaya başlama

Özel GitHub deposu: https://github.com/eyupbasaran/wafer-qeq

Ana deney kontrol noktası: `research/openmm-disorder-and-repair-20261002-v1`, commit `5c97e6594bb739b33937151e39336c558230c3a8`. Bu dalda son negatif ve pozitif deneyler, ham veri manifestleri, yeniden üreticiler ve İngilizce LaTeX makale taslağı bulunuyor. Ana dalın son inceleme eki bu kontrol noktasından daha yeni olabilir; commit ve manifestleri ayrı tut.

Önce `research/2026-10-02-openmm-disorder-and-repair/README.md`, ardından oradaki makale taslağı ve yayın sınırlamalarını oku. Önceki ana sayısal kanıt `research/2026-10-02-openmm-gauge-boundary/README.md` altında. Son tam-aritmetik açıklama ve bu değerlendirme paketi, ana dalın yeni inceleme devrinde ayrı bir ek olarak bulunuyor. Depoya erişemiyorsan bunu açıkça söyle; erişmiş gibi değerlendirme yapma ve büyük arşivleri zorunlu varsayma.

## Sonuçların özü

OpenMM 8.6.1'in resmi, değiştirilmemiş Reference uygulamasında `ConstantPotentialForce` belgelenen varsayılan potansiyel-gradyan RMS toleransını ihlal ederek başarıyla dönebiliyor. CG'nin ana artık kontrolüne ek olarak, arama yönünün matris görüntüsü küçükse de başarı kararı veren bir dal var. Normalize edilen önkoşullandırıcı bu kararı sistem boyutuna duyarlı yapıyor.

Korunmuş ana grupta 504 farklı statik uç nokta, değişmemiş yerel PME türev gövdeleriyle okundu: 460 artık kontrolünü geçiyor, 44 ihlal ediyor. Kaydedilmiş 10.543.104 binary64 gradyan bileşeninin tam tamsayı toplamlarıyla yapılan ayrı kontrol bütün sınıflandırmalarla uyumlu. Bu, hesaplanmış sözcüklerin toplamını doğruluyor; tam elektrostatik, farklı makine veya bağımsız araştırmacı doğrulaması değil.

Kaynak-türetilmiş boyut sınırı, daha önce çalıştırılmamış N=18.432 ve N=20.000 için kayıtlı 12 yöntem–boyut–tekrar sonucunu doğru öngördü. Yalnız boyutlar yeniydi; geometri, mekanizma ve genlik zaten biliniyordu. İki hedef arasında yük vektörünün bütün sözcüklerinin aynı kalması ve hedeflerin 2 toleranstan fazla ayrılması, en az bir sonucun yanlış olduğunu operatörden bağımsız gösteriyor.

Ortak potansiyel kaydırması, önkoşullandırmasız CG'de de yaklaşık 8,698 ve 7,251 toleranslık ihlaller gösterdi. Dört kaynak-sıralı yeniden oynatmanın yalnız üçü kayıtlı uyum eşiklerini geçti. Pozitif kaydırmalı örneğin artık farkı eşiği aştı; bu başarısızlık duruyor. Tanısal müdahalede hatalı başarı çıkışını kaldırmak tek başına geçerli sonuca ulaştırdı; projekte gradyanla alpha hesaplamak dört yerine bir güncelleme sağladı. İkinci değişiklik bu örneklerde doğruluk için zorunlu değildi; bunu iki zorunlu üretim düzeltmesi veya hızlanma diye sunma.

## Özellikle önemli olumsuz ve olumlu ayrım

±1 V elektrot hedefleri (2 V toplam potansiyel farkı) çevresindeki üç farklı üç-boyutlu pertürbasyonlu geometride, sıcak başlangıçlı PCG'nin aynı yük vektörünü döndüreceği kayıtlı öngörü üçünde de başarısız oldu. Kayıtlardaki “1 V” kısaltması yarım potansiyeli ifade ediyor. Altı karşılaştırma kontrolünün beşi de kayıtlı yük-farkı sınırını geçti. Bu uç noktaların artık kabulü sınıflandırılmadı.

Ardından aynı açığa çıkmış geometrilerde, farklı ve çok küçük hedefli soğuk başlangıç testi yapıldı: PCG üçünde de 20.000 yükün tamamını tam sıfır döndürdü. Sabit yük ve dış alan yok; karşıt hedefler ±0,0008 kJ/mol/e, tau=0,0001. Böylece gerçek projekte artık tam 8 tau. Bu, tam kafes simetrisinin bu soğuk-sıfır hatası için gerekli olmadığını gösteriyor. Önceki 1 V sonucunu kurtaran bağımsız bir doğrulama değil. Yarım potansiyel yalnız yaklaşık 8,29 mikrovolt. Altı ek kontrol sıfırdan farklı yanıt verdi ama artıkları bağımsız kabul edilmedi.

Son tam-rasyonel modelde üç açık SPD karşı örnek, yanlış başarı kuralını yuvarlama olmadan gösteriyor. Sekiz küçük SPD sistemin üç ölçekli tam CG yörüngesi aynı; dokuz test ve kaydedilmiş 102 satırın ayrı kontrolü geçti. Matematik yerleşik; bunlar yeni kütüphane uç noktaları veya yeni algoritma değil. Kısıtlı önkoşullandırıcı ölçeklenirken projeksiyon paydasının da doğru tutulması gerektiği özellikle açıklanıyor.

## Yayın iddiasını sınırlayan gerçekler

- Bütün başarılı çalışma tek Windows makinesi ve Reference platformunda. Optimize CPU Windows uygulama denetimiyle engellendi; aşılmadı. Su-yanıt programı da çalışmadan engellendi; 288 planlı uç noktanın sıfırı üretildi.
- MD adımı, üretim platformu başarısızlığı, enerji sürüklenmesi, kimyasal gözlenebilir veya anlamlı büyük fiziksel etki gösterilmedi. Küçük potansiyel farkında büyük bağıl türev hatası, büyük mutlak yük hatası demek değil.
- Bakımcı geçmiş tartışmada küçük yön testini nadir bozulmaları ve NaN yükleri önlemek için tuttuğunu açıklıyor. Seçilmiş statik testler ve yerel yama, üretime güvenli genel çözüm sertifikası değil.
- Bağımsız araştırmacı tekrarı ve bakımcı yorumu yok. Kamuya issue, PR, mesaj veya makale gönderilmedi. Özel GitHub arşivi yayınlanmış bilimsel makale sayılmıyor.
- Makale LaTeX kaynağı mevcut, fakat yerleşik derleyici altyapı hatası verdi; PDF derlemesi ve sayfa düzeni doğrulanmadı. İnsan yazar incelemesi bekliyor; yapılmış gibi yazılmadı.
- Eski QEq/Cerebras hattı tam ve doğru bir 3000-satır çözüm üretti, ama en güçlü doğru SDK kontrolüne karşı tam-boyut özel hızlanması yok. CHO105 yüzde 5,8279 çevrim kazancı örneğe özgü. Bu eski hattı yeni sonuçlarla başarılıymış gibi yeniden çerçeveleme.

## Senden istediğim karar

1. Sonucu “güçlü hata raporu”, “kısa sayısal yazılım doğrulama vaka çalışması” veya “tam araştırma makalesi” düzeylerinden hangisinde görüyorsun? Gerekçeyi somut katkı ve eksikler üzerinden ver; kabul olasılığı uydurma.
2. En ciddi yanlış yorum veya kanıt boşluğu nerede? Bir gözlem, mekanizma, analitik sonuç ve genelleme iddiasını birbirinden ayır.
3. Mevcut değişmemiş sayısal sözleşme altında, en çok hangi tek ek kanıt kararı değiştirir? Bağımsız makine tekrarı, bakımcı/üretim platformu değerlendirmesi ve uygulama etkisi arasındaki önceliği açıkla. Aynı makinede daha çok benzer koşuyu varsayılan öneri yapma.
4. Eğer gelecekte ayrıca onaylanmış bir 24 saatlik pencere açılırsa, en az sayıda karar kapısıyla uygulanabilir bir plan öner. Her adım için beklenen bilgi kazancı, değişmez kabul ölçütü, negatif sonuca göre durma kararı ve tüm süreyi belirt. Bu metin yeni pencere veya kaynak kullanımı yetkisi vermiyor.
5. Başlık, katkı paragrafı ve uygun yayın türü öner. Güncel venue koşullarını resmi kaynaklardan kontrol et; bir bug bulmayı otomatik yayın garantisi sayma. Yerleşik CG, metamorfik test veya tam toplamayı bizim yeni yöntemimiz gibi sunma.

Hedef, “bir şey yayınlayabilmek” için eşiği gevşetmek değil; en güçlü savunulabilir katkıyı veya dürüst durma kararını bulmak.
