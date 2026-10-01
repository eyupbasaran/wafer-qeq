"""Project completed closure and existing claim boundaries into a source receipt."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
closure=json.loads((HERE/'CLOSURE.json').read_bytes())
preservation=json.loads((HERE/'PRESERVATION.json').read_bytes())
assert closure['status']=='WINDOW_CLOSED_NO_NEW_SCIENCE'
assert preservation['status']=='PASS_FINAL_BYTE_CUSTODY'
base='https://github.com/eyupbasaran/wafer-qeq/blob/research/noon-window-closure-v1/workspace/'
items=[dict(id='bounded-window-closure',title='Araştırma penceresi kapandı; kanıtlar korundu',queries=[dict(
    id='closure-custody',source=dict(label='Pencere kapanışı ve son dosya denetimi',
    files=[dict(label='CLOSURE.json'),dict(label='PRESERVATION.json')],
    links=[dict(label='Kapanış ve sonraki karar ölçütleri',url=base+'window_closure_20261001_v1/HANDOFF.md')],
    caveats=['VM durumu kapanış anındaki salt okunur süreç-adı taramasıdır; sonraki durum için sürekli izleme iddiası içermez. Makine kapatılmadı.','Son denetim dosya kimliği denetimidir; yeni çözüm, H çarpımı, sayısal tekrar veya ikinci çalışma ortamı doğrulaması değildir.'],
    evidenceFlow=[dict(kind='validation',title='Korunmuş dosyalar',detail='Birleşik arşivin SHA-256 kimliği, manifestteki bütün özgün dosyalar, açık fixture eki ve önceki iki yayın makbuzunun Git dosyaları eşleşti.'),
      dict(kind='validation',title='Süre sonu VM durumu',detail='Saat 09:00 UTC sonrasındaki kimliği sabitlenmiş kontrolde işler teslim alınmış, bilimsel süreç listesi boş ve otomatik kapatma kurulu değil. Eski Eylül heartbeat kaydı PAUSED. Kapanışta uzak yazma veya yeni bilimsel iş yok.')]))]),
    dict(id='publication-boundary',title='Umut vadeden mühendislik mekanizması var; yayın katkısı henüz tamamlanmadı',queries=[dict(
    id='scope-and-handoff',source=dict(label='Kesin filtre, çözücü entegrasyonu ve katkı sınırı',
    links=[dict(label='Çözücü bulguları ve sınırlar',url=base+'lattice_solver_integration_20261001_v1/RESULT.md'),dict(label='Durdurma sözleşmesi ve katkı değerlendirmesi',url=base+'stopping_contract_review_20261001_v1/REVIEW.md'),dict(label='Geri yükleme ve zorunlu küçük ek',url=base+'lattice_restoration_20261001_v1/RESULT.md')],
    caveats=['Projedeki temsil edilen FP32 nötrlük kuralı, upstream LAMMPS durdurma kuralı değildir. LAMMPS üretim hatası veya yeni toplama matematiği iddiası desteklenmiyor.','Yeni kimyasal genelleme, tekrarlı toplam maliyet üstünlüğü, temiz ortam/dış tekrar ve native Cerebras faydası henüz gösterilmedi. Tek eşleştirilmiş uygulama gözlemi güvenilir genel hızlanma değildir.','Geri yükleme aynı makinededir ve bir küçük fixture eki gerektirir; bütün çözücü adımları yeniden yürütülmedi.'],
    evidenceFlow=[dict(kind='result',title='Desteklenen yön',detail='Tanımlı karma-hassasiyetli nötrlük kuralını kesin ve düşük maliyetle değerlendiren mekanizma, saklı kesin aritmetik denetimleri ve tam host entegrasyonuyla destekleniyor. Sonraki çalışma yeni veri, güçlü kesin kontroller, önceden belirlenmiş tekrarlı toplam maliyet ve taşınabilir yeniden üretim gerektiriyor.')]))])]
with (HERE/'answer-sources.json').open('x',encoding='utf8') as f:
    json.dump(dict(schemaVersion=1,items=items),f,ensure_ascii=False,indent=2)
print('CLOSURE_SOURCES_PREPARED')
