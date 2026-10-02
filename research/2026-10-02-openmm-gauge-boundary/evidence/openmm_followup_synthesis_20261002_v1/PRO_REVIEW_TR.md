# Pro için bağımsız teknik değerlendirme isteği

Önceki QEq/Cerebras hızlanma hattından farklı, dışarıda tanımlanmış bir sayısal
sözleşmeye dayanan bir OpenMM doğrulama bulgusuna ulaştık. Lütfen bunu otomatik
olarak yayınlık kabul etme; güçlü bir hata raporuyla araştırma katkısı arasındaki
sınırı değerlendir. Kararın kanıta dayanarak **makale yönünde devam / teknik hata
raporuyla sınırla / başka bir soruya yönel / dur** seçeneklerinden biri olsun.

Repo: https://github.com/eyupbasaran/wafer-qeq (özel; erişimin yoksa varmış gibi
davranma). Yeni okuma noktası `research/2026-10-02-openmm-gauge-boundary/`;
ayrı dal `research/openmm-gauge-boundary-20261002-v1`. Önce README, bu klasörün
kanıt altındaki `openmm_followup_synthesis_20261002_v1/TECHNICAL_NOTE.md`,
`EVIDENCE_SUMMARY.json` ve `REVIEW_CHECKLIST.md` dosyalarını oku. Büyük ham
veriler ayrı, tam ve içerik adresli Release arşivinde; okunabilir Git altkümesi
“her ham veri Git içinde” demek değildir.

## Kanıtın özeti

- Resmi OpenMM 8.6.1 Reference çağrıları, sabit geometri ve değişmeyen varsayılan
  `1e-4 kJ/mol/e` RMS potansiyel eşiği kullanılıyor. 504 ayrı statik yanıt çıktısı
  gerçek Reference PME türeviyle değerlendirildi: 460 geçiş, 44 ihlal, sınır
  bölgesinde sıfır çıktı. Bu tasarlanmış örneklerden hata sıklığı çıkarılamaz.
- İki farklı hedefte bit düzeyinde aynı tam yük vektörü, hedeflerin izdüşümlü
  farkı `2*tau` sınırını aşıyorsa en az bir yanlış kabulü elektrostatik oracle
  olmadan kanıtlıyor. Sıfır-yük için ayrı kesin tanık da mevcut. Matematik yeni
  değil; yazılım sözleşmesine uygulanan sınama aracı.
- Kaynakta `A*p` küçüklüğünü başarı sayan ikincil çıkış ve `I/N` normalizasyonu
  bir boyut sınırı öngörüyor. Önceden denenmemiş 18432 ve 20000 parçacık için
  önkayıtlı test, üçer süreç tekrarında tüm 12 sınıflandırmayı doğru öngördü.
  20000'deki PCG çifti üç tekrarda da aynı vektörü döndürdü. 30 yeni uç nokta
  native-PME 504 sayısına dahil değil; yalnız boyutlar prospektifti.
- Ortak 10 V hedef kaydırması, ±1 V yarı-bias için sıcak CG'de de ihlal doğuruyor.
  Önkoşullandırmayı kapatmak genel çözüm değil. Dört kaynak-sıralı replay'in üçü
  sayısal eşleşme ölçütünü geçti; pozitif kaydırmalı örnekteki dar kaçırma aynen
  korunuyor. Tam resmi çalışma izi elde edilmiş gibi sunulmuyor.
- Replay'de yuvarlanmış izdüşümün normal bileşeni, `-p^Tg` iç çarpımında ortak
  potansiyelle büyüyor. Temsil edilen kelimeler üzerinde kesin aritmetik bunu
  açıklıyor. Yalnız payı izdüşümlü gradient ile hesaplayan dört tek-adım kontrolü
  native artığı eşiğin altına indirdi; bu üretim düzeltmesi değil.
- Orijinal başarısız örnekler için ayrı native tek-dosya nedensel yama mevcut.
  68 seçilmiş upstream statik çağrı hem orijinal hem yamalı derlemede geçti;
  tüm test paketi, üretim platformu veya MD yeterliliği iddia edilmiyor.
- En yeni upstream sürüm 8.6.1; mevcut varsayılan daldaki solver gövdesi test
  edilen gövdeyle aynı. Güncel dal ayrıca çalıştırılmadı. Dört küçük dosyalık,
  derleyici gerektirmeyen resmi API tekrarlama paketi yerelde doğrulandı.

## Önemli olumsuzlar

Mutlak yük hataları küçük; büyük bağıl küçük-sinyal hatası kimyasal etkinin
kanıtı değil. Tek Windows makinesi ve Reference kullanıldı. CPU eklentisi ile
ayrı su-yanıt programı uygulama denetimine takıldı; aşılmadı, su deneyinin
288 planlı çıktısından sıfırı üretildi. Bir bozuk ham okuma korunarak ayrı
tekrar-okumayla onarıldı; sebebi kesin bilinmiyor. Dış replikasyon, maintainer
görüşü ve hakem değerlendirmesi yok. Kamuya issue, PR veya mesaj gönderilmedi.

## Senden istediğim

1. En güçlü, gerçekten destekli katkı cümlesini ve onu aşan iddiaları ayır.
2. Bu sonuç yalnız iyi bir bug report mu? Makale olacaksa yenilik ve somut
   kullanıcı/uygulama değeri tam olarak nerede? Bilinen yöntemleri yeni diye
   sunmadan cevapla ve mümkünse birincil literatürle çürütmeye çalış.
3. Kesin çift tanığı, native residual okuyucu ve replay'de gizli varsayım ya da
   ölçüm artefaktı var mı? Özellikle negatif kontrolleri ve başarısız replay
   yeterlilik ölçütünü incele.
4. En fazla üç belirleyici sonraki deneyi, güçlü kontrolü, önceden tanımlı
   başarı/başarısızlık ölçütünü ve durdurma kuralını öner. Daha çok aynı fixture
   veya paketleme üretmeyi kendiliğinden ilerleme sayma.
5. Yeni izin verilirse 24 saatlik ajan çalışmasını nasıl bölerdin? Yerel
   yapılabilecekleri, dış replikasyonu, maintainer temasını ve uygulama/MD
   gerektiren işleri açıkça ayır; süre tahminlerini garanti diye sunma.

Mevcut yetki 2 Ekim 12:00 İstanbul'da biter. Bu metin yeni VM, MD, harcama,
güvenlik politikasını aşma, kamuya gönderim veya yeni çalışma penceresi izni
vermez. Yayın hedefi var; yayına uygunluğu kanıtlanmış bir sonuç varsayımı yok.
