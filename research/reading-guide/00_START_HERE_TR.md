# QEq / Cerebras araştırması — Pro model için başlangıç rehberi

**Kesim tarihi: 29 Eylül 2026. Araştırma penceresi kapandı.** Bu paket yeni
deney başlatma veya VM kullanma yetkisi vermez. Amaç bütün korunmuş deneyleri,
başarısızlıkları ve sonuçları başka bir modelin bağımsız incelemesine taşımaktır.

## Önce bunları okuyun

1. `01_PRO_REVIEW_PROMPT_TR.md`: Kullanıcının istediği bağımsız değerlendirme.
2. `02_CURRENT_FINDINGS.md`: Güncel, desteklenen sonuçlar ve karşılaştırmalar.
3. `03_RESEARCH_MAP.md`: Erken çalışmalardan son koşuya kadar dosya haritası.
4. `04_CLAIM_BOUNDARIES.md`: Hangi sonuçların birbirinin yerine geçmediği.
5. `05_PRIOR_ART_AND_OPEN_QUESTIONS.md`: Yenilik sınırları ve açık sorular.
6. `PACKAGE_SCOPE.json`, `SOURCE_MANIFEST.jsonl`, `EXCLUSIONS.jsonl` ve
   `EXPERIMENT_INDEX.tsv`: Paketin kapsamı, bütünlük bilgisi ve gezinme dizini.

İki ZIP aynı şey değildir:

- **COMPLETE**: Listelenen güvenlik/araç önbelleği istisnaları dışında yerel
  çalışma alanının bütün dosyaları. Ham matrisler, çıktı dizileri, ELF dosyaları,
  eski arşivler, tam günlükler, kısmi ve başarısız deneyler de vardır. Birebir
  aynı baytlara sahip kopyalar kayıpsız tekilleştirilmiştir; bütün özgün dosya
  yolları `COMPLETE_PATH_MAP.jsonl` ile geri kurulabilir. Benzersiz bir deney
  dosyasının içeriği yer kazanmak için atılmaz.
- **PRO_REVIEW**: Daha kolay inceleme için metin, kod, sonuç, rapor ve seçili
  birincil kanıtların paketi. Tam ham arşivin yerine geçmez. Her dosyanın tam
  arşivdeki yolu ve SHA256 değeri listelenir; bu pakete girmeyen dosyalar ayrı
  listelenir. Bir iddiayı desteklemek için eksik büyük kanıt gerekiyorsa isteyin.

`workspace/` altındaki göreli yollar özgün yerel çalışma alanını korur.
Bir dosya fiziksel olarak görünmüyorsa ilgili PATH_MAP dosyasında
`original_path` ile arayın: `zip_path`, aynı SHA256'ya sahip birebir içeriğin
bulunduğu yoldur. Deneyleri eski yollarıyla yerelde yeniden incelemek için,
arşivi açtıktan sonra yalnız paketleme yardımcısını çalıştırabilirsiniz:

`python packaging_tools/restore_workspace.py COMPLETE <acilmis_tam_zip_klasoru>`

Küçük ZIP için `COMPLETE` yerine `PRO_REVIEW` kullanılır; bu, küçük pakette
bilerek bulunmayan büyük ham dosyaları geri getirmez. Tam çalışma ağacını
geri kurmak yaklaşık 43 GB alan gerektirir. Bu adım hiçbir deney çalıştırmaz.

Tarihî raporlar sonradan düzeltilmemiştir: örneğin 28 Eylül eski raporundaki
"tam 3000 çözüm yok" ifadesi, 29 Eylül kabul kaydıyla tarihsel olarak aşılmıştır.
En yeni güvenilir sonuç için aşağıdaki dosyalar önceliklidir:

- `workspace/continuation_research_20260928/dense_longrun_1700_v1/closure_v1/CLOSURE_20260929.md`
- `workspace/continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/ACCEPTED_SOLVE_V1.md`
- `workspace/continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/INDEPENDENT_RELEASE_REVIEW_V1.md`
- `workspace/continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/CONTROL_COMPARISON_FEASIBILITY_V1.md`
- `workspace/continuation_research_20260928/selective_accumulation_review_v1/POLICY1_REPLICATION_CUSTODY_AND_FINAL_COMPARISON_V1.md`

## Dikkat

Bu paket salt sonuç özeti değildir. Kaynak/derleme/çalıştırma/teslim/doğrulama
zincirleri ve olumsuz sonuçlar bilerek korunmuştur. Kodları doğrudan çalıştırmayın;
özellikle eski launcher, SSH, AWS ve shutdown betikleri tarihsel kanıttır.
Anahtar/token dosyaları aktarılmaz; geçmiş makine kimlikleri, dosya yolları ve
hash'ler kanıt zincirinin parçası olarak kalabilir. Bu özel araştırma paketidir;
üçüncü taraf SDK/veri lisansları ayrıca geçerlidir, genel yayın izni sayılmaz.

Konuşmaların tam uygulama veritabanı veya VM diskinin tamamı bu çalışma alanı
arşivi değildir. Paket, yerelde gerçekten korunmuş ve envantere alınmış dosyaları
kapsar; erişilmemiş uzaktaki veya yalnızca konuşmada kalmış içerik varmış gibi
iddia edilmez. Git nesne veritabanları yerine mevcut çalışma ağacı dosyaları ve
önceden korunmuş kaynak/transfer arşivleri bulunur.
