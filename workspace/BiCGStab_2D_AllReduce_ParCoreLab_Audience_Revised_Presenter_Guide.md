# BiCGStab / 2D All-Reduce — Revised Presenter Guide

> Audience: researchers who understand parallel programming and communication, but have no prior Cerebras or WSE-3 experience.
> Slides remain in English. Every section below preserves the PowerPoint note order: Turkish first, English second, then sources.

## Slide 1 — Implementing 2D All-Reduce

TÜRKÇE
Bu sunumda iki şeyi birlikte yapacağım. Önce, Cerebras WSE-3'ün nasıl bir makine olduğunu ve programın bu makine üzerinde nasıl çalıştığını, platformu daha önce hiç kullanmamış bir parallel programming araştırmacısının ihtiyaç duyacağı düzeyde anlatacağım. Ardından asıl soruya geçeceğim: BiCGStab dağıtık bir dot product ürettiğinde, PE'lerdeki kısmi sonuçları bütün iki boyutlu alan üzerinde nasıl topluyor ve aynı sonucu herkese nasıl geri veriyoruz? SDK örneğinde zaten bir All-Reduce var; ancak bu yol normal collectives_2d API'sini kullanmıyor. Ben row ve column primitive'lerini birleştiren scalar bir adapter geliştirdim, solver'a entegre ettim ve kontrollü deneylerle doğruladım. En baştan sınırı da koyayım: BiCGStab'i sıfırdan yazmadım ve yeni bir collective algoritması icat etmedim. Katkım, mevcut primitive'leri solver bağlamında doğru şekilde birleştirmek ve karşılaştırılabilir bir deney haline getirmekti.

ENGLISH
This talk does two things. First, it introduces the Cerebras WSE-3 execution and communication model for an audience that already understands parallel programming but has not used Cerebras hardware. Then it asks one concrete solver question: when distributed BiCGStab forms a dot product, how do local contributions become one scalar over the complete two-dimensional PE region and return to every participant? The SDK example already includes an All-Reduce, but it does not use the normal collectives_2d API. I composed the row and column primitives into a scalar adapter, integrated it into the solver, and evaluated it in a controlled comparison. The contribution is an integration and experiment—not a new BiCGStab implementation or a new collective algorithm.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md

## Slide 2 — Local dot products require a global scalar

TÜRKÇE
Önce bildiğimiz distributed-memory modelinden başlayalım. Global bir vector birçok participant arasında bölünmüşse, her participant dot product'ın yalnızca kendi parçasını hesaplayabilir. Bu yerel katkıların toplamı matematiksel dot product'ı verir. Reduce işlemi toplamı bir root üzerinde bırakır. BiCGStab için bu yetmez; elde edilen coefficient bir sonraki vector update'te bütün participant'lar tarafından kullanılmalıdır. Bu yüzden ihtiyaç duyduğumuz işlem MPI_Allreduce semantiğidir: kısmi sonuçları topla ve sonucu herkese geri dağıt. Burada özellikle “participant” diyorum. Birazdan bunun Cerebras'taki karşılığının Processing Element, yani PE olduğunu göreceğiz. Taşınan veri yalnızca tek bir scalar olsa bile, bu işlem global bir bağımlılık ve synchronization point oluşturur.

ENGLISH
Begin with familiar distributed-memory semantics. A participant that owns only one vector segment can form only a partial dot product. Reduce combines those partial values at one root; BiCGStab needs the resulting coefficient on every participant for the next update. The required semantic operation is therefore MPI_Allreduce with SUM: combine the partials, then return the global scalar everywhere. This slide intentionally uses participant rather than PE. The next slides introduce the Cerebras participant and show how its execution model differs from a conventional rank.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md — local dot-product and global-reduction roles in the SDK example.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md — solver-wide scalar All-Reduce contract used by the composed adapter.

## Slide 3 — What is a Cerebras WSE-3?

TÜRKÇE
Şimdi WSE-3'ü ilk kez gören biri için resmi kuralım. WSE-3, çok sayıda küçük programmable Processing Element'in tek bir wafer üzerinde iki boyutlu mesh olarak bağlandığı bir işlemcidir. Hesap, bellek ve router işlevleri bu mesh boyunca dağıtılmıştır. Dolayısıyla klasik bir CPU'daki birkaç güçlü core veya bir GPU'daki thread hiyerarşisiyle birebir aynı zihinsel model doğru olmaz. Her PE kendi yerel belleğini kullanır, kendi kodunu çalıştırır ve yakınındaki PE'lerle on-wafer fabric üzerinden haberleşir. Bu nedenle MPI bilen biri için faydalı ilk benzetme şudur: PE'yi, çok küçük ve komşularına doğrudan bağlı bir rank gibi düşünebiliriz. Ancak bu yalnızca başlangıç benzetmesidir; placement, routing ve event-driven execution gibi ayrıntılar compile time'da çok daha açık biçimde tanımlanır. Bu deneyde tüm wafer'ı değil, Fabric Simulator içindeki küçük bir dikdörtgen bölgeyi kullanıyoruz.

ENGLISH
A WSE-3 is a wafer-scale processor organized as a two-dimensional mesh of many small programmable Processing Elements, or PEs. Compute, local memory, and routing are distributed across that mesh. Each PE executes local code on local state and exchanges data over the on-wafer fabric. For an MPI audience, one PE is usefully approximated as a very small rank with direct neighbor links, but the analogy is not literal: placement, routes, queues, and event-driven handlers are explicit parts of the program. The experiments use a small rectangular region in the Fabric Simulator, not the entire wafer.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md — official SDK program structure and PE-local work.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md — study-level WSE-3 execution-model summary.

## Slide 4 — How a WSE-3 program is organized

TÜRKÇE
Bir WSE programını iki katmanda düşünmek en kolayı. Host tarafındaki Python kodu input'ları hazırlar, veriyi cihaza taşır, programı başlatır ve sonuçları geri okur. Fabric tarafında ise CSL ile yazılmış program vardır. layout.csl, hangi modülün hangi PE koordinatında çalışacağını ve communication resource'larını belirler. kernel.csl gibi PE programları yerel state'i, hesap adımlarını ve event geldiğinde çalışacak task veya callback'leri tanımlar. Her PE'nin kendi local memory'si olduğu için ortak bir global memory varmış gibi kod yazmıyoruz; veri yereldir ve iletişim açıkça programlanır. Host genellikle coarse-grained orchestration yaparken, çok sayıdaki PE fabric üzerinde eşzamanlı ve event-driven biçimde ilerler. MPI benzetmesini biraz daha kesinleştirirsek: PE küçük bir rank'e benzer, fakat rank placement'ı, komşu bağlantıları ve iletişim kaynakları programın fiziksel yerleşiminin parçasıdır.

ENGLISH
Use a two-level programming model. Python on the host prepares data, transfers inputs, launches the fabric program, and reads results. CSL code describes what runs on the wafer. layout.csl maps modules and communication resources to PE coordinates. PE programs such as kernel.csl define local state, arithmetic, and tasks or callbacks activated by events. There is no shared global memory abstraction across the PE region: data are local, and communication is explicit. The host provides coarse-grained orchestration while many PE programs progress concurrently and asynchronously on the fabric.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md — audited map of the official host-driven BiCGStab example.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/run.py — host driver, transfers, convergence loop, timing, and validation.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl — official PE rectangle and module placement.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl — official host-driven BiCGStab solver phases.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl — PE-local dot products and norm operations.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/stencil_3d_7pts/pe.csl — structured seven-point SpMV and neighbor exchange.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl — example-specific rectangle-wide All-Reduce.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl; C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl; C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl; C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl — Experiment 010 adapter, helper, and layout integration.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md — scope probe, validation gates, and matched benchmark harness.

## Slide 5 — How communication works on the fabric

TÜRKÇE
Şimdi iletişimin nasıl programlandığına bakalım. Fiziksel temel, PE'ler arasındaki nearest-neighbor mesh link'leridir. Bir color, belirli bir mesaj akışını ve onun routing configuration'ını tanımlar; yani yalnızca etiket değil, verinin fabric üzerinde izleyeceği yolun bir parçasıdır. Route, bu akışın router'lar üzerinden hangi yönlere ilerleyeceğini belirler. Queue, PE'ye giren veya PE'den çıkan trafiği buffer'lar. Task veya callback ise bir event oluştuğunda—örneğin veri ulaştığında—çalıştırılan yerel kod parçasıdır. Dolayısıyla zihinsel model şu: gönderen PE veriyi belirli bir color üzerinden yola çıkarır; route veriyi hedefe taşır; veri bir queue'ya gelir ve ilgili task'ı tetikleyebilir. MPI'deki blocking collective çağrılarından farklı olarak burada communication ve computation çoğu zaman asynchronous callback zincirleriyle ilerler. Birkaç slide sonra helper PE ihtiyacının nedenini tam olarak bu sınırlı queue ve routing resource'ları üzerinden açıklayacağız.

ENGLISH
Communication is built from several concrete resources. Physical mesh links connect neighboring PEs. A color identifies a logical traffic stream together with its routing configuration. A route determines how that stream traverses PE routers. Queues buffer traffic entering or leaving a PE. A task or callback is local code activated by an event such as data arrival. The useful mental model is sender, then color and route, then receiver queue, then task activation. This event-driven mechanism is why queue and routing allocations matter to the collective design; the helper-column choice later follows directly from these finite resources.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl

## Slide 6 — The system spans a PE rectangle

TÜRKÇE
Bu mimari temelin üzerine numerical problem'i yerleştirebiliriz. Deneyde solver'ın compute bölgesi 4'e 6'lık bir PE rectangle. Her compute PE, distributed vector'lerin z yönündeki bir parçasını kendi local memory'sinde tutuyor. Sparse matrix'i dense olarak saklamak yerine 3D seven-point stencil kullanıyoruz. Aynı PE içindeki z-neighbor hesapları yerel kalıyor; x ve y sınırlarındaki değerler komşu PE'lere gönderiliyor. Böylece v eşittir A çarpı p gibi SpMV adımları gerçekleşiyor. AXPY tipi vector update'ler de coefficient bilindikten sonra yerel olarak yürütülüyor. Dot product ise farklı: her PE bir kısmi scalar üretiyor ve bu 24 katkının tamamı global bir scalar'a dönüşmeli. Bundan sonraki bütün collective tartışması bu 4'e 6 compute rectangle üzerindeki global bağımlılıkla ilgili.

ENGLISH
The numerical problem is mapped to a 4×6 compute rectangle. Every compute PE owns one z-directed segment of each distributed vector in local memory. The sparse matrix is represented by a three-dimensional seven-point stencil rather than stored densely. z-neighbor work remains within a PE, while x and y boundaries exchange data with neighboring PEs. That produces SpMV operations such as v equals A times p. AXPY-style updates are also local once their coefficients are known. Dot products are different: 24 PE-local scalar contributions must become one global scalar across the rectangle.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md

## Slide 7 — Six iterations trigger 31 global reductions

TÜRKÇE
BiCGStab genel nonsymmetric linear system'leri çözebilen bir Krylov yöntemidir. Her iteration'da birkaç tür iş birbirine bağımlı şekilde tekrar eder: SpMV, AXPY benzeri yerel vector update'ler, dot product'lar ve bunların global reduction'ları. Dot product'tan çıkan alpha, omega veya beta gibi coefficient'lar bir sonraki adımda kullanılacağı için reduction tamamlanmadan solver ilerleyemez. Ölçtüğümüz altı iteration'lık path'te 13 SpMV, 31 dot-product ve All-Reduce sequence'i, ayrıca 36 iterative vector pass var. Buradaki önemli fikir şu: reduction payload'ı tek scalar olsa bile, 31 kez kritik path'e girdiği için implementation ayrıntıları solver süresinde görünür hale geliyor. Bu sayılar bütün BiCGStab çalışmaları için sabit değil; bizim tamamlanan altı-iteration execution'ımızın operation ledger'ı.

ENGLISH
BiCGStab is a Krylov method for general nonsymmetric systems. Its iterations alternate SpMVs, local vector recurrences, dot products, and global reductions. A coefficient produced by a dot product is required by the next stage, so the reduction lies on the dependency path. The measured six-iteration execution contains 13 SpMVs, 31 dot-product and All-Reduce sequences, and 36 iterative vector passes, plus three initial-residual passes. The scalar payload is small, but it occurs frequently enough for collective integration cost to appear in total solver time.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md

## Slide 8 — Two collective paths

TÜRKÇE
SDK'de kolayca karıştırılan iki ayrı collective yolu var. Official f32 BiCGStab example, normal collectives_2d package'ını import etmiyor; bunun yerine benchmark-libs/allreduce altındaki example-specific implementation'ı kullanıyor. Bu modül row reduction, column reduction ve rectangle-wide broadcast aşamalarını kendi low-level control mekanizmasıyla yürütüyor. Normal collectives_2d tarafında ise x primitive'i bir row, y primitive'i bir column içinde çalışıyor. MPI açısından bunları ayrı row communicator ve column communicator gibi düşünebilirsiniz. Tek başına hiçbiri bütün 2D rectangle üzerinde MPI_Allreduce semantiği sağlamıyor. Dolayısıyla yaptığımız benchmark, aynı library'nin iki ayarı arasında değil; aynı solver interface'ini gerçekleştiren iki farklı communication path arasında.

ENGLISH
The SDK contains two distinct collective paths that are easy to conflate. The official f32 BiCGStab example imports benchmark-libs/allreduce, an example-specific implementation that explicitly manages row reduction, column reduction, and rectangle broadcast. The normal collectives_2d package provides an x primitive within a row and a y primitive within a column. Think of them as separate row and column communicators. Neither primitive alone provides an All-Reduce over the complete Cartesian region, and the example-specific library does not call collectives_2d.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md

## Slide 9 — A rectangle-wide All-Reduce needs both axes

TÜRKÇE
Row ve column primitive'lerinden rectangle-wide All-Reduce üretmek için dört phase kullandım. Önce her row kendi katkılarını doğudaki helper PE'ye reduce ediyor. Sonra bu row sum'lar helper column boyunca reduce edilerek tek global sum elde ediliyor. Üçüncü aşamada global sum helper column boyunca geri broadcast ediliyor. Son aşamada her helper sonucu kendi row'u boyunca bütün compute PE'lere broadcast ediyor. Bu dört aşama tamamlandığında 24 compute PE'nin tamamında aynı scalar var ve solver devam edebiliyor. Burada yaptığımız implementation özellikle scalar f32 ADD ve n eşittir 1 için tasarlandı. Farklı datatype, operator veya büyük message desteği olan general-purpose bir All-Reduce olduğunu söylemiyoruz.

ENGLISH
The composed adapter uses four asynchronous phases. Each row first reduces eastward to its helper. The helper values then reduce along the helper column to one global sum. That sum broadcasts back along the helper column, and each helper finally broadcasts west across its row. When the fourth phase completes, all 24 compute PEs hold the same scalar and the solver can continue. The implementation boundary is intentionally narrow: scalar f32 ADD with n equal to one, not a general-purpose collective for arbitrary messages, datatypes, or operators.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl

## Slide 10 — A helper column enables 2D composition

TÜRKÇE
Neden ayrı bir helper column var? Çünkü compute PE'lerdeki communication resource'ları zaten dolu. memcpy queue 0 ve 1'i, x collective queue 2 ve 3'ü, stencil communication ise queue 4'ten 7'ye kadar olan alanı kullanıyor. Aynı compute PE üzerinde y collective için boş queue kalmıyor. Bu nedenle her row'un doğusuna stencil çalıştırmayan bir helper PE ekledik. Numerical compute grid yine 4'e 6; yalnızca communication grid 4'e 7 oluyor. Helper'lar matrix veya vector parçası tutmuyor, SpMV yapmıyor ve reduction'a sıfır katkı veriyor. Görevleri vertical collective için gerekli communication resource'larını sağlamak. Bu sonucu da dar tutmak gerekir: helper'lar doğruladığımız bu retained mapping için gerekliydi; başka bir queue veya route tasarımının helpersız olamayacağını kanıtlamadık.

ENGLISH
The helper column follows from the retained communication-resource mapping. Compute PEs use queues 0–1 for memcpy, 2–3 for the x collective, and 4–7 for stencil traffic, leaving no queues for a y collective. A helper PE does not instantiate the stencil, so it can host the vertical collective. The numerical grid remains 4×6 while the communication grid becomes 4×7. Helpers own no matrix or vector segment, perform no SpMV or vector arithmetic, and contribute zero to the reduction. This establishes the need for helpers in the validated mapping, not in every possible collectives_2d design.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md — retained queue/color mapping, 4×6 compute plus 4×1 helper topology, and qualification boundary.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl — concrete compute/helper module placement and resource assignments.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl — zero-contribution helper program and y-collective role.

## Slide 11 — Scope probe: every compute PE receives 300

TÜRKÇE
Performance ölçmeden önce collective'in gerçekten bütün rectangle'ı kapsadığını bağımsız bir scope probe ile test ettik. 24 compute PE sırayla 1'den 24'e kadar değer verdi; dört helper sıfır verdi. Doğru toplam 300. Bütün backend run'larında her compute PE tam olarak 300 aldı. Bu test, sonucun yalnızca bir row veya yalnızca bir column içinde kalmadığını doğrudan gösteriyor. Solver doğruluğunu ayrıca kontrol ettik: iki backend de dört problem size'ın tamamında altı iteration'da converge etti. Dönen solution üzerinden fresh residual ve backward error host'ta yeniden hesaplandı. Scope probe çok güçlü bir functional test, ancak tested 4'e 6 grid ve scalar ADD operation'ı için geçerli; arbitrary topology veya başka collective operation'lar için otomatik garanti değil.

ENGLISH
Before timing the solver, a scope probe tested the collective directly. The 24 compute PEs contributed the integers one through 24, while four helpers contributed zero. The correct global sum is 300, and every compute PE received exactly 300 in all backend runs. That rules out an accidentally row-local or column-local result. Solver correctness was then checked separately: both backends converged in six iterations on all four cases, and fresh residuals and backward errors were recomputed on the host.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md

## Slide 12 — Correct, but slower

TÜRKÇE
Chart complete timed solver integration'ını Fabric Simulator üzerinde karşılaştırıyor. Local z değerleri 4, 8, 16 ve 32. Example-specific SDK backend sırasıyla 63.775, 79.122, 109.839 ve 171.257 cycle kullandı. Composed collectives_2d backend ise 105.511, 120.759, 151.268 ve 212.259 cycle kullandı. Overhead yüzde 65,4'ten yüzde 23,9'a düşüyor; absolute gap yaklaşık 41 bin cycle civarında kalıyor. İki backend de aynı altı iteration'ı ve aynı counted solver work'ü yürüttü, dolayısıyla fark iteration sayısından kaynaklanmıyor. Yine de ölçümü doğru adlandırmalıyız: bunlar physical WSE-3 sonuçları değil, Fabric Simulator device cycle değerleri. Ayrıca her backend ve case için bir observation var; repeated-measurement distribution yok.

ENGLISH
These bars compare complete timed solver integrations in the Fabric Simulator. For local z values 4, 8, 16, and 32, the example-specific backend used 63,775, 79,122, 109,839, and 171,257 cycles. The composed collectives_2d backend used 105,511, 120,759, 151,268, and 212,259 cycles. The overhead falls from 65.4% to 23.9%, while the absolute gap remains near 41,000 cycles. Both backends completed six iterations and the same counted work. These are simulator device cycles, not physical WSE-3 measurements, and there is one observation per backend and case.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md

## Slide 13 — The evidence supports a narrow, useful conclusion

TÜRKÇE
Bu veriden çıkarabileceğimiz güvenli sonuç dar ama yararlı: composed integration, test ettiğimiz design ve resource mapping altında daha yavaş. Absolute gap'in yaklaşık sabit kalması, local z büyüdükçe amortize edilen nispeten sabit bir communication veya integration cost olabileceğini düşündürüyor. Fakat dört case ile bunun sebebini kanıtlamış olmuyoruz. Timing yalnızca isolated collective'i değil, host-driven solver'ın tüm timed region'ını kapsıyor. İki arm da aynı 4'e 7 communication topology'sinde çalıştı. Exact cause'u ayırmak için isolated scalar collective microbenchmark, daha ayrıntılı instrumentation ve repeated measurement gerekir. Dolayısıyla bu çalışma bir optimality iddiası değil; correctness'i gösterilmiş ve yeni backend'lerin aynı koşullarda karşılaştırılabileceği bir baseline.

ENGLISH
The defensible conclusion is narrow: this composed integration is slower under the tested design and resource mapping. The roughly constant absolute gap suggests a relatively fixed communication, callback, or integration cost that is amortized as local work grows, but four cases do not identify its cause or establish a general performance law. Timing covers the full host-driven solver region, not an isolated network phase, and both arms use the same 4×7 communication topology. Isolated microbenchmarks, instrumentation, and repeated measurements are needed for causal attribution.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md

## Slide 14 — Next: add a third All-Reduce backend

TÜRKÇE
Mevcut araştırma adımı tamamlandı: SDK source analysis, collectives_2d adapter, helper ve layout integration, scope probe, numerical validation ve matched two-backend benchmark hazır. Yani çalışma blocked değil. Saverio'nun optimized 2D backend'i hazır olduğunda aynı solver interface arkasına üçüncü backend olarak eklenecek. Aynı problem fingerprint'leri, convergence gate'leri, operation count'ları ve timing procedure yeniden kullanılacak. Eğer yeni backend farklı topology veya resource mapping isterse bu fark ayrıca kontrol edilmeli ve açıkça raporlanmalı. Sonraki characterization çalışmaları da isolated collective microbenchmark, repeated measurements ve PE topology/aspect-ratio sweep olacak. Bugünkü ana çıktı, üçüncü backend geldiğinde adil ve yeniden üretilebilir bir comparison yapmayı sağlayan verified harness.

ENGLISH
The current study is complete: SDK analysis, adapter integration, helper and layout work, scope validation, numerical checks, and the matched two-backend benchmark are done. When Saverio's optimized 2D backend is ready, it can become a third backend behind the same solver interface. The same problem fingerprints, convergence gates, operation counts, and timing procedure should be reused. Any topology difference must be controlled or reported explicitly. The immediate characterization work is an isolated scalar collective microbenchmark, repeated measurements, and PE topology or aspect-ratio sweeps.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md — completed matched two-backend results and validation gates.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md — composed adapter, helper topology, and controlled-harness design.
- C:/Users/eyupa/.codex/attachments/90320ad7-bd2a-4758-97f1-78c148eccc7d/pasted-text.txt — user-provided current status for Saverio’s pending backend and requested future-work boundary.

## Slide 15 — Appendix: BiCGStab recurrence and work

TÜRKÇE
Bu appendix slide, operation count'un nereden geldiği sorulursa kullanılabilir. Initial residual oluşturulduktan sonra bir reduction yapılıyor. Her tamamlanan BiCGStab iteration'ında beş timed reduction var: r0 dot v, t dot s, t dot t, r0 dot r ve r dot r. Dolayısıyla k iteration için reduction sayısı 1 artı 5k; SpMV sayısı 1 artı 2k. k eşittir 6 için 31 reduction ve 13 SpMV elde ediyoruz. Iterative vector-update pass sayısı da 6k, yani 36. Bu ledger, reduction backend'lerini kıyaslarken iki arm'ın gerçekten aynı algorithmic work'ü yürüttüğünü kontrol etmek için kullanıldı.

ENGLISH
Use this appendix if the reduction count is questioned. The initial residual produces one reduction. Each completed BiCGStab iteration performs five timed reductions: r0 dot v, t dot s, t dot t, r0 dot r, and r dot r. Therefore k iterations execute 1 plus 5k reductions and 1 plus 2k SpMVs. At k equal to six, that is 31 reductions and 13 SpMVs. The iterative vector-update count is 6k, or 36. This operation ledger verifies that both benchmark arms performed the same algorithmic work.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl

## Slide 16 — Appendix: PE communication resources

TÜRKÇE
Burada experiment-specific resource map'i ayrıntılı görüyoruz. Compute PE'lerde queue 0 ve 1 memcpy için, 2 ve 3 x collectives_2d için, 4'ten 7'ye kadar olan queue'lar stencil için ayrılmış durumda. Helper PE'lerde stencil olmadığı için queue 4 ve 5 y collective'e verilebiliyor. x collective color 8 ve 9'u, y collective color 12 ve 13'ü kullanıyor. Color ile task ID aynı şey değil: color fabric üzerindeki communication stream ve route ile ilgili; task ID ise PE içinde çalışacak handler'ı seçiyor. Bu mapping bu integration için kodda açıkça tanımlandı. Bütün Cerebras programlarının aynı numaraları veya aynı helper topology'sini kullanacağı sonucu çıkarılmamalı.

ENGLISH
This is the experiment-specific static resource map. Compute PEs use queues 0–1 for memcpy, 2–3 for x collectives_2d, and 4–7 for the stencil. Helpers have no stencil and use queues 4–5 for y collectives_2d. The x collective uses colors 8 and 9; y uses colors 12 and 13. Colors and task IDs are different namespaces: colors describe fabric streams and routes, while task IDs identify local handlers. These assignments belong to this integration and should not be generalized to every Cerebras program.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl

## Slide 17 — Appendix: numerical validation

TÜRKÇE
Numerical validation tarafında sekiz run'ın tamamı altı iteration'da converge etti. Dört local z değeri için iki backend'in host üzerinde yeniden hesaplanan fresh relative residual değerleri 1 çarpı 10 üzeri eksi 3'ün altında kaldı. Relative backward error yaklaşık 8,66 çarpı 10 üzeri eksi 5 ile 2,68 çarpı 10 üzeri eksi 4 arasında. Host ve WSE solution'ları arasındaki maximum difference ise yaklaşık 3,81 çarpı 10 üzeri eksi 6 ile 9,16 çarpı 10 üzeri eksi 5 arasında. Backend'ler arasında küçük floating-point farkları beklenir, çünkü summation order değişiyor. Correctness'i bitwise equality ile değil; convergence, fresh residual, backward error, Host/WSE agreement, matched problem fingerprint ve scope probe'ı birlikte kullanarak değerlendirdik.

ENGLISH
All eight runs converged in six iterations. Fresh relative residuals remained below 1e−3. Relative backward errors ranged from approximately 8.66e−5 to 2.68e−4, and Host/WSE maximum solution differences ranged from about 3.81e−6 to 9.16e−5. Small differences between backends are expected because floating-point summation order changes. Correctness was assessed with convergence, host-recomputed fresh residuals, backward error, Host/WSE agreement, matched problem fingerprints, and the independent scope probe—not bitwise equality.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md

## Slide 18 — Appendix: CG vs BiCGStab

TÜRKÇE
Bu destekleyici deney, iteration count'un tek başına performance açıklamadığını gösteriyor. Aynı 4'e 6 SPD problem'lerde CG, BiCGStab'den yüzde 15,7 ile 23,4 arasında daha az cycle kullandı; buna rağmen CG 9 veya 10, BiCGStab ise 6 iteration yaptı. Sebep, bir CG iteration'ının daha az SpMV, reduction ve vector pass içermesi. Dolayısıyla yalnızca “hangi solver daha az iteration yaptı?” diye bakmak yanıltıcı. Elbette applicability farkı var: CG SPD matrix gerektiriyor; BiCGStab genuinely nonsymmetric system'lerde de kullanılabiliyor. Bu slide ana collective sonucunu değiştirmiyor, fakat algorithmic work ile iteration sayısını ayırmanın neden önemli olduğunu gösteriyor.

ENGLISH
This supporting experiment shows why iteration count is not a performance metric by itself. On the same fixed 4×6 SPD cases, CG used 15.7%–23.4% fewer cycles than BiCGStab even though CG took 9 or 10 iterations and BiCGStab took six. Each CG iteration performs fewer SpMVs, reductions, and vector passes. Applicability still matters: CG requires an SPD matrix, while BiCGStab can address genuinely nonsymmetric systems.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md

## Slide 19 — Appendix: baseline validation before changing the collective

TÜRKÇE
Collective backend'i değiştirmeden önce official f32 path'in doğru çalıştığını ayrı baseline'larla gösterdik. Birinci official-driver SPD case 5'e 5 PE grid, local z eşittir 5 ve N eşittir 125. İkinci SPD case 4'e 6 grid, local z eşittir 8 ve N eşittir 192. Sonra aynı 4'e 6 geometry üzerinde controlled, genuinely nonsymmetric bir extension çalıştırdık. Üç case de altı iteration'da tamamlandı ve recorded numerical checks'i geçti. Nonsymmetric case için host'ta yeniden hesaplanan fresh relative L2 residual yaklaşık 7,33 çarpı 10 üzeri eksi 4. İfade sınırı önemli: ilk iki case official-driver baseline, üçüncü controlled extension; bunlara “üç official case” demiyoruz.

ENGLISH
Before changing the collective backend, the official f32 path was reproduced on two official-driver SPD baselines and one controlled genuinely nonsymmetric extension. The square baseline used 5×5 PEs, local z 5, and N 125. The rectangular baseline used 4×6 PEs, local z 8, and N 192. The nonsymmetric extension kept the 4×6 geometry. All three completed in six iterations and passed the recorded checks. The nonsymmetric fresh relative L2 residual was approximately 7.33e−4. The third case is a controlled extension, not a third official case.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/RESULTS.md — official square and rectangular baseline dimensions, matrix class, iterations, and run outcomes.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/VALIDATION_20260720.md — detailed numerical validation for the two official-driver SPD baselines.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md — controlled genuinely nonsymmetric case, six iterations, and fresh relative L2 residual 7.32575429e−4.

## Slide 20 — Appendix: SDK BiCGStab source anatomy

TÜRKÇE
Son appendix slide, official SDK kodu ile bizim eklediğimiz parçaları ayırıyor. run.py input transfer'lerini, solver launch'ını, host-side convergence loop'u, timing'i ve validation'ı yönetiyor. layout.csl PE rectangle'ı ve module placement'ı tanımlıyor. kernel.csl BiCGStab phase'lerini yürütüyor; local BLAS için blas.csl, SpMV ve neighbor exchange için stencil_3d_7pts, example-specific global reduction için benchmark-libs/allreduce kullanılıyor. Solver recurrence, BLAS, stencil ve SDK primitive'leri reuse edildi. Bizim implementation work'ümüz alternate scalar adapter, helper program, resource-aware layout integration, scope probe ve matched benchmark harness. Katkıyı en doğru şu cümle anlatıyor: SDK'nin row ve column collectives_2d primitive'lerini birleştirerek rectangle-wide scalar All-Reduce adapter geliştirdim ve solver'a entegre ettim.

ENGLISH
This final appendix separates reused SDK components from the Experiment 010 work. run.py manages transfers, launches, host-side convergence, timing, and validation. layout.csl maps modules to the PE rectangle. kernel.csl runs the BiCGStab phases and calls blas.csl, stencil_3d_7pts, and the example-specific benchmark-libs/allreduce. The solver recurrence, BLAS, stencil, and SDK primitives were reused. The alternate scalar adapter, helper program, resource-aware layout integration, scope probe, and matched benchmark harness were implemented for the study.

[Sources]
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md — audited map of the official host-driven BiCGStab example.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/run.py — host driver, transfers, convergence loop, timing, and validation.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl — official PE rectangle and module placement.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl — official host-driven BiCGStab solver phases.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl — PE-local dot products and norm operations.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/stencil_3d_7pts/pe.csl — structured seven-point SpMV and neighbor exchange.
- C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl — example-specific rectangle-wide All-Reduce.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl; C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl; C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl; C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl — Experiment 010 adapter, helper, and layout integration.
- C:/Users/eyupa/Documents/Cerebras 2/cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md — scope probe, validation gates, and matched benchmark harness.

