# TÜRKÇE SEÇENEK

# Implementing 2D All-Reduce for BiCGStab on Cerebras WSE-3

## Sunucu Konuşma Metni

**Not:** Slide içeriği İngilizce kalır. Konuşma metni Türkçedir; `All-Reduce`, `Reduce`, `Processing Element (PE)`, `SpMV`, `AXPY`, `collectives_2d`, `backend`, `adapter`, `helper`, `queue`, `color`, `scope probe`, `residual` ve `Fabric Simulator` gibi teknik terimler İngilizce bırakılmıştır.

**Hedef süre:** Ana anlatım 15–18 dakika. Appendix slide’ları ve sorular bu süreye dahil değildir.

**Ana katkı cümlesi:** “SDK’nin row ve column `collectives_2d` primitive’lerini compose ederek rectangle-wide scalar bir All-Reduce adapter implement edip BiCGStab’e entegre ettim.”

## Kısa özet

Bu çalışma, BiCGStab’in distributed dot product’ları için gereken global scalar’ın bütün 2D PE rectangle üzerinde nasıl üretildiğini inceliyor. Official f32 BiCGStab example normal `collectives_2d` API’sini değil, ayrı bir example-specific `benchmark-libs/allreduce` implementation’ını kullanıyor. Ben normal row ve column primitive’lerini east helper column üzerinden compose eden scalar f32 ADD adapter geliştirdim; solver’a entegre ettim ve 24-PE scope probe ile dört matched solver case üzerinde doğruladım. Adapter doğru çalıştı, fakat complete solver integration’da SDK example-specific All-Reduce’dan %23,9–%65,4 daha yavaştı. Bu, yeni bir general-purpose collective veya physical-hardware performance iddiası değil; doğrulanmış bir baseline ve future third-backend comparison için kontrollü bir deney altyapısıdır.

## Slide-by-slide konuşma metni

### Slide 1 — Implementing 2D All-Reduce for BiCGStab on Cerebras WSE-3

Temel sorumuz şu: BiCGStab 2D PE mesh üzerine dağıtıldığında her PE’nin local dot-product katkısı nasıl tek scalar’a dönüşür ve sonuç bütün PE’lere nasıl geri döner? SDK example’da All-Reduce var, fakat normal `collectives_2d` API’siyle oluşturulmamış. Ben row ve column primitive’lerinden scalar’a özel bir adapter geliştirdim, solver’a entegre ettim, scope ve numerical behavior’ı doğruladım ve example-specific backend ile karşılaştırdım. BiCGStab’i sıfırdan implement etmedim ve yeni bir All-Reduce algoritması icat etmedim.

### Slide 2 — Local dot products require a global scalar

Her participant global vector’ün yalnızca kendi bölümünü tutar ve local dot product hesaplar. Matematiksel dot product bütün local partial değerlerin toplamıdır. `Reduce` toplamı yalnızca root’a verir; BiCGStab ise `alpha`, `omega`, `beta` ve convergence kontrolü için sonucu bütün participant’larda kullanır. Gereken semantic `SUM` kullanan `MPI_Allreduce` ile aynıdır: partial değerleri birleştir ve sonucu herkese geri ver.

### Slide 3 — WSE-3 is a programmable 2D mesh

WSE-3 büyük bir 2D Processing Element mesh’tir. Her PE’de local compute, local memory ve programmable router vardır. PE, bu anlatımda küçük bir MPI rank’e benzer; fakat klasik CPU core veya GPU lane değildir. `Color` bir communication stream ve routing configuration’ı, `queue` ise trafiğin buffer’ını ifade eder.

### Slide 4 — The system spans a PE rectangle

Problem 4×6 compute grid’e dağıtılıyor. Her compute PE distributed vector’lerin z yönündeki local segment’ini tutuyor. Sparse matrix 3D seven-point stencil ile temsil ediliyor; SpMV çoğunlukla local hesap ve komşu exchange ile ilerliyor. `SpMV`, sparse matrix–vector multiplication; `AXPY`, `y = a x + y` gibi local vector update demek. Dot product için 24 PE’nin local scalar’ları bütün rectangle boyunca birleştirilmeli.

### Slide 5 — Six iterations trigger 31 global reductions

BiCGStab SpMV’leri, local vector recurrence’ları ve global dot product’ları sırayla kullanır. Global scalar hazır olmadan bir sonraki phase doğru ilerleyemez. Ölçülen altı-iteration path içinde 13 SpMV, 31 dot-product/All-Reduce sequence ve 36 iterative vector-update pass var; initial residual için üç vector pass daha bulunuyor. Bu 31 sayısı yalnızca bu tamamlanmış path’in operation count’udur.

### Slide 6 — Two collective paths

Official f32 BiCGStab example normal `collectives_2d` package’ını import etmiyor; ayrı `benchmark-libs/allreduce` implementation’ını kullanıyor. Bu library row reduction, column reduction ve rectangle broadcast’ı kendisi yönetiyor. Normal `collectives_2d` tarafında x instance yalnızca row, y instance yalnızca column içinde çalışıyor. İkisi de SDK’nin parçası, fakat source seviyesinde birbirine bağlı değiller.

### Slide 7 — A rectangle-wide All-Reduce needs both axes

Rectangle-wide All-Reduce dört phase ile compose ediliyor: her row doğudaki helper’a reduce ediyor; row sum’lar helper column boyunca reduce ediliyor; global sum helper column boyunca geri broadcast ediliyor; ardından her helper kendi row’una broadcast ediyor. Son phase bittiğinde bütün compute PE’ler aynı scalar’a sahip. Bu implementation yalnızca scalar f32 ADD ve `n = 1` içindir; general-purpose bir All-Reduce değildir.

### Slide 8 — A helper column enables 2D composition

Helper column’ın nedeni queue mapping’dir. Compute PE’lerde memcpy queue 0–1’i, x collective 2–3’ü, stock stencil 4–7’yi kullanıyor; y collective için boş queue kalmıyor. Bu nedenle her row’un doğusuna stencil çalıştırmayan helper PE ekleniyor. Numerical grid 4×6 kalıyor; communication grid 4×7 oluyor. Helper’lar data tutmuyor, SpMV yapmıyor ve reduction’a sıfır contribute ediyor. Bu sonuç yalnızca doğruladığımız retained mapping için geçerlidir.

### Slide 9 — Scope probe: every compute PE receives 300

24 compute PE 1’den 24’e kadar değer contribute etti; dört helper sıfır contribute etti. Doğru global sum 300’dür. Sekiz backend run’ının tamamında her compute PE 300 aldı. Bu, adapter’ın yalnızca row-local veya column-local olmadığını doğrudan gösterdi. Solver correctness ayrıca fresh residual ve backward error ile doğrulandı.

### Slide 10 — Correct, but slower

Fabric Simulator’da local z 4, 8, 16 ve 32 için example-specific backend 63.775, 79.122, 109.839 ve 171.257 cycle; composed backend 105.511, 120.759, 151.268 ve 212.259 cycle kullandı. Overhead %65,4’ten %23,9’a indi; absolute gap yaklaşık 41 bin cycle kaldı. İki backend de altı iteration yaptı. Bunlar physical WSE-3 ölçümleri değil ve her backend/case için yalnızca tek observation var.

### Slide 11 — The evidence supports a narrow, useful conclusion

Savunabileceğimiz sonuç şu: composed integration, test edilen design ve resource mapping altında daha yavaş. Yaklaşık sabit gap, relatively fixed integration cost’un local z büyüdükçe amortize edildiğini düşündürüyor; fakat dört case general performance law kanıtlamaz. Timing isolated collective’i değil, full host-driven solver region’ını kapsıyor. Exact cause için isolated microbenchmark ve repeated measurement gerekir.

### Slide 12 — Next: add a third All-Reduce backend

SDK analysis, adapter integration, scope validation, numerical checks ve matched two-backend benchmark tamamlandı; çalışma blocked değil. Optimized 2D backend hazır olduğunda aynı solver interface arkasına third backend olarak eklenecek. Aynı problem fingerprint’leri, convergence gate’leri, operation count’ları ve timing procedure tekrar kullanılacak. Topology değişirse açıkça raporlanmalı.

### Slide 13 — Appendix: BiCGStab recurrence and work

Initial residual’da bir reduction vardır. Her completed iteration içinde beş timed reduction bulunur. `k` iteration için `1 + 5k` reduction, `1 + 2k` SpMV ve `6k` iterative vector-update pass vardır. `k = 6` için sonuç 31 reduction, 13 SpMV ve 36 vector pass’tir.

### Slide 14 — Appendix: PE communication resources

Compute PE’lerde memcpy queue 0–1’i, x collective 2–3’ü, stencil 4–7’yi kullanır. Helper’larda memcpy 0–1, x collective 2–3 ve y collective 4–5’tedir; stencil yoktur. `Color` ve `task ID` farklı namespace’lerdir. Bu assignment bu integration’a özgüdür.

### Slide 15 — Appendix: numerical validation

Sekiz run’ın tamamı altı iteration’da converge etti. Fresh relative residual değerleri `1e−3` altında kaldı. Relative backward error yaklaşık `8.66e−5`–`2.68e−4`, Host/WSE maximum difference `3.81e−6`–`9.16e−5` arasındaydı. Correctness bitwise equality ile değil; convergence, fresh residual, backward error, Host/WSE agreement, matched fingerprint ve scope probe ile değerlendirildi.

### Slide 16 — Appendix: CG vs BiCGStab

Aynı fixed 4×6 SPD case’lerinde CG, BiCGStab’den %15,7–%23,4 daha az cycle kullandı; buna karşın CG 9–10, BiCGStab 6 iteration yaptı. Çünkü CG iteration başına daha az SpMV, reduction ve vector pass yürütüyor. Iteration count tek başına performance metric değildir. CG SPD matrix gerektirir; BiCGStab genuinely nonsymmetric system’lerde de kullanılabilir.

### Slide 17 — Appendix: baseline validation before changing the collective

Collective backend değiştirilmeden önce iki official-driver SPD baseline ve bir controlled genuinely nonsymmetric extension çalıştırıldı. Üç case de altı iteration’da tamamlandı ve validation gate’lerini geçti. Nonsymmetric case’in host-recomputed fresh relative L2 residual’ı yaklaşık `7.33e−4` idi. İlk iki case official baseline, üçüncü controlled extension’dır; “üç official case” denmemeli.

### Slide 18 — Appendix: SDK BiCGStab source anatomy

`run.py` input, transfer, convergence loop ve timing’i yönetir. `layout.csl` PE rectangle ve placement’ı tanımlar. `kernel.csl`, local BLAS için `blas.csl`, SpMV için `stencil_3d_7pts`, example-specific reduction için `benchmark-libs/allreduce` kullanır. Solver recurrence, BLAS, stencil ve SDK primitive’leri reuse edildi. Alternate scalar adapter, helper program, resource-aware layout integration, scope probe ve matched benchmark harness implement edildi.

## Türkçe hızlı Q&A

### SDK zaten `collectives_2d` kullanmıyor mu?

SDK’de `collectives_2d` var; fakat official f32 BiCGStab example onu import etmiyor. Ayrı `benchmark-libs/allreduce` path’ini kullanıyor.

### Yeni bir All-Reduce algoritması mı geliştirdiniz?

Hayır. SDK’nin axis-local row ve column primitive’lerini compose eden scalar f32 ADD adapter implement edip solver’a entegre ettim.

### Helper column numerical problem’i değiştiriyor mu?

Hayır. Helper PE’ler matrix/vector data tutmuyor, SpMV yapmıyor ve reduction’a sıfır contribute ediyor; yalnızca communication resource sağlıyor.

### Scope’un bütün rectangle olduğunu nasıl biliyoruz?

1–24 katkılarının toplamı 300 olan scope probe’da bütün compute PE’ler her run’da 300 aldı.

### Neden composed backend daha yavaş?

Yaklaşık 41 bin cycle gap var; fakat timing full solver region’ını kapsıyor. Exact cause için isolated microbenchmark ve instrumentation gerekir.

### Bu physical WSE-3 performance’ı mı?

Hayır. Değerler Fabric Simulator device cycle’larıdır.

### En önemli caveat nedir?

Sonuç scalar operation, tested topology, resource mapping ve simulator koşullarıyla sınırlıdır; arbitrary collective veya physical hardware’a genellenmemelidir.

## Güvenli ifade sınırları

- Söyleyin: “Official f32 BiCGStab example ayrı example-specific `benchmark-libs/allreduce` path’ini kullanıyor.”
- Söyleyin: “Row ve column `collectives_2d` primitive’lerini compose ederek rectangle-wide scalar adapter geliştirdim.”
- Söyleyin: “Scope probe bütün 24 compute PE’nin global sum’ı aldığını doğruladı.”
- Söylemeyin: “BiCGStab’i sıfırdan implement ettim.”
- Söylemeyin: “Yeni general-purpose All-Reduce algoritması icat ettim.”
- Söylemeyin: “Bütün `collectives_2d` design’ları helper PE gerektirir.”
- Söylemeyin: “Simulator cycle’ları physical WSE-3 ölçümüdür.”

---

# ENGLISH OPTION

# Implementing 2D All-Reduce for BiCGStab on Cerebras WSE-3

## Presenter Brief

**Audience:** ParCoreLab researchers and graduate students familiar with parallel computing, HPC, numerical algorithms, and MPI, but not necessarily with Cerebras systems  
**Target duration:** 15–18 minutes, excluding extended discussion  
**Central contribution:** “I implemented and integrated a rectangle-wide scalar All-Reduce adapter by composing the SDK’s row and column `collectives_2d` primitives.”

## Executive summary

This talk explains why BiCGStab’s global dot products require an All-Reduce across a distributed PE rectangle, clarifies an important SDK distinction, and presents a controlled implementation study on the WSE-3 Fabric Simulator. The official f32 BiCGStab example uses a separate example-specific `benchmark-libs/allreduce`, whereas normal compiler-provided `collectives_2d` primitives operate along one mesh dimension at a time. I composed those axis-local primitives into a rectangle-wide scalar f32 ADD adapter using an east helper column, integrated it into the host-driven SDK BiCGStab structure, and validated it with a 24-PE scope probe and four matched solver cases. The adapter was correct, but its complete solver integration was slower than the example-specific All-Reduce by 23.9%–65.4%; this is a useful validated baseline for a future third-backend comparison with Saverio’s pending implementation, not a claim of a new general-purpose collective or of physical-hardware performance.

## Slide-by-slide talk track

### Slide 1 — Implementing 2D All-Reduce for BiCGStab on Cerebras WSE-3

**Target time:** 60–75 seconds

The question behind this work is simple: when BiCGStab is distributed over a two-dimensional PE mesh, how do its local dot-product contributions become one scalar that every PE can use? The SDK example already contains an All-Reduce, but it is not built from the normal `collectives_2d` API. I therefore implemented a separate, specialized scalar adapter from the normal row and column primitives, integrated it into the solver, validated its scope and numerical behavior, and compared it against the example-specific backend. The result is functionally successful but slower, which gives us a clean baseline and a precise next experiment.

**Say explicitly:** I did not implement BiCGStab from scratch and did not invent a new All-Reduce algorithm.

**Transition:** First, establish why the solver needs global communication at all.

**[Sources]**

- `cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`

### Slide 2 — Local dot products require a global scalar

**Target time:** 70–85 seconds

Use the MPI analogy before introducing Cerebras terminology. Each participant owns part of two vectors and can compute only a local dot product; the mathematical dot product is the sum of all local partials. A Reduce would deliver that sum only to a root, while BiCGStab needs the scalar on every participant so each one can update its local vector segment with the same coefficients. The required semantic operation is therefore equivalent to `MPI_Allreduce` with `SUM`. Point to the exact slide sentence: `MPI_Allreduce = Reduce + result returned to every participant`. Save the term Processing Element, or PE, for Slide 3.

**Qualification:** The payload is small, but global synchronization and communication are not free.

**Transition:** Now introduce only the Cerebras architecture needed to understand that operation.

**[Sources]**

- `cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md`
- `cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md`

### Slide 3 — WSE-3 is a programmable 2D mesh

**Target time:** 70–85 seconds

Now translate the generic participant or rank into the Cerebras execution model. WSE-3 is a very large two-dimensional mesh of Processing Elements. A PE is a small compute-and-memory unit with local storage and a programmable router; it is not simply a CPU core or a GPU lane backed by a conventional shared-memory hierarchy. For this talk, a PE resembles a small MPI rank because it owns local state, performs local work, and communicates explicitly with other participants. Neighboring PEs communicate over the on-wafer fabric, and software assigns routing resources to communication streams. In this experiment, we use only a small rectangular subgrid in the Fabric Simulator.

**Define aloud:** A “color” identifies a fabric communication channel and routing configuration; a queue buffers traffic entering or leaving a PE.

**Qualification:** This is the minimum execution model needed for the experiment, not a complete WSE architecture lecture.

**[Sources]**

- `cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md`
- `cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md`

### Slide 4 — The system spans a PE rectangle

**Target time:** 75–90 seconds

The numerical problem is mapped to a 4×6 compute grid. Each compute PE owns one local z-directed segment of every distributed vector in its local memory. The sparse matrix is represented implicitly by a three-dimensional seven-point stencil: most work is local, while values at subdomain boundaries move between neighboring compute PEs. That produces the SpMV operations such as `v = A p` without storing a dense matrix. Vector updates are also local. Dot products are the exception: every PE first produces a local scalar, and those 24 values must be combined across the complete rectangle.

**Define aloud:** SpMV means sparse matrix–vector multiplication; an AXPY-style update is a local operation such as `y = a x + y`.

**Qualification:** The helper column introduced later does not own any part of this matrix or vector partition.

**[Sources]**

- `cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`

### Slide 5 — Six iterations trigger 31 global reductions

**Target time:** 80–95 seconds

BiCGStab solves general nonsymmetric linear systems by alternating sparse matrix–vector products, local vector recurrences, and global dot products. We do not need the full recurrence on this slide; follow the data dependencies instead. A dot product produces a coefficient used by the next update, so the next solver stage cannot proceed correctly until the global scalar is available. In the studied six-iteration execution, the timed region contains 13 SpMVs, 31 dot-product/All-Reduce sequences, and 36 iterative vector-update passes, plus three initial residual vector passes. That frequency makes reduction integration an important part of the solver’s execution cost.

**Qualification:** “31 reductions” is the count for the measured six-iteration path, not a universal constant for every BiCGStab run.

**Transition:** The next slide resolves the most important SDK naming ambiguity.

**[Sources]**

- `cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/experiment_contract.json`

### Slide 6 — Two collective paths

**Target time:** 80–95 seconds

The SDK contains both mechanisms, but the f32 BiCGStab example does not import normal `collectives_2d`. Its host-driven `kernel.csl` imports the separate example library `benchmarks/benchmark-libs/allreduce`. That library manually manages a rectangle-wide operation using row reduction, column reduction, a custom rectangle broadcast, route reconfiguration, control wavelets, and teardown handlers. By contrast, a normal `collectives_2d` x instance operates within one row, and a y instance operates within one column. In MPI terms, these are separate row and column communicators; neither primitive alone is equivalent to `MPI_Allreduce` over the entire Cartesian grid.

**Say explicitly:** The two components are both shipped with the SDK, but the example-specific All-Reduce does not call `collectives_2d` at the source/API level.

**[Sources]**

- `sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl`
- `sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl`
- `sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/layout.csl`
- `sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`

### Slide 7 — A rectangle-wide All-Reduce needs both axes

**Target time:** 80–95 seconds

The adapter composes four asynchronous primitive calls. First, every row reduces eastward to its helper. Second, those row sums reduce down the helper column to the bottom helper. Third, the global sum broadcasts back through the helper column. Fourth, each helper broadcasts the result west across its row. Compute PEs enter the final x broadcast after their row reduction and wait while the helper-side controller executes the two y phases. When the fourth phase completes, every compute PE has the same scalar and the BiCGStab command stream can continue.

**Say explicitly:** This is a scalar f32 ADD adapter with `n == 1`, not a general implementation supporting arbitrary payloads, datatypes, or operators.

**Implementation anchors:** Compute-side control is in `collectives_x_endpoint.csl`; the full helper-side x/y controller is in `collectives_xy_root.csl`.

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl`

### Slide 8 — A helper column enables 2D composition

**Target time:** 80–95 seconds

Read the visible queue callout as the reason for the topology: `memcpy` uses queues 0–1, the x collective uses 2–3, and the stock seven-point stencil uses 4–7, so no compute-PE queues remain for y. We therefore add one stencil-free helper PE to the east of each row, changing the communication rectangle from 4×6 to 4×7 while leaving the 4×6 compute problem unchanged. Helpers host the vertical collective, contribute zero, and perform no SpMV or vector arithmetic.

**Qualification:** This proves that a direct drop-in did not fit under the retained mapping. It does not prove that every possible redesign needs helpers.

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl`

### Slide 9 — Scope probe: every compute PE receives 300

**Target time:** 70–85 seconds

Before timing the solver, we ran an explicit scope probe. The 24 compute PEs contributed the values 1 through 24, and the four helpers contributed zero. The mathematically correct sum is 300. Every compute PE received exactly 300 in all eight backend runs, so the adapter did not accidentally stop at a row-only or column-only result. We then checked solver correctness separately: both backends converged in six iterations for all four cases, and fresh residuals and backward errors were recomputed on the host from the returned solutions.

**Qualification:** The probe directly validates the tested 4×6 compute grid; it is not evidence for every arbitrary grid or collective operation.

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/common/run_spd_backend.py`

### Slide 10 — Correct, but slower

**Target time:** 80–95 seconds

These bars show complete timed solver integrations on the Fabric Simulator. At local z values 4, 8, 16, and 32, the example-specific backend took 63,775, 79,122, 109,839, and 171,257 cycles. The composed backend took 105,511, 120,759, 151,268, and 212,259 cycles, corresponding to overheads of 65.4%, 52.6%, 37.7%, and 23.9%. The absolute gap stays close to 41,000 cycles while local computation grows. Both arms converged in six iterations and performed identical counted solver work, so the comparison is not explained by one backend taking more iterations.

**Qualification:** These are recorded Fabric Simulator cycles from one observation per backend/case, not measurements from a physical WSE-3 system.

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/experiment_contract.json`

### Slide 11 — The evidence supports a narrow, useful conclusion

**Target time:** 75–90 seconds

The correct interpretation is that this composed integration is slower under the tested design and resource mapping. The nearly constant absolute difference suggests that a relatively fixed communication, callback, or integration cost is being amortized as local z work increases, but four cases do not establish a general performance law. The timing spans the full host-driven solver region, including command sequencing and the host-side `xi` transfers used for convergence checks; it does not isolate network latency or any one phase. Both benchmark arms also use the same 4×7 helper topology, so this is not a direct timing comparison against the untouched official 4×6 example.

**Say explicitly:** Correctness is established; causal attribution of the overhead requires additional instrumentation or microbenchmarks.

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`

### Slide 12 — Next: add a third All-Reduce backend

**Target time:** 70–85 seconds

Our SDK analysis, composed adapter study, scope validation, numerical checks, and matched two-backend benchmark are complete. We are validated, benchmarked, and not blocked. Saverio’s optimized 2D backend remains under development; when it is ready, it becomes backend 3 in the existing harness with the same problem fingerprints, convergence gates, operation counts, and timing procedure. If it requires a different topology, that difference must be controlled or reported explicitly.

The lower row is planned work, not completed work: an isolated scalar collective microbenchmark, repeated measurements, and a PE topology/aspect-ratio sweep. Resource remapping, larger payloads, additional matrix classes, preconditioning, and physical WSE measurements are later possibilities that belong in discussion rather than the main slide.

**Closing line:** The main contribution is a verified integration and comparison framework that turns the next collective design into a controlled experiment rather than an anecdotal timing run.

**[Sources]**

- `cerebras-lab/BICGSTAB_RESEARCH_COMPLETE.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/README.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`
- Attached revision brief — current status of Saverio’s pending backend and requested future-work boundary

### Slide 13 — Appendix: BiCGStab recurrence and work

**Target time if opened:** 45–60 seconds

Use this slide only if someone asks where the reductions occur. The initial residual computes `r₀ = b − A x₀`, copies it into `r` and `p`, and reduces `ξ = (r,r)`. Each completed iteration then reduces `(r₀,v)`, `(t,s)`, `(t,t)`, `(r₀,r)`, and `(r,r)`, for five timed reductions per iteration. Therefore, for `k` completed iterations, the measured path has `1 + 5k` reductions and `1 + 2k` SpMVs; at `k = 6`, those become 31 and 13. The 36 iterative vector-update passes are `6k`.

**[Sources]**

- `cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/experiment_contract.json`
- `sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl`

### Slide 14 — Appendix: PE communication resources

**Target time if opened:** 45–60 seconds

On compute PEs, memcpy uses queues 0–1, `mpi_x` uses queues 2–3, and the stock stencil uses queues 4–7. On helpers, memcpy uses 0–1, `mpi_x` uses 2–3, and `mpi_y` uses 4–5; helpers have no stencil. Stencil colors are 0–7, x-collective colors are 8 and 9, and y-collective colors are 12 and 13. Stencil task IDs remain 14–16, the adapter callback uses task ID 13, x internal tasks use 17–18, and y internal tasks use 19–20; colors and task IDs are separate namespaces.

**Qualification:** The code hard-codes the selected collective color IDs for this WSE-3 integration; do not generalize this exact map to every program.

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/kernel.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl`

### Slide 15 — Appendix: numerical validation

**Target time if opened:** 45–60 seconds

All eight runs converged in six iterations. For local z values 4, 8, 16, and 32, fresh relative residuals remained below `1.0e-3` for both backends, and relative backward errors ranged from approximately `8.66e-5` to `2.68e-4`. Host/WSE maximum errors ranged from `3.81e-6` to `9.16e-5`. Small differences between backends are expected because floating-point summation order differs; correctness was judged using convergence, fresh host-recomputed residuals, backward error, host/WSE agreement, matched problem fingerprints, and the independent scope probe—not bitwise equality.

**Exact values are in the slide table; do not round them further when answering a numerical question.**

**[Sources]**

- `cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/input_problem_contract.json`

### Slide 16 — Appendix: CG vs BiCGStab

**Target time if opened:** 45–60 seconds

This supporting result explains why iteration count alone is not a performance metric. On the same fixed 4×6 SPD cases, CG used 47,561, 59,180, 90,811, and 141,961 cycles, while BiCGStab used 61,970, 77,222, 107,723, and 168,726 cycles. CG took 9–10 iterations versus six for BiCGStab, yet used 15.7%–23.4% fewer cycles because each CG iteration performed fewer SpMVs, reductions, and vector passes. This comparison concerns SPD cases, where CG is applicable; BiCGStab’s broader value is that it also supports nonsymmetric systems.

**[Sources]**

- `cerebras-lab/experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md`
- `cerebras-lab/experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md`
- `cerebras-lab/experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md`

### Slide 17 — Appendix: baseline validation before changing the collective

**Target time if opened:** 50–65 seconds

Use this slide to establish experimental sequencing. Before changing the collective backend, we reproduced the official f32 path on two generated SPD baselines: a 5×5 grid with local z=5 and N=125, and a 4×6 grid with local z=8 and N=192. We then ran a controlled genuinely nonsymmetric extension on the same 4×6, z=8, N=192 geometry. All three completed in six iterations and passed their recorded numerical checks. The nonsymmetric case records a freshly recomputed relative L2 residual of `7.32575429e-4`, shown on the slide as approximately `7.33e-4`.

**Qualification:** The first two are official-driver SPD baselines. The third is a controlled nonsymmetric extension, not a third untouched official case. The baseline reports’ L2 values are recursive residual measures; only the nonsymmetric report records the fresh relative L2 value cited here.

**[Sources]**

- `cerebras-lab/experiments/007_official_bicgstab_f32/RESULTS.md`
- `cerebras-lab/experiments/007_official_bicgstab_f32/VALIDATION_20260720.md`
- `cerebras-lab/experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md`

### Slide 18 — Appendix: SDK BiCGStab source anatomy

**Target time if opened:** 55–70 seconds

Walk the host-driven path from left to right. `run.py` builds and transfers inputs, drives the convergence loop, records timing, and validates the solution. `layout.csl` defines the PE rectangle and module placement. `kernel.csl` implements the BiCGStab phases and calls `blas.csl` for PE-local dot and norm operations, `stencil_3d_7pts` for structured SpMV and neighbor exchange, and `benchmark-libs/allreduce` for the example-specific rectangle-wide All-Reduce. The key boundary is reuse versus integration: the solver recurrence, BLAS, stencil, and SDK communication primitives were reused; the alternate scalar adapter, helper program, resource-aware layout integration, scope probe, and matched harness were our work.

**Say the contribution exactly:** “I implemented and integrated a rectangle-wide scalar All-Reduce adapter by composing the SDK’s row and column `collectives_2d` primitives.”

**Qualification:** Do not say that BiCGStab was implemented from scratch or that a new collective algorithm was invented. The validated integration uses the host-driven `kernel.csl` structure, not the separate device-driven solver variant.

**[Sources]**

- `cerebras-lab/experiments/007_official_bicgstab_f32/ANATOMY.md`
- `sdk-examples-v2.10.0/benchmarks/bicgstab/run.py`
- `sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl`
- `sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl`
- `sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl`
- `sdk-examples-v2.10.0/benchmarks/benchmark-libs/stencil_3d_7pts/pe.csl`
- `sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl`
- `cerebras-lab/experiments/010_bicgstab_collectives_2d/DESIGN.md`

## Key terms

**All-Reduce:** A collective that combines one contribution from every participant and returns the result to every participant. The relevant operation here is a scalar f32 sum, analogous to `MPI_Allreduce(..., MPI_SUM, ...)`.

**AXPY / vector update:** A local element-wise operation of the form `y = a x + y`, or a closely related fused recurrence. These updates require no global communication once their scalar coefficients are known.

**Backward error:** A normalized measure of how much the original problem would need to be perturbed for the returned solution to be exact. It complements the residual and host/WSE solution comparison.

**`benchmark-libs/allreduce`:** The separate example-specific library imported by the SDK BiCGStab source. It manually implements rectangle reduction and broadcast with low-level routing and does not import normal `collectives_2d`.

**BiCGStab:** A Krylov iterative method for general nonsymmetric linear systems. Its iteration combines SpMVs, local vector recurrences, and several globally reduced dot products.

**Color:** A Cerebras fabric identifier associated with a communication stream and routing configuration. It is not a visual color and is distinct from a local task ID.

**Communication grid:** Every PE participating in the collective topology. In Experiment 010 it is 4×7 because it includes the helper column.

**Compute grid:** The PEs owning and updating the numerical problem. It remains 4×6, or 24 PEs, in Experiment 010.

**`collectives_2d`:** The normal compiler-provided collective package used here through separate x- and y-dimension instances. Its primitives are axis-local; the experiment adapter explicitly composes them into a rectangle-wide result.

**DSD / DSR:** A Data Structure Descriptor describes how an operation accesses data; a Data Structure Register holds the active hardware descriptor state. Explicit DSR allocation prevents modules on one PE from conflicting over those resources.

**Fabric Simulator:** The simulator used to compile and execute the tested WSE-3 programs and report device-cycle timing. The experiment records one observation per backend/case, and simulator cycles must not be presented as measurements from physical hardware.

**Global reduction:** The combine portion of an All-Reduce. It turns local PE partial sums into one global scalar but does not, by itself, imply that every PE receives that scalar.

**Helper PE:** A PE added for communication orchestration rather than numerical ownership. Each east helper contributes zero, performs no SpMV or solver vector arithmetic, and hosts both collective axes.

**PE (Processing Element):** A small WSE compute-and-memory unit with local storage and a programmable router, connected to neighboring PEs in a two-dimensional mesh.

**Queue:** A finite hardware communication buffer associated with fabric input or output. Queue availability constrained which modules could coexist on the compute PEs under the retained mapping.

**Route:** The programmed path by which a fabric color enters, leaves, or traverses a PE router.

**Scope probe:** An untimed correctness test in which the compute PEs contribute 1 through 24, helpers contribute zero, and every compute PE must receive the sum 300.

**SpMV:** Sparse matrix–vector multiplication. Here the matrix is represented by a seven-point stencil, so each PE performs local arithmetic and exchanges only boundary values with neighboring compute PEs.

**WSE-3:** Cerebras’s third-generation Wafer-Scale Engine. The relevant abstraction in this talk is its large two-dimensional mesh of locally connected PEs.

## Twelve likely technical questions and answers

### 1. How is a Cerebras PE different from a CPU or GPU core?

A Cerebras Processing Element is a small compute-and-memory unit connected directly to neighboring PEs through a programmable on-wafer router. Unlike a CPU core or a GPU execution lane backed by a conventional shared-memory hierarchy, each PE primarily works from its own local memory and communicates explicitly across the two-dimensional mesh.

### 2. Where is the distributed vector stored?

The global vector is partitioned across the 4×6 compute grid, with each compute PE storing one local z-directed segment in its local memory. The four helper PEs do not own parts of the numerical problem; their solver-facing storage is present only to preserve the host ABI and support zero-contribution communication.

### 3. Why does BiCGStab need All-Reduce rather than only Reduce?

Each dot product begins as a local partial sum, but the resulting global scalar is needed by every compute PE to calculate quantities such as `alpha`, `omega`, `beta`, and the next local vector update. A Reduce would leave the answer only at one root; an All-Reduce computes the sum and distributes it back to every participant.

### 4. What exactly did I write versus reuse from the SDK?

I wrote the scalar f32 ADD adapter, its compute- and helper-side asynchronous controllers, the zero-contribution helper program, the resource-aware layout, the scope probe, and the integration and validation infrastructure. I reused the SDK’s BiCGStab mathematics, BLAS operations, seven-point stencil, memcpy and timing support, and the unmodified compiler-provided `collectives_2d` axis primitives.

### 5. Why could both collective axes not run on the compute PEs?

Under the retained WSE-3 mapping, memcpy occupies queues 0–1 and the stock stencil occupies queues 4–7, leaving only queues 2–3. One `collectives_2d` axis needs those two queues, while two axes would need four; the stencil-free helper PEs provide room for the y instance. This is a limitation of this fixed drop-in mapping, not proof that every possible design requires helpers.

### 6. Does the helper column change the numerical problem?

No. The original 4×6 compute grid, matrix, vectors, and local z segments remain unchanged, while helpers perform no SpMV or vector arithmetic and contribute exactly zero to every reduction. They change the communication topology to 4×7 and can affect execution cost and floating-point reduction order, but not the mathematical system being solved.

### 7. Why is the composed implementation slower?

The adapter serializes four axis-collective calls and their callbacks: x-reduce, y-reduce, y-broadcast, and x-broadcast. The example-specific backend uses a specialized single-color state machine with row reduction, column reduction, and a combined rectangle broadcast; the measured composed integration added about 41,000 cycles in each tested case. Because these are complete solver timings, the result does not isolate one primitive or network phase.

### 8. Is a slower result still useful?

Yes. It proves that normal `collectives_2d` primitives can be composed correctly for BiCGStab, exposes the integration and resource costs, and establishes a reproducible baseline for optimized alternatives. A well-controlled negative performance result prevents us from assuming that functional composition is automatically competitive.

### 9. Are we currently blocked?

No—the SDK investigation, adapter implementation, correctness validation, and two-backend baseline comparison are complete. Saverio’s optimized implementation is still pending while he addresses a network-configuration performance issue, but he asked us to continue assuming a normal All-Reduce.

### 10. What will change when Saverio’s implementation is available?

It can be integrated as a third reduction backend behind the same solver interface and tested with the existing problem fingerprints, convergence checks, operation counts, and timing procedure. We will compare correctness and device cycles on identical cases; if its required topology differs, that difference must be controlled or reported explicitly rather than hidden in the performance comparison.

### 11. Did the official SDK path work before the collective was changed?

Yes. We reproduced two official-driver SPD baselines before introducing the alternate backend: 5×5 with local z=5 and N=125, and 4×6 with local z=8 and N=192. Both completed in six iterations and passed the recorded validation. We then added a controlled genuinely nonsymmetric 4×6, z=8, N=192 case, which also completed in six iterations and passed its dedicated checks.

### 12. What does the nonsymmetric case establish?

It demonstrates that the tested host-driven BiCGStab path also solves a genuinely nonsymmetric matrix rather than only the convenient SPD baselines. Its freshly recomputed relative L2 residual was `7.32575429e-4`. It is a correctness extension, not evidence that one collective backend is faster: the one-cycle difference from the rectangular SPD run is not a performance conclusion.

## What I wrote versus what I reused

I did not implement BiCGStab or invent a new collective algorithm. I implemented and integrated a rectangle-wide scalar All-Reduce adapter by composing the SDK’s row and column `collectives_2d` primitives, including the state-machine glue, helper PE program, layout, scope probe, and benchmark validation. The solver equations, local BLAS, stencil SpMV, host-driven execution structure, and underlying SDK communication primitives were reused.

## Claims I can safely make

- The official SDK f32 BiCGStab example imports its separate `benchmark-libs/allreduce`; it does not import normal `collectives_2d`.
- The example-specific library explicitly implements row reduction, column reduction, and rectangle broadcast using low-level routing machinery.
- A normal x primitive is row-local and a normal y primitive is column-local in this integration.
- I implemented and integrated a rectangle-wide scalar All-Reduce adapter by composing the SDK’s row and column `collectives_2d` primitives.
- The adapter supports the scalar f32 ADD reductions required by the studied host-driven BiCGStab path.
- On the tested 4×6 compute grid, every compute PE received the correct scope-probe sum of 300.
- All eight backend runs converged in six iterations and passed the recorded numerical checks.
- The composed backend used more Fabric Simulator cycles in all four matched cases.
- The absolute cycle difference stayed close to 41,000 cycles across the four tested local-z values.
- The percentage overhead decreased as local computation increased; this is a descriptive observation, not a general law.
- Under the retained WSE-3 queue assignment, a direct two-axis drop-in did not fit on the compute PEs.
- Both performance arms used the same 4×7 communication topology, zero-contribution helpers, host driver, problem fingerprints, iteration counts, and counted solver work.
- The SDK study, adapter, validation, and baseline comparison are complete; we are not blocked.

## Claims to avoid

- Do not say that I implemented BiCGStab from scratch.
- Do not say that I invented a new All-Reduce algorithm.
- Do not call the adapter a new native SDK collective.
- Do not describe the adapter as general purpose; it is restricted to scalar f32 ADD with `n == 1`.
- Do not say that normal `collectives_2d` performs a rectangle-wide All-Reduce in one call.
- Do not say that `benchmark-libs/allreduce` is implemented using `collectives_2d`.
- Do not say that helper PEs are required by every possible implementation; they resolve this retained resource mapping.
- Do not imply that helpers own matrix rows or vector segments.
- Do not present Fabric Simulator cycles as physical WSE-3 measurements.
- Do not claim CPU or GPU speedup; no such comparison was performed.
- Do not attribute the full overhead to one collective phase without additional instrumentation.
- Do not compare Experiment 010’s matched 4×7 control cycles directly with the untouched official 4×6 topology as though they were the same experiment.
- Do not claim that four measured sizes establish asymptotic behavior or a general performance law.
- Do not say that the adapter was integrated into both SDK solver variants; it was integrated into the host-driven `kernel.csl` structure.
- Do not say that Saverio’s optimized implementation is complete or already benchmarked.

## Final pre-talk checklist

### Story and timing

- [ ] Rehearse the 12 main slides to 15–18 minutes, including transitions.
- [ ] Keep architecture background limited to concepts needed for the solver and collective.
- [ ] Introduce the MPI row/column communicator analogy before Cerebras implementation detail.
- [ ] Spend the most time on Slides 6–11: SDK distinction, composition, helpers, correctness, and results.
- [ ] Treat Slides 13–18 as optional evidence for questions rather than mandatory main-story material.

### Technical wording

- [ ] Use the exact contribution sentence from the title page of this brief.
- [ ] Say “example-specific SDK All-Reduce” or “`benchmark-libs/allreduce`,” not simply “the SDK collective.”
- [ ] Say “normal compiler-provided `collectives_2d` axis primitives” for the alternate backend.
- [ ] Describe the custom operation as scalar f32 ADD with `n == 1`.
- [ ] State that the helper requirement is conditional on the retained resource mapping.
- [ ] Distinguish the 4×6 compute grid from the 4×7 communication grid.
- [ ] State that the integration uses the host-driven SDK BiCGStab structure.

### Numbers to verify aloud

- [ ] Scope probe: contributions 1 through 24; expected and observed value 300 on every compute PE.
- [ ] Six-iteration work: 13 SpMVs, 31 timed reductions, and 36 iterative vector-update passes.
- [ ] SDK/example cycles: 63,775; 79,122; 109,839; 171,257.
- [ ] Composed cycles: 105,511; 120,759; 151,268; 212,259.
- [ ] Overheads: 65.4%; 52.6%; 37.7%; 23.9%.
- [ ] All eight backend runs converged in six iterations.
- [ ] CG supporting result: 15.7%–23.4% fewer cycles on the matched SPD scaling cases despite more iterations.
- [ ] Original baselines: 5×5/z=5/N=125 and 4×6/z=8/N=192, both SPD and six iterations.
- [ ] Nonsymmetric extension: 4×6/z=8/N=192, six iterations, fresh relative L2 residual `7.32575429e-4` (≈`7.33e-4`).

### Qualifications

- [ ] Call them recorded Fabric Simulator cycles from one observation per backend/case, not hardware performance.
- [ ] Explain that timing covers complete solver integrations and does not isolate collective latency.
- [ ] State that both Experiment 010 arms include the helper column.
- [ ] Present the nearly constant absolute gap as a suggestion of amortization, not a proven law.
- [ ] Do not imply bitwise-identical floating-point results; refer to the validation gates.
- [ ] State that Saverio’s implementation remains pending and will be a future third backend.
- [ ] Describe isolated microbenchmarking, repeated measurements, and topology/aspect-ratio sweeps as future characterization, not completed work.

### Delivery readiness

- [ ] Confirm the performance chart axes and labels match the recorded cycle table.
- [ ] Confirm reduction and broadcast arrows use consistent visual styles.
- [ ] Confirm compute and helper PEs retain consistent colors across all diagrams.
- [ ] Confirm every acronym is defined before first use.
- [ ] Confirm source blocks are present in the PowerPoint speaker notes.
- [ ] Keep this brief open during questions, especially the exact resource map and claim-boundary sections.
