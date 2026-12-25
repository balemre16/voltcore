"use strict";
/* VoltCore Workbench — bilingual (EN/TR) module help data, Layers A & B.
   Vanilla ES2022, zero dependencies. Input names match DEFAULTS in app.js. */
window.VOLTCORE_HELP_MODULES = window.VOLTCORE_HELP_MODULES || {};

Object.assign(window.VOLTCORE_HELP_MODULES, {

"/api/ab/measurement/uncertainty": {
  en: {
    tagline: "Propagates measurement uncertainty, fits lab data, and evaluates the Nernst potential.",
    overview: "Every FIZ/KIM lab number is meaningless without an uncertainty: this page applies first-order error propagation to any expression, fits measured x-y data with a polynomial, and checks a chemistry cell potential. For ITU ELKE_LS it turns FIZ 101E/102E, FIZ 101EL/102EL and KIM 101E bench work into defensible results with error bars.",
    inputs: [
      { name: "expression", desc: "Formula to evaluate, e.g. 'V / I' (units follow the variables)" },
      { name: "variables", desc: "Each symbol's measured value and sigma (standard uncertainty) in its SI unit" },
      { name: "x_data", desc: "Independent lab data points, e.g. time (s) or voltage (V)" },
      { name: "y_data", desc: "Measured response paired with x_data, in the measured unit" },
      { name: "fit_degree", desc: "Polynomial degree for the least-squares fit (dimensionless, usually 1)" },
      { name: "E0", desc: "Standard electrode potential E0 in volts (V) for the Nernst check" },
      { name: "n", desc: "Electrons transferred n in the redox reaction (dimensionless)" },
      { name: "Q", desc: "Reaction quotient Q (dimensionless)" },
      { name: "T_K", desc: "Absolute temperature in kelvin (K)" }
    ],
    outputs: [
      "Propagated value with combined sigma and each variable's sensitivity coefficient",
      "Polynomial fit coefficients, residuals and fit quality on measured x_data/y_data",
      "Nernst potential E at the given T_K, Q and n, plus Physics Verification checks"
    ],
    equations: [
      "sigma_f = sqrt( (df/dV * sigma_V)^2 + (df/dI * sigma_I)^2 + ... )",
      "R = V / I  (example expression; relative uncertainties add in quadrature for products/quotients)",
      "y(x) = a0 + a1*x + ... + a_degree*x^degree  (least-squares fit)",
      "E = E0 - (R*T_K/(n*F)) * ln(Q)"
    ],
    tryThis: "Raise sigma of I in variables and watch sigma_f grow: the least precise instrument dominates the result."
  },
  tr: {
    tagline: "Ölçüm belirsizliğini yayar, laboratuvar verisini fit eder ve Nernst potansiyelini hesaplar.",
    overview: "Her FIZ/KIM laboratuvar sonucu belirsizliği olmadan anlamsızdır: bu sayfa birinci dereceden hata yayılımını her ifadeye uygular, ölçülen x-y verisine polinom fit eder ve bir kimya hücresi potansiyelini doğrular. İTÜ ELKE_LS için FIZ 101E/102E, FIZ 101EL/102EL ve KIM 101E deneylerini hata çubuklarıyla savunulabilir sonuçlara dönüştürür.",
    inputs: [
      { name: "expression", desc: "Hesaplanacak formül, örn. 'V / I' (birimler değişkenlere göre belirlenir)" },
      { name: "variables", desc: "Her sembolün ölçülen değeri ve sigma'sı (standart belirsizlik), kendi SI biriminde" },
      { name: "x_data", desc: "Bağımsız laboratuvar veri noktaları, örn. zaman (s) veya gerilim (V)" },
      { name: "y_data", desc: "x_data ile eşleşen ölçülen yanıt, ölçülen birimde" },
      { name: "fit_degree", desc: "En küçük kareler fit derecesi (boyutsuz, genellikle 1)" },
      { name: "E0", desc: "Nernst kontrolü için standart elektrot potansiyeli E0, volt (V)" },
      { name: "n", desc: "Redoks reaksiyonunda aktarılan elektron sayısı n (boyutsuz)" },
      { name: "Q", desc: "Reaksiyon katsayısı Q (boyutsuz)" },
      { name: "T_K", desc: "Mutlak sıcaklık, kelvin (K)" }
    ],
    outputs: [
      "Birleştirilmiş sigma ile yayılmış değer ve her değişkenin duyarlılık katsayısı",
      "Polinom fit katsayıları, artıklar ve x_data/y_data üzerinden fit kalitesi",
      "Verilen T_K, Q ve n için Nernst potansiyeli E ve Fizik Doğrulama kontrolleri"
    ],
    equations: [
      "sigma_f = sqrt( (df/dV * sigma_V)^2 + (df/dI * sigma_I)^2 + ... )",
      "R = V / I  (örnek ifade; çarpma/bölmede bağıl belirsizliklerin kareleri toplanır)",
      "y(x) = a0 + a1*x + ... + a_derece*x^derece  (en küçük kareler fit)",
      "E = E0 - (R*T_K/(n*F)) * ln(Q)"
    ],
    tryThis: "variables içinde I'ın sigma'sını artırın ve sigma_f'ın büyümesini izleyin: en az hassas alet sonucu domine eder."
  }
},

"/api/ab/embedded/pid-sandbox": {
  en: {
    tagline: "Runs a discrete PID loop on a first-order plant with saturation, like embedded firmware.",
    overview: "A PID controller is the workhorse of EEF 110E and ELK 101E embedded labs: it drives a process output toward a setpoint every sample period dt. This sandbox simulates that loop step by step, including actuator limits u_min/u_max, so students see overshoot, integral windup and derivative kick before touching real hardware.",
    inputs: [
      { name: "kp", desc: "Proportional gain Kp (dimensionless) — reacts to present error" },
      { name: "ki", desc: "Integral gain Ki (1/s) — reacts to accumulated error" },
      { name: "kd", desc: "Derivative gain Kd (s) — reacts to rate of error change" },
      { name: "dt", desc: "Sample period dt (s) of the discrete controller loop" },
      { name: "setpoint", desc: "Target output the loop must reach (plant output units)" },
      { name: "tau", desc: "Plant time constant tau (s) of the first-order process" },
      { name: "gain", desc: "Plant DC gain (output per unit input, dimensionless here)" },
      { name: "steps", desc: "Number of simulation steps (dimensionless)" },
      { name: "y0", desc: "Initial plant output y0 (plant output units)" },
      { name: "u_min", desc: "Lower actuator saturation limit u_min (controller output units)" },
      { name: "u_max", desc: "Upper actuator saturation limit u_max (controller output units)" }
    ],
    outputs: [
      "Oscilloscope traces of setpoint, plant output y and control effort u over time",
      "Metrics: settling behaviour, overshoot and saturation time from the Phi/Metrics view",
      "Physics Verification checks and generated C-style PID code in the Symbolic view"
    ],
    equations: [
      "e(t) = setpoint - y(t)",
      "u(t) = kp*e(t) + ki*integral(e dt) + kd*de/dt,  clamped to [u_min, u_max]",
      "tau * dy/dt + y = gain * u  (first-order plant)"
    ],
    tryThis: "Set ki=0, then raise it slowly: watch steady-state error vanish but overshoot and windup appear."
  },
  tr: {
    tagline: "Ayrık PID döngüsünü doygunluklu tesiste çalıştırır; gömülü yazılım gibidir.",
    overview: "PID denetleyici, EEF 110E ve ELK 101E gömülü laboratuvarlarının temelidir: proses çıkışını her dt örnekleme periyodunda hedef değere sürer. Bu sandbox döngüyü adım adım, aktüatör sınırları u_min/u_max dahil simüle eder; böylece öğrenciler gerçek donanıma dokunmadan aşımı, integral şişmesini ve türev tekmesini görür.",
    inputs: [
      { name: "kp", desc: "Oransal kazanç Kp (boyutsuz) — anlık hataya tepki verir" },
      { name: "ki", desc: "İntegral kazancı Ki (1/s) — birikmiş hataya tepki verir" },
      { name: "kd", desc: "Türev kazancı Kd (s) — hata değişim hızına tepki verir" },
      { name: "dt", desc: "Ayrık denetleyici döngüsünün örnekleme periyodu dt (s)" },
      { name: "setpoint", desc: "Döngünün ulaşması gereken hedef çıktı (tesis çıkış birimi)" },
      { name: "tau", desc: "Birinci derece prosesin zaman sabiti tau (s)" },
      { name: "gain", desc: "Tesis DC kazancı (birim girdi başına çıkış, burada boyutsuz)" },
      { name: "steps", desc: "Simülasyon adım sayısı (boyutsuz)" },
      { name: "y0", desc: "Başlangıç tesis çıkışı y0 (tesis çıkış birimi)" },
      { name: "u_min", desc: "Alt aktüatör doygunluk sınırı u_min (denetleyici çıkış birimi)" },
      { name: "u_max", desc: "Üst aktüatör doygunluk sınırı u_max (denetleyici çıkış birimi)" }
    ],
    outputs: [
      "Zaman içinde hedef, tesis çıkışı y ve kontrol eforu u Osiloskop izleri",
      "Metrikler: oturma davranışı, aşım ve doygunluk süresi (Phi/Metrik görünümü)",
      "Fizik Doğrulama kontrolleri ve Sembolik görünümde üretilen C tarzı PID kodu"
    ],
    equations: [
      "e(t) = setpoint - y(t)",
      "u(t) = kp*e(t) + ki*integral(e dt) + kd*de/dt,  [u_min, u_max] aralığına sıkıştırılır",
      "tau * dy/dt + y = gain * u  (birinci derece tesis)"
    ],
    tryThis: "ki=0 yapın, sonra yavaşça artırın: kalıcı hata kaybolurken aşım ve şişmenin belirdiğini izleyin."
  }
},

"/api/ab/digital/fsm": {
  en: {
    tagline: "Minimizes Boolean functions with Quine-McCluskey and synthesizes FSMs.",
    overview: "EEF 205E digital design asks two questions: the simplest gate expression for a truth table, and the state machine for a sequential behaviour. This module solves both — prime-implicant minimization in sum-of-products form, and a Moore/Mealy transition structure — bridging hand-drawn Karnaugh maps to exhaustive algorithmic logic design.",
    inputs: [
      { name: "num_vars", desc: "Number of Boolean input variables (dimensionless, e.g. 3 means A,B,C)" },
      { name: "minterms", desc: "Minterm indices where F=1 (dimensionless integers 0..2^num_vars-1)" },
      { name: "dont_cares", desc: "Don't-care minterm indices usable as either 0 or 1 (dimensionless)" },
      { name: "fsm", desc: "Finite-state machine object: type (moore/mealy), states with outputs, transitions" }
    ],
    outputs: [
      "Minimized sum-of-products expression and prime implicants in the Symbolic view",
      "Truth-table / Karnaugh coverage and essential prime implicants",
      "FSM state list, Moore/Mealy outputs and transition table with Physics Verification checks"
    ],
    equations: [
      "F(A,B,C) = sum m(minterms) + sum d(dont_cares)  (canonical form before minimization)",
      "F_min = OR of selected prime implicants (Quine-McCluskey minimal cover)",
      "next_state = delta(current_state, input);  Moore: y = lambda(state), Mealy: y = lambda(state, input)"
    ],
    tryThis: "Add minterm 1 (a don't-care) to minterms: the minimized expression should shrink or stay the same."
  },
  tr: {
    tagline: "Boolean fonksiyonları Quine-McCluskey ile sadeleştirir ve durum makineleri sentezler.",
    overview: "EEF 205E sayısal tasarım iki soru sorar: bir doğruluk tablosu için en basit kapı ifadesi ve sıralı davranış için durum makinesi. Bu modül ikisini de çözer — çarpımlar toplamı biçiminde asal implikant sadeleştirmesi ve Moore/Mealy geçiş yapısı — elle çizilen Karnaugh haritalarından eksiksiz algoritmik mantık tasarımına köprü kurar.",
    inputs: [
      { name: "num_vars", desc: "Boolean giriş değişkeni sayısı (boyutsuz, örn. 3 demek A,B,C)" },
      { name: "minterms", desc: "F=1 olan minterm indeksleri (boyutsuz tam sayılar, 0..2^num_vars-1)" },
      { name: "dont_cares", desc: "0 veya 1 olarak kullanılabilen önemsiz (don't-care) minterm indeksleri (boyutsuz)" },
      { name: "fsm", desc: "Sonlu durum makinesi nesnesi: type (moore/mealy), çıkışlı durumlar, geçişler" }
    ],
    outputs: [
      "Sembolik görünümde sadeleştirilmiş çarpımlar toplamı ifadesi ve asal implikantlar",
      "Doğruluk tablosu / Karnaugh kapsama ve esas asal implikantlar",
      "Durum listesi, Moore/Mealy çıkışları ve Fizik Doğrulama kontrollü geçiş tablosu"
    ],
    equations: [
      "F(A,B,C) = sum m(minterms) + sum d(dont_cares)  (sadeleştirme öncesi kanonik form)",
      "F_min = seçilen asal implikantların OR'u (Quine-McCluskey minimal kapsama)",
      "next_state = delta(current_state, input);  Moore: y = lambda(state), Mealy: y = lambda(state, input)"
    ],
    tryThis: "Bir don't-care olan 1 numaralı mintermi minterms'e ekleyin: sade ifade küçülmeli ya da aynı kalmalıdır."
  }
},

"/api/ab/symbolic/state-space": {
  en: {
    tagline: "Simulates dx/dt = Ax + Bu and reports eigenvalues and the transfer function.",
    overview: "State-space form unifies every linear system in MAT 103E/104E linear algebra and EEF 281E/EEF 210E control: states x evolve under A and B, outputs read out through C and D. This page integrates the response from x0, exposes the poles as eigenvalues of A, and writes G(s) symbolically, so matrix theory and time-domain behaviour become one picture.",
    inputs: [
      { name: "A", desc: "State matrix A (system dynamics; entries in 1/s)" },
      { name: "B", desc: "Input matrix B mapping u into states (state units per input unit per s)" },
      { name: "C", desc: "Output matrix C mapping states to outputs y" },
      { name: "D", desc: "Direct feedthrough matrix D from u to y (often zero)" },
      { name: "x0", desc: "Initial state vector x0 (state units)" },
      { name: "u", desc: "Constant input u applied over the run (input units)" },
      { name: "t_end", desc: "Simulation horizon t_end (s)" },
      { name: "n_points", desc: "Number of time samples returned (dimensionless)" }
    ],
    outputs: [
      "Oscilloscope traces of each state and output y(t) from x0 under u",
      "Eigenvalues/poles of A with stability judgement in Metrics and Physics Verification",
      "Symbolic transfer function G(s) = C(sI-A)^-1 B + D in the Symbolic view"
    ],
    equations: [
      "dx/dt = A*x + B*u",
      "y(t) = C*x + D*u",
      "G(s) = C*(sI - A)^-1*B + D",
      "Poles: det(sI - A) = 0  (eigenvalues of A); stable iff all Re(pole) < 0"
    ],
    tryThis: "Change A[1][0] from -2 to +2: one eigenvalue crosses into the right half-plane and the response blows up."
  },
  tr: {
    tagline: "dx/dt = Ax + Bu sistemini benzetir; özdeğerleri ve transfer fonksiyonunu raporlar.",
    overview: "Durum-uzayı formu, MAT 103E/104E lineer cebirinde ve EEF 281E/EEF 210E kontrolünde her doğrusal sistemi birleştirir: durumlar x, A ve B ile evrilir; çıktılar C ve D üzerinden okunur. Bu sayfa yanıtı x0'dan integre eder, kutupları A'nın özdeğerleri olarak gösterir ve G(s)'i sembolik yazar; matris teorisi ile zaman davranışı tek resim olur.",
    inputs: [
      { name: "A", desc: "Durum matrisi A (sistem dinamiği; girdiler 1/s biriminde)" },
      { name: "B", desc: "u'yu durumlara eşleyen giriş matrisi B (durum birimi / giriş birimi / s)" },
      { name: "C", desc: "Durumları y çıkışına eşleyen çıkış matrisi C" },
      { name: "D", desc: "u'dan y'ye doğrudan geçirme matrisi D (genellikle sıfır)" },
      { name: "x0", desc: "Başlangıç durum vektörü x0 (durum birimleri)" },
      { name: "u", desc: "Çalışmada uygulanan sabit giriş u (giriş birimleri)" },
      { name: "t_end", desc: "Simülasyon ufku t_end (s)" },
      { name: "n_points", desc: "Döndürülen zaman örnek sayısı (boyutsuz)" }
    ],
    outputs: [
      "x0'dan u altında her durum ve y(t) çıkışı için Osiloskop izleri",
      "A özdeğerleri/kutupları ve kararlılık yorumu (Metrikler ve Fizik Doğrulama)",
      "Sembolik görünümde G(s) = C(sI-A)^-1 B + D transfer fonksiyonu"
    ],
    equations: [
      "dx/dt = A*x + B*u",
      "y(t) = C*x + D*u",
      "G(s) = C*(sI - A)^-1*B + D",
      "Kutuplar: det(sI - A) = 0  (A özdeğerleri); tüm Re(kutup) < 0 ise kararlı"
    ],
    tryThis: "A[1][0] değerini -2'den +2'ye değiştirin: bir özdeğer sağ yarı düzleme geçer ve yanıt patlar."
  }
},

"/api/ab/stats/monte-carlo": {
  en: {
    tagline: "Draws tolerance-spread component values thousands of times and fits Weibull reliability.",
    overview: "Real resistors are never exactly 1 kΩ: EEF 271E asks what a circuit does when every part varies within its tolerance band, and how long a population survives failures. This module Monte-Carlo samples the R1/R2 divider (or R-C product) for a yield distribution, and fits a Weibull law for component lifetime reliability.",
    inputs: [
      { name: "R1", desc: "Upper divider resistor nominal value (ohm)" },
      { name: "R2", desc: "Lower divider resistor nominal value (ohm)" },
      { name: "Vin", desc: "Divider input voltage (V)" },
      { name: "tolerance_pct", desc: "Component tolerance in percent (%, uniform spread around nominal)" },
      { name: "n_runs", desc: "Number of Monte-Carlo trials (dimensionless)" },
      { name: "seed", desc: "Random seed for reproducible sampling (dimensionless integer)" },
      { name: "beta", desc: "Weibull shape parameter beta (dimensionless; >1 wear-out, =1 random failures)" },
      { name: "eta", desc: "Weibull characteristic life eta (hours, h)" }
    ],
    outputs: [
      "Histogram-like distribution of Vout (or R*C) across n_runs trials in Metrics/Oscilloscope",
      "Mean, sigma and percentiles showing tolerance-driven yield spread",
      "Weibull reliability R(t) and failure density from beta/eta, with Physics Verification checks"
    ],
    equations: [
      "Vout = Vin * R2 / (R1 + R2)  (resistive divider, sampled R1/R2 within tolerance_pct)",
      "R(t) = exp( -(t/eta)^beta )  (Weibull survival/reliability)",
      "f(t) = (beta/eta) * (t/eta)^(beta-1) * exp( -(t/eta)^beta )  (failure density)",
      "mean = average of samples;  sigma = sqrt(mean of squared deviations)"
    ],
    tryThis: "Raise tolerance_pct from 5 to 20: sigma grows roughly proportionally while the mean barely moves."
  },
  tr: {
    tagline: "Toleransla dağılan bileşen değerlerini binlerce kez çizer ve Weibull güvenilirliği fit eder.",
    overview: "Gerçek dirençler asla tam 1 kΩ değildir: EEF 271E, her parça tolerans bandı içinde değişirken devrenin ne yaptığını ve bir popülasyonun arızalara ne kadar dayandığını sorar. Bu modül R1/R2 bölücüsünü (veya R*C çarpımını) verim dağılımı için Monte-Carlo ile örnekler ve bileşen ömrü güvenilirliği için Weibull yasası fit eder.",
    inputs: [
      { name: "R1", desc: "Üst bölücü direncinin nominal değeri (ohm)" },
      { name: "R2", desc: "Alt bölücü direncinin nominal değeri (ohm)" },
      { name: "Vin", desc: "Bölücü giriş gerilimi (V)" },
      { name: "tolerance_pct", desc: "Bileşen toleransı, yüzde (%, nominal çevresinde düzgün dağılım)" },
      { name: "n_runs", desc: "Monte-Carlo deneme sayısı (boyutsuz)" },
      { name: "seed", desc: "Tekrarlanabilir örnekleme için rastgele tohum (boyutsuz tam sayı)" },
      { name: "beta", desc: "Weibull şekil parametresi beta (boyutsuz; >1 aşınma, =1 rastgele arıza)" },
      { name: "eta", desc: "Weibull karakteristik ömrü eta (saat, h)" }
    ],
    outputs: [
      "n_runs denemede Vout (veya R*C) dağılımı; Metrikler/Osiloskop görünümünde histograma benzer",
      "Tolerans kaynaklı verim yayılımını gösteren ortalama, sigma ve yüzdelikler",
      "beta/eta'dan Weibull güvenilirliği R(t) ve arıza yoğunluğu; Fizik Doğrulama kontrolleriyle"
    ],
    equations: [
      "Vout = Vin * R2 / (R1 + R2)  (direnç bölücü; R1/R2, tolerance_pct içinde örneklenir)",
      "R(t) = exp( -(t/eta)^beta )  (Weibull sağkalım/güvenilirlik)",
      "f(t) = (beta/eta) * (t/eta)^(beta-1) * exp( -(t/eta)^beta )  (arıza yoğunluğu)",
      "ortalama = örneklerin ortalaması;  sigma = sapmaların kareleri ortalamasının karekökü"
    ],
    tryThis: "tolerance_pct değerini 5'ten 20'ye çıkarın: sigma kabaca orantılı büyürken ortalama neredeyse kıpırdamaz."
  }
},

"/api/ab/circuit/mna": {
  en: {
    tagline: "Solves any R/L/C circuit by Modified Nodal Analysis in DC, AC or transient mode.",
    overview: "EEF 211E, EEF 232E and EEF 221E circuits all reduce to one linear system: node voltages linked by KCL, plus branch equations for voltage sources. This solver assembles that MNA matrix from a CircuitGraph (components with nodes and SI values) and solves DC operating point, AC phasors at freq_hz, or a time transient — the engine behind every workbench circuit page.",
    inputs: [
      { name: "circuit", desc: "CircuitGraph: components (id, kind R/L/C/VAC/VDC..., nodes, SI value, params), ground_node" },
      { name: "mode", desc: "Analysis mode: 'dc', 'ac' (phasor at freq_hz) or 'transient'" },
      { name: "freq_hz", desc: "AC frequency (Hz) for phasor/VAC evaluation" },
      { name: "t_end", desc: "Transient end time (s)" },
      { name: "dt", desc: "Transient time step (s)" },
      { name: "thevenin_nodes", desc: "Two node names whose port is reduced to Vth/Rth, e.g. ['out','0']" }
    ],
    outputs: [
      "Node voltages and branch currents; Oscilloscope traces in transient mode, phasor magnitudes in AC",
      "Thevenin equivalent (Vth, Rth/Zth) seen from thevenin_nodes in Metrics",
      "Symbolic MNA equations and Physics Verification (KCL/power-balance) checks"
    ],
    equations: [
      "G * v = i  (MNA: conductance matrix times node voltages equals source currents)",
      "Y(jw) = G + jw*C + 1/(j*w*L)  (AC admittance stamp per element, w = 2*pi*freq_hz)",
      "Vth = open-circuit port voltage;  Rth = port resistance with independent sources zeroed"
    ],
    tryThis: "Switch mode from ac to transient at the same 50 Hz source: compare phasor amplitude with the time waveform peak."
  },
  tr: {
    tagline: "Her R/L/C devresini Değiştirilmiş Düğüm Analizi (MNA) ile DC, AC veya geçici modda çözer.",
    overview: "EEF 211E, EEF 232E ve EEF 221E devrelerinin tamamı tek bir lineer sisteme iner: KCL ile bağlı düğüm gerilimleri artı gerilim kaynakları için dal denklemleri. Bu çözücü, bir CircuitGraph'tan (düğümlü bileşenler ve SI değerler) MNA matrisini kurar; DC çalışma noktası, freq_hz'de AC fazörleri veya zaman geçici yanıtını çözer — her devre sayfasının arkasındaki motor budur.",
    inputs: [
      { name: "circuit", desc: "CircuitGraph: bileşenler (id, kind R/L/C/VAC/VDC..., nodes, SI değer, params), ground_node" },
      { name: "mode", desc: "Analiz modu: 'dc', 'ac' (freq_hz'de fazör) veya 'transient'" },
      { name: "freq_hz", desc: "Fazör/VAC değerlendirmesi için AC frekansı (Hz)" },
      { name: "t_end", desc: "Geçici yanıtın bitiş süresi (s)" },
      { name: "dt", desc: "Geçici adım süresi (s)" },
      { name: "thevenin_nodes", desc: "Portu Vth/Rth'a indirgenecek iki düğüm adı, örn. ['out','0']" }
    ],
    outputs: [
      "Düğüm gerilimleri ve dal akımları; geçicide Osiloskop izleri, AC'de fazör büyüklükleri",
      "thevenin_nodes'tan görülen Thevenin eşdeğeri (Vth, Rth/Zth), Metrikler görünümünde",
      "Sembolik MNA denklemleri ve Fizik Doğrulama (KCL/güç dengesi) kontrolleri"
    ],
    equations: [
      "G * v = i  (MNA: iletkenlik matrisi çarpı düğüm gerilimleri = kaynak akımları)",
      "Y(jw) = G + jw*C + 1/(j*w*L)  (eleman başına AC admitans damgası, w = 2*pi*freq_hz)",
      "Vth = açık devre port gerilimi;  Rth = bağımsız kaynaklar sıfırlanınca port direnci"
    ],
    tryThis: "Aynı 50 Hz kaynakla modu ac'den transient'a çevirin: fazör genliğini zaman dalga boyundaki tepeyle karşılaştırın."
  }
},

"/api/ab/circuit/ltspice-import": {
  en: {
    tagline: "Parses an LTspice .asc schematic text into VoltCore components and directives.",
    overview: "EEF 211E/232E students already draw circuits in LTspice; retyping them wastes lab time and invites errors. This importer reads the raw .asc text (SYMBOL/SYMATTR/TEXT records), extracts components with SI values (10, 1k, 100u...) and SPICE directives like .tran, so a classroom schematic becomes a verifiable VoltCore circuit graph in one paste.",
    inputs: [
      { name: "ltspice_asc", desc: "Full LTspice .asc schematic text (primary field; Version/SHEET/SYMBOL records)" },
      { name: "text", desc: "Alias of ltspice_asc: same .asc text sent under the 'text' key" },
      { name: "asc", desc: "Alias of ltspice_asc: same .asc text sent under the 'asc' key" }
    ],
    outputs: [
      "Parsed component list (kinds and SI values) as an Oscilloscope-style component_values trace",
      "Extracted SPICE directives (.tran, netlist TEXT lines) in the Symbolic view",
      "Metrics: n_components and directive count, with a Physics Verification parser check"
    ],
    equations: [
      "SYMBOL res ... + SYMATTR Value 1k  ->  R component, value = 1000 ohm",
      "TEXT ... !R1 in out 1k  ->  R1 between nodes in-out, 1000 ohm (suffixes k/M/u/n/p scale to SI)"
    ],
    tryThis: "Change one SYMATTR Value from 1k to 2k2 and re-run: the component_values trace and count update instantly."
  },
  tr: {
    tagline: "LTspice .asc şema metnini VoltCore bileşenlerine ve yönergelerine ayrıştırır.",
    overview: "EEF 211E/232E öğrencileri devreleri zaten LTspice'ta çizer; yeniden yazmak laboratuvar zamanını boşa harcar ve hata davet eder. Bu içe aktarıcı ham .asc metnini (SYMBOL/SYMATTR/TEXT kayıtları) okur, bileşenleri SI değerleriyle (10, 1k, 100u...) ve .tran gibi SPICE yönergeleriyle çıkarır; böylece sınıf şeması tek yapıştırmayla doğrulanabilir bir VoltCore devre grafına dönüşür.",
    inputs: [
      { name: "ltspice_asc", desc: "Tam LTspice .asc şema metni (birincil alan; Version/SHEET/SYMBOL kayıtları)" },
      { name: "text", desc: "ltspice_asc takma adı: aynı .asc metni 'text' anahtarıyla gönderilir" },
      { name: "asc", desc: "ltspice_asc takma adı: aynı .asc metni 'asc' anahtarıyla gönderilir" }
    ],
    outputs: [
      "Ayrıştırılmış bileşen listesi (türler ve SI değerler); Osiloskop tarzı component_values izi",
      "Çıkarılan SPICE yönergeleri (.tran, netlist TEXT satırları), Sembolik görünümde",
      "Metrikler: bileşen sayısı ve yönerge sayısı; Fizik Doğrulama ayrıştırıcı kontrolüyle"
    ],
    equations: [
      "SYMBOL res ... + SYMATTR Value 1k  ->  R bileşeni, değer = 1000 ohm",
      "TEXT ... !R1 in out 1k  ->  in-out düğümleri arası R1, 1000 ohm (k/M/u/n/p ekleri SI'a ölçeklenir)"
    ],
    tryThis: "Bir SYMATTR Value değerini 1k'dan 2k2'ye değiştirip yeniden çalıştırın: iz ve sayı anında güncellenir."
  }
},

"/api/ab/electronics/analog": {
  en: {
    tagline: "Computes DC bias points and small-signal gains for BJT, MOSFET, diode and op-amp.",
    overview: "EEF 262E analog design begins at the Q-point: bias currents and voltages decide saturation, cutoff and distortion before any amplifier gain makes sense. This page solves the selected device (bjt/mosfet/diode/opamp) from its bias network, then derives gm, ro and voltage gain, connecting hand calculations to load-line intuition.",
    inputs: [
      { name: "device", desc: "Device under test: 'bjt', 'mosfet', 'diode' or 'opamp'" },
      { name: "Vcc", desc: "BJT/op-amp supply rail (V); use Vdd for MOSFET stages" },
      { name: "Rb", desc: "Base bias resistor Rb (ohm); Rb1/Rb2 form a divider variant" },
      { name: "Rc", desc: "Collector resistor Rc (ohm) for the BJT stage" },
      { name: "Re", desc: "Emitter resistor Re (ohm); sets emitter degeneration and stability" },
      { name: "beta", desc: "BJT current gain beta (dimensionless)" },
      { name: "Vbe", desc: "Base-emitter voltage at bias, approx. 0.7 V for silicon (V)" },
      { name: "VA", desc: "Early voltage VA (V); gives finite output resistance ro = VA/Ic" }
    ],
    outputs: [
      "Bias currents/voltages (Ib, Ic, Vce or Id, Vgs, Vds) and operating-region judgement",
      "Small-signal gm, ro and voltage gain in Metrics",
      "Symbolic device equations and Physics Verification (KCL at nodes, saturation margins)"
    ],
    equations: [
      "BJT: Vc = Vcc - Ic*Rc;  Ic = beta*Ib;  gm = Ic/VT (VT ~ 25 mV at room temperature)",
      "BJT gain: Av ~ -gm * (Rc || ro),  ro = VA/Ic  (intrinsic emitter degeneration via Re reduces gain)",
      "MOSFET (saturation): Id = (kn/2) * (Vgs - Vth)^2 * (1 + Vds/VA);  gm = kn*(Vgs - Vth)"
    ],
    tryThis: "Double Rc: Ic falls, Vce rises toward Vcc — watch the stage leave saturation into the active region."
  },
  tr: {
    tagline: "BJT, MOSFET, diyot ve op-amp için DC çalışma noktası ve küçük sinyal kazançlarını hesaplar.",
    overview: "EEF 262E analog tasarım Q noktasından başlar: bias akım ve gerilimleri, herhangi bir kazanç anlamlı olmadan önce doygunluğu, kesimi ve bozulmayı belirler. Bu sayfa seçili bileşeni (bjt/mosfet/diode/opamp) bias devresinden çözer, sonra gm, ro ve gerilim kazancını türetir; el hesaplarını yük-doğrusu sezgisiyle buluşturur.",
    inputs: [
      { name: "device", desc: "Test edilen bileşen: 'bjt', 'mosfet', 'diode' veya 'opamp'" },
      { name: "Vcc", desc: "BJT/op-amp besleme rayı (V); MOSFET katlarında Vdd kullanılır" },
      { name: "Rb", desc: "Beyz bias direnci Rb (ohm); Rb1/Rb2 bir bölücü varyantıdır" },
      { name: "Rc", desc: "BJT katında kolektör direnci Rc (ohm)" },
      { name: "Re", desc: "Emitör direnci Re (ohm); emitör dejenerasyonu ve kararlılığı belirler" },
      { name: "beta", desc: "BJT akım kazancı beta (boyutsuz)" },
      { name: "Vbe", desc: "Bias'ta baz-emitör gerilimi, silikonda yaklaşık 0.7 V (V)" },
      { name: "VA", desc: "Early gerilimi VA (V); sonlu çıkış direncini verir: ro = VA/Ic" }
    ],
    outputs: [
      "Bias akım/gerilimleri (Ib, Ic, Vce veya Id, Vgs, Vds) ve çalışma bölgesi yorumu",
      "Metrikler görünümünde küçük sinyal gm, ro ve gerilim kazancı",
      "Sembolik bileşen denklemleri ve Fizik Doğrulama (düğümlerde KCL, doygunluk payları)"
    ],
    equations: [
      "BJT: Vc = Vcc - Ic*Rc;  Ic = beta*Ib;  gm = Ic/VT (VT oda sıcaklığında ~25 mV)",
      "BJT kazancı: Av ~ -gm * (Rc || ro),  ro = VA/Ic  (Re ile iç dejenerasyon kazancı azaltır)",
      "MOSFET (doygunluk): Id = (kn/2) * (Vgs - Vth)^2 * (1 + Vds/VA);  gm = kn*(Vgs - Vth)"
    ],
    tryThis: "Rc'yi iki katına çıkarın: Ic düşer, Vce Vcc'ye yükselir — katın doygunluktan aktif bölgeye geçtiğini izleyin."
  }
},

"/api/ab/dsp/pole-zero": {
  en: {
    tagline: "Plots poles/zeros, frequency response and FIR filtering for a discrete-time system.",
    overview: "EEF 206E discrete systems live on the unit circle: pole radius sets resonance and decay, angle sets oscillation frequency. This page forms H(z) from zeros/poles/gain, evaluates magnitude/phase versus frequency, and filters a sample signal both ways (IIR via poles, FIR via fir_taps) so stability and selectivity stop being abstract.",
    inputs: [
      { name: "zeros", desc: "Zeros as [real, imag] pairs in the z-plane (dimensionless)" },
      { name: "poles", desc: "Poles as [real, imag] pairs; |pole| < 1 means stable (dimensionless)" },
      { name: "gain", desc: "Overall gain factor of H(z) (dimensionless)" },
      { name: "fs_hz", desc: "Sampling frequency fs (Hz); Nyquist is fs/2" },
      { name: "signal", desc: "Input sample sequence x[n] applied to the IIR/FIR filter (dimensionless)" },
      { name: "fir_taps", desc: "FIR impulse-response taps h[k] (dimensionless); output is their convolution with x[n]" }
    ],
    outputs: [
      "Pole-zero plot on the unit circle and magnitude/phase response vs frequency (Oscilloscope)",
      "Filtered output samples for the IIR system and for the FIR taps side by side",
      "Stability verdict (|pole| vs 1) and gain at DC/Nyquist in Metrics/Physics Verification"
    ],
    equations: [
      "H(z) = gain * prod(z - zero_k) / prod(z - pole_k)",
      "|H(e^jw)| from poles/zeros on z = e^jw;  stable iff every |pole| < 1",
      "FIR: y[n] = sum_k h[k] * x[n-k];  IIR: y[n] = sum b_k x[n-k] - sum a_k y[n-k]"
    ],
    tryThis: "Drag a pole outward past |z|=1: the filtered signal explodes instead of decaying, proving instability."
  },
  tr: {
    tagline: "Ayrık zamanlı sistem için kutup/sıfırları, frekans yanıtını ve FIR filtrelemeyi gösterir.",
    overview: "EEF 206E ayrık sistemleri birim çember üzerinde yaşar: kutup yarıçapı rezonans ve sönümü, açı salınım frekansını belirler. Bu sayfa H(z)'yi sıfır/kutup/kazançtan kurar, büyüklük/fazı frekansa göre değerlendirir ve bir örnek sinyalini iki yoldan filtreler (kutuplarla IIR, fir_taps ile FIR); böylece kararlılık ve seçicilik soyut olmaktan çıkar.",
    inputs: [
      { name: "zeros", desc: "z düzleminde [gerçek, sanal] çiftleri olarak sıfırlar (boyutsuz)" },
      { name: "poles", desc: "[gerçek, sanal] çiftleri olarak kutuplar; |kutup| < 1 kararlı demektir (boyutsuz)" },
      { name: "gain", desc: "H(z) genel kazanç çarpanı (boyutsuz)" },
      { name: "fs_hz", desc: "Örnekleme frekansı fs (Hz); Nyquist fs/2'dir" },
      { name: "signal", desc: "IIR/FIR filtreye uygulanan giriş örnek dizisi x[n] (boyutsuz)" },
      { name: "fir_taps", desc: "FIR impuls yanıtı katsayıları h[k] (boyutsuz); çıkış bunların x[n] ile konvolüsyonudur" }
    ],
    outputs: [
      "Birim çember üzerinde kutup-sıfır grafiği ve frekansa karşı büyüklük/faz yanıtı (Osiloskop)",
      "IIR sistemi ve FIR katsayıları için filtrelenmiş çıkış örnekleri yan yana",
      "Kararlılık yargısı (|kutup| ve 1'e karşı) ve DC/Nyquist kazancı (Metrikler/Fizik Doğrulama)"
    ],
    equations: [
      "H(z) = gain * prod(z - zero_k) / prod(z - pole_k)",
      "|H(e^jw)|, z = e^jw üzerinde kutup/sıfırlardan;  her |kutup| < 1 ise kararlı",
      "FIR: y[n] = sum_k h[k] * x[n-k];  IIR: y[n] = sum b_k x[n-k] - sum a_k y[n-k]"
    ],
    tryThis: "Bir kutbu |z|=1 dışına çekin: filtrelenmiş sinyal sönmek yerine patlar — kararsızlığı kanıtlar."
  }
},

"/api/ab/em/field-2d": {
  en: {
    tagline: "Solves Laplace's equation for a 2D potential heatmap with E-field streamlines.",
    overview: "Between charged boundaries, EEF 212E electrostatics obeys Laplace's equation: potential has no local maxima inside and field lines run downhill. This solver relaxes that PDE on an nx-by-ny grid for parallel-plate or coaxial geometry, draws the potential heatmap plus E-field direction, and checks boundary conditions — fields you can see, not just formulas.",
    inputs: [
      { name: "geometry", desc: "Boundary setup: 'parallel_plate' or 'coaxial' (dimensionless selector)" },
      { name: "nx", desc: "Grid points along x (dimensionless count)" },
      { name: "ny", desc: "Grid points along y (dimensionless count)" },
      { name: "lx", desc: "Domain width along x (m)" },
      { name: "ly", desc: "Domain height along y (m)" },
      { name: "v_top", desc: "Top boundary potential (V)" },
      { name: "v_bottom", desc: "Bottom boundary potential (V)" },
      { name: "eps_r", desc: "Relative permittivity of the medium (dimensionless, >= 1)" }
    ],
    outputs: [
      "Potential heatmap V(x,y) over the whole grid (Heatmap view)",
      "Electric field E = -grad(V) magnitude/direction and equipotential contours",
      "Boundary-condition and Laplace-residual checks in Physics Verification/Metrics"
    ],
    equations: [
      "Laplacian(V) = d2V/dx2 + d2V/dy2 = 0  (source-free region)",
      "Discrete: V[i,j] = (V[i+1,j] + V[i-1,j] + V[i,j+1] + V[i,j-1]) / 4  (relaxation average)",
      "E = -grad(V);  parallel plate: |E| ~ (v_top - v_bottom) / ly"
    ],
    tryThis: "Set v_top = v_bottom: the field collapses to zero everywhere except boundary effects — then raise v_top."
  },
  tr: {
    tagline: "Laplace denklemini 2B potansiyel ısı haritası ve E-alan çizgileriyle çözer.",
    overview: "Yüklü sınırlar arasında EEF 212E elektrostatiği Laplace denklemine uyar: potansiyelin içeride yerel maksimumu yoktur ve alan çizgileri yokuş aşağı akar. Bu çözücü bu PDE'yi paralel plaka veya koaksiyel geometri için nx-by-ny ızgarada gevşetir (relaxation), potansiyel ısı haritasını ve E-alan yönünü çizer ve sınır koşullarını doğrular — formüller değil, görülebilir alanlar.",
    inputs: [
      { name: "geometry", desc: "Sınır kurulumu: 'parallel_plate' veya 'coaxial' (boyutsuz seçici)" },
      { name: "nx", desc: "x boyunca ızgara nokta sayısı (boyutsuz)" },
      { name: "ny", desc: "y boyunca ızgara nokta sayısı (boyutsuz)" },
      { name: "lx", desc: "x boyunca alan genişliği (m)" },
      { name: "ly", desc: "y boyunca alan yüksekliği (m)" },
      { name: "v_top", desc: "Üst sınır potansiyeli (V)" },
      { name: "v_bottom", desc: "Alt sınır potansiyeli (V)" },
      { name: "eps_r", desc: "Ortamın bağıl geçirgenliği (boyutsuz, >= 1)" }
    ],
    outputs: [
      "Tüm ızgara üzerinde potansiyel ısı haritası V(x,y) (Isı Haritası görünümü)",
      "E = -grad(V) elektrik alanı büyüklüğü/yönü ve eşpotansiyel eğrileri",
      "Fizik Doğrulama/Metrik görünümünde sınır koşulu ve Laplace artığı kontrolleri"
    ],
    equations: [
      "Laplacian(V) = d2V/dx2 + d2V/dy2 = 0  (kaynak içermeyen bölge)",
      "Ayrık: V[i,j] = (V[i+1,j] + V[i-1,j] + V[i,j+1] + V[i,j-1]) / 4  (gevşetme ortalaması)",
      "E = -grad(V);  paralel plaka: |E| ~ (v_top - v_bottom) / ly"
    ],
    tryThis: "v_top = v_bottom yapın: alan sınır etkileri dışında her yerde sıfıra çöker — sonra v_top'u artırın."
  }
}

});

/* ---- Concept guide: "About VoltCore & Concept / Konsept Hakkında Daha Fazla Bilgi" ---- */
window.VOLTCORE_CONCEPT_GUIDE = {
  en: {
    title: "What is VoltCore Workbench?",
    subtitle: "A contract-first, offline-capable simulation and lab-verification workbench for the full ITU Electrical Engineering (ELKE_LS) curriculum.",
    summary: "VoltCore is a zero-dependency, offline-capable Electrical Engineering simulation and lab-verification workbench spanning the entire 4-year ITU ELKE_LS curriculum, from first-year physics labs to capstone co-simulation. Every module shares one contract — inputs in SI units, traces, symbolic equations and physics checks — so a circuit, a field map and a power-grid study feel like pages of one notebook.",
    pillars: [
      { title: "Unified Engineering Graph", desc: "Every module renders the same object — a Unified Graph of nodes, components, traces and metrics — so skills transfer between a PID loop, an MNA circuit and a Laplace field map instead of relearning a new tool per course." },
      { title: "Physics-First Verification Gate", desc: "No result ships unchecked: KCL/power balance, stability margins, boundary conditions and units are verified against first principles on every run, and failures surface as explicit Physics Verification warnings." },
      { title: "End-to-End Co-Simulation", desc: "Converters, machines, controllers and grids chain into one session — drive a motor from an inverter, feed its load flow, and export the whole workspace as a reproducible .vcore.json file." },
      { title: "Offline & Dual-Mode Execution", desc: "The workbench is vanilla ES2022 with zero dependencies: it runs from disk or GitHub Pages with verified pre-computed snapshots, or against the live local FastAPI backend for custom parameters and WebSocket scope streaming." }
    ],
    layers: [
      { code: "A", name: "Foundations & Lab Basics", courses: "FIZ 101E–102E, KIM 101E, EEF 110E, EEF 205E", desc: "Measurement uncertainty, embedded PID, digital logic/FSM and the habits of a defensible lab notebook." },
      { code: "B", name: "Core Circuits, Signals & Fields", courses: "MAT 103E–104E, EEF 206E, 211E, 212E, 262E, 271E", desc: "State-space algebra, MNA circuits, DSP pole-zero analysis, analog bias, 2D Laplace fields and Monte-Carlo reliability." },
      { code: "C", name: "Power Electronics, Control, Machines & Lighting", courses: "ELK 307E, 331E, 342E, 343E, 356E, KON 313E", desc: "Converters, control studio, electrical machines and photometric lighting design in one co-simulation chain." },
      { code: "D", name: "High Voltage, Power Grid & Protection", courses: "ELK 312E, 322E, 405E, 406E, 420E, 421E", desc: "Dielectrics and impulses, transmission load flow, economic dispatch and distribution protection." },
      { code: "E", name: "Capstone Co-Simulation, Lab QA & Electives", courses: "ELK 415E, 428E, 488E, 495, 4901E–4902E", desc: "Drive-to-grid co-simulation, lab verify-and-report against CSV data, and elective protection/EV/power-quality studies." }
    ],
    workflow: [
      "1. Choose a module from the left Curriculum sidebar (or click Co-Simulation Demo).",
      "2. Read the top brief or click '?' to understand the physics, inputs, and equations.",
      "3. Inspect the interactive Unified Graph and tweak parameters in the right Inspector.",
      "4. Click '▶ Run Simulation' to compute waveforms, heatmaps, symbolic equations, and Physics Checks.",
      "5. Export your session as a '.vcore.json' workspace or compare against real lab CSV data."
    ],
    modeNote: "Static GitHub Pages Demo vs. Local FastAPI Backend: On GitHub Pages, VoltCore serves verified pre-computed solver snapshots so every module works instantly in the browser. Run the local Python FastAPI server for live dynamic solving with custom parameter values and WebSocket live scope streaming."
  },
  tr: {
    title: "VoltCore Workbench Nedir?",
    subtitle: "Sözleşme-öncelikli, çevrimdışı çalışabilen; İTÜ Elektrik Mühendisliği (ELKE_LS) müfredatının tamamı için simülasyon ve laboratuvar doğrulama ortamı.",
    summary: "VoltCore, birinci sınıf fizik laboratuvarlarından bitirme ortak simülasyonuna kadar dört yıllık İTÜ ELKE_LS müfredatının tamamını kapsayan, sıfır bağımlılıklı ve çevrimdışı çalışabilen bir Elektrik Mühendisliği simülasyon ve laboratuvar doğrulama ortamıdır. Her modül tek bir sözleşmeyi paylaşır — SI birimlerinde girdiler, izler, sembolik denklemler ve fizik kontrolleri — böylece bir devre, bir alan haritası ve bir güç şebekesi çalışması tek defterin sayfaları gibi hissettirir.",
    pillars: [
      { title: "Birleşik Mühendislik Grafiği", desc: "Her modül aynı nesneyi çizer — düğümler, bileşenler, izler ve metriklerden oluşan Birleşik Grafik — böylece beceriler bir PID döngüsünden bir MNA devresine ve bir Laplace alan haritasına, her ders için yeni bir araç öğrenmeden taşınır." },
      { title: "Fizik-Öncelikli Doğrulama Kapısı", desc: "Hiçbir sonuç kontrolsüz yayımlanmaz: KCL/güç dengesi, kararlılık payları, sınır koşulları ve birimler her çalışmada temel ilkelerle doğrulanır; hatalar açık Fizik Doğrulama uyarıları olarak görünür." },
      { title: "Uçtan Uca Ortak Simülasyon", desc: "Dönüştürücüler, makineler, denetleyiciler ve şebekeler tek oturumda zincirlenir — bir motoru dönüştürücüden sürün, güç akışını besleyin ve tüm çalışma alanını tekrar üretilebilir bir .vcore.json dosyası olarak dışa aktarın." },
      { title: "Çevrimdışı & Çift Modlu Çalıştırma", desc: "Ortam sıfır bağımlılıkla vanilla ES2022'dir: diskten veya GitHub Pages'ten doğrulanmış önceden hesaplanmış anlık görüntülerle çalışır ya da özel parametreler ve WebSocket canlı osiloskop akışı için yerel FastAPI arka ucuna karşı canlı çalışır." }
    ],
    layers: [
      { code: "A", name: "Temeller & Laboratuvar Temelleri", courses: "FIZ 101E–102E, KIM 101E, EEF 110E, EEF 205E", desc: "Ölçüm belirsizliği, gömülü PID, sayısal mantık/FSM ve savunulabilir laboratuvar defteri alışkanlıkları." },
      { code: "B", name: "Temel Devreler, Sinyaller & Alanlar", courses: "MAT 103E–104E, EEF 206E, 211E, 212E, 262E, 271E", desc: "Durum-uzayı cebiri, MNA devreleri, DSP kutup-sıfır analizi, analog bias, 2B Laplace alanları ve Monte-Carlo güvenilirliği." },
      { code: "C", name: "Güç Elektroniği, Kontrol, Makineler & Aydınlatma", courses: "ELK 307E, 331E, 342E, 343E, 356E, KON 313E", desc: "Dönüştürücüler, kontrol stüdyosu, elektrik makineleri ve fotometrik aydınlatma tasarımı tek ortak simülasyon zincirinde." },
      { code: "D", name: "Yüksek Gerilim, Güç Şebekesi & Koruma", courses: "ELK 312E, 322E, 405E, 406E, 420E, 421E", desc: "Dielektrikler ve darbeler, iletim yük akışı, ekonomik dağıtım ve dağıtım koruması." },
      { code: "E", name: "Bitirme Ortak Simülasyonu, Laboratuvar QA & Seçmeli Dersler", courses: "ELK 415E, 428E, 488E, 495, 4901E–4902E", desc: "Sürücüden şebekeye ortak simülasyon, CSV verisine karşı laboratuvar doğrula-ve-raporla ve seçmeli koruma/EV/güç kalitesi çalışmaları." }
    ],
    workflow: [
      "1. Sol Müfredat kenar çubuğundan bir modül seçin (veya Ortak Simülasyon Demosu'na tıklayın).",
      "2. Üst özeti okuyun ya da fiziği, girdileri ve denklemleri anlamak için '?' simgesine tıklayın.",
      "3. Etkileşimli Birleşik Grafiği inceleyin ve parametreleri sağ Denetçi'de ayarlayın.",
      "4. Dalga biçimleri, ısı haritaları, sembolik denklemler ve Fizik Kontrolleri hesaplamak için '▶ Simülasyonu Çalıştır' düğmesine tıklayın.",
      "5. Oturumunuzu bir '.vcore.json' çalışma alanı olarak dışa aktarın ya da gerçek laboratuvar CSV verisiyle karşılaştırın."
    ],
    modeNote: "Statik GitHub Pages Demosu ve Yerel FastAPI Arka Ucu: GitHub Pages'te VoltCore doğrulanmış önceden hesaplanmış çözücü anlık görüntüleri sunar; böylece her modül tarayıcıda anında çalışır. Özel parametre değerleriyle canlı dinamik çözüm ve WebSocket canlı osiloskop akışı için yerel Python FastAPI sunucusunu çalıştırın."
  }
};
