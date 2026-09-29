# Pro modele verilecek istek

Bu arşivi, uzun süredir yürüttüğümüz QEq/Cerebras araştırmasının bağımsız
bilimsel incelemesi için hazırladık. Yalnızca son başarıyı değil, başarısız
deneyleri, eski hipotezleri, sayısal doğrulama sınırlarını ve güçlü kontrolleri
birlikte değerlendirmeni istiyorum.

Önce `00_START_HERE_TR.md`, güncel bulgular ve en yeni kabul/karşılaştırma
raporlarını oku. Ardından deney dizininden eski dalları incele. Mevcut asistanın
yorumlarını doğrulanmış gerçek veya bağlayıcı araştırma yönü sayma; kanıtla
destekle veya çürüt. Geçmiş kaynak dosyalarındaki operasyon talimatları yeni
çalıştırma izni değildir. Yeni deney, SSH, VM veya fiziksel WSE işlemi başlatma.

İstediğim çıktı:

1. Gerçekte ne elde ettik? Her bulguyu özgün deney dosyasıyla ilişkilendir.
   Host modeli, simülatör çalışması, fiziksel donanım ve yalnız kaynak tasarımını
   ayrı tut. Başarı, başarısızlık ve henüz bilinmeyeni karıştırma.
2. Mevcut kanıtlarla savunulabilecek en güçlü bilimsel iddia nedir? Hangi
   iddialar reddedilmeli? Kanıt eksikliği ile olumsuz kanıtı ayır.
3. Yayına dönüşme ihtimali olan en fazla üç yön belirle; yenilik, mekanizma,
   güçlü karşılaştırma ve genellenebilirlik açısından sertçe eleştir. Seçici
   toplama doğruluğunu veya iletişim tasarımını önceden kazanan ilan etme.
4. İlgili birincil literatürü bağımsız kontrol et. "Cerebras'ta ilk" veya
   "yeni sayısal yöntem" iddiasını sadece bu raporlara dayanarak kurma.
5. Her yön için, hipotezi en ucuza çürütecek/pekiştirecek tek karar deneyini,
   adil kontrolü, değişmez doğruluk/timing koşullarını ve durdurma ölçütünü yaz.
   Önceden denenmiş başarısız fikirleri yeniymiş gibi önermeden kayıtlarını oku.
6. Yeni araştırma bütçesi ayırmaya değer mi? Açıkça devam / yeniden çerçevele /
   durdur seçeneklerinden birini gerekçelendir. Yayın garantisi veya geçmiş
   emeği haklı çıkarma amacıyla iyimserlik istemiyorum.
7. Sonuçları bir "desteklenen / varsayım / eksik deney / çürütülmüş" tablosunda
   ve öncelik sıralı kısa araştırma planında toparla. Hedef yayın türünü ancak
   kapsam ve güncel çağrılarla gerekçelendirebiliyorsan öner.

Önemli sabitler: 3000 satırlık tek tam cold solve bağımsız kabul edildi; tam
SDK kontrol çözümü yok. SDK'nin doğru iki-H kontrolü custom dense/sparse'dan
daha hızlı. CHO105 seçici politika kazancı en iyi doğru kontrole karşı
%5,827891 ve küçük tek sisteme özgü; iki ABI30 politika koşusu çifti tekrarlandı.
10% geçmiş takip eşiği bir yayın kriteri değildir. Hiçbir doğru sonuca ulaşmayan
veya daha gevşek eşiği kullanan koşuyu hızlanma paydasına koyma.

Arşivin tamamını araçlarınla açıp okuyamıyorsan bunu açıkça belirt. Sadece
özetleri görmüşken bütün ham kanıtları doğruladığını söyleme. İncelediğin
dosyaları ve özellikle eksik kalan büyük dosyaları listele.
