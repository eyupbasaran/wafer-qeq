# 3 Ekim araştırma penceresinin kapanışı

Yetkilendirilen çalışma penceresi 3 Ekim 2026 saat 13:00 İstanbul'da
(10:00 UTC) sona erdi. [Kapanış kaydı](CLOSURE.json), 10:01:40 UTC'de
bugünkü işin tamamlandığını ve teslim alındığını doğruladı. Önceki 135 iş
değişmedi; VM gözlem işlemi dışında boşta ve otomatik kapanma devre dışıydı.
VM durdurulmadı. [Otomatik takip duraklatıldı](AUTOMATION_RECEIPT.json).
Yeni bir çalışma penceresi veya otomatik kapatma izni çıkarılmadı.

## Elde edilen sonuç

[Bilimsel rapor ve makale taslağı](../2026-10-03-openmm-accepted-cpu-md/README.md)
somut bir CPU performans makalesi adayı sunuyor. Büyük sistemde, 19.200
elektrot ve 61.824 parçacıkla yapılan üç eşleştirilmiş 48 fs hareketli
elektrot MD koşusunda, eşleştirilmiş doğru homojen kontrole karşı
**2,141814–2,147685 kat hızlanma** ölçüldü. Daha küçük sistemlerde 1 ps
su, tuzlu su ve eşit genişlikli/sıfır TF/simetrik 1 V rejimleriyle birlikte
toplam **12 eşleştirilmiş MD çifti** tamamlandı. Saklanan başlangıç ve bitiş
durumlarının hashleri, enerjileri ve elektrot dizileri eşleşti. Yerleşik
sayısal kabul koşulları değiştirilmedi; sürekli MD koşularında dış gözlem
yalnız uç durumları kapsıyor, bütün ara adımları değil.

Ayrı ortak-girdi karşılaştırmasında dokuz dengeli sıralanmış dizinin
27 uç noktası kabul edildi: doğru homojen kontrole karşı
**2,099149–2,122499 kat**, test edilen toleransı ayarlanmış resmi CG
ayarına karşı **4,339536–4,392943 kat** hızlanma. İkinci sayı bir MD
hızlanması değildir. Bu girdiler daha önce görülmüştür; karşılaştırma
bağımsız test kümesi, derleyiciden bağımsız kazanç veya bütün çözücüler
arasında optimalite kanıtı sağlamaz.

## Yayın açısından açık kalanlar

Özgünlük ve katkı yeterliliği, bağımsız yeniden üretim ve temiz tam kaynak
derlemesi hâlâ açık. Sonuçlar tek CPU makinesi, kısa denge-dışı koşular ve
sınırlı model ailesiyle sınırlı. Yeni Krylov teoremi, denge/malzeme
öngörüsü, GPU/WSE başarımı veya yayın kabulü gösterilmiş değil.
LaTeX altyapısının platform dizini hatası nedeniyle doğrulanmış PDF yok;
makale kaynağı korunuyor. Kamuya açık başvuru veya iletişim yapılmadı.

## Kanıtların korunması

[Değişmeyen özel Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-accepted-cpu-md-20261003-v1)
4.613 dosyalık araştırma artışını koruyor. Kapanışta arşiv yeniden
hashlendi; sekiz kritik dosya arşiv envanteriyle eşleşti ve saklanan
159 işlem kimliği denetlendi. Bilinen bir başlatma-öncesi dizin hatası
açık istisna olarak korundu; yeniden denenmedi. Bunlar idari koruma
kontrolleridir, yeni bilimsel tekrar veya bağımsız yeniden üretim değildir.

Bu küçük kapanış eki araştırma arşivini değiştirmez. VM boşta olduğundan
artık durdurulabilir; bu işlem için otomatik yetki varsayılmadı.
