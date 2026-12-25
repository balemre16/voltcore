"use strict";
/* VoltCore Workbench — bilingual (EN/TR) module help data, Layers C, D & E.
   Vanilla ES2022, zero dependencies, offline. Merges into window.VOLTCORE_HELP_MODULES.
   Input names match DEFAULTS request payloads in app.js exactly. */
window.VOLTCORE_HELP_MODULES = window.VOLTCORE_HELP_MODULES || {};
Object.assign(window.VOLTCORE_HELP_MODULES, {

"/api/c/power-electronics/converter": {
  en: {
    tagline: "Switching converters (buck, boost, flyback, bridge, 3-phase inverter) with losses and thermal rise.",
    overview: "This page solves the core ELK 331E/342E problem: how pulse-width modulation trades input voltage, duty ratio, magnetics, and semiconductor losses for a regulated output. It lets you predict output voltage and ripple before choosing an inductor, capacitor, and heatsink. In the ITU curriculum it connects switching theory to device ratings, efficiency, and thermal design.",
    inputs: [
      { name: "topology", desc: "Converter type: buck, boost, flyback, full_bridge, or inverter_3ph_spwm (no unit)" },
      { name: "v_in", desc: "DC input voltage in volts (V)" },
      { name: "duty", desc: "Duty cycle D, fraction of switching period the switch is on (0 to 1, dimensionless)" },
      { name: "mod_index", desc: "SPWM modulation index m_a for inverter modes (0 to 1, dimensionless)" },
      { name: "f_sw_hz", desc: "Switching frequency in hertz (Hz)" },
      { name: "l_h", desc: "Inductor / magnetizing inductance in henries (H); set turns_ratio for flyback" },
      { name: "c_f", desc: "Output capacitance in farads (F)" },
      { name: "r_load", desc: "Load resistance in ohms (ohm)" },
      { name: "r_ds_on", desc: "MOSFET on-state resistance in ohms (ohm); conduction loss driver" },
      { name: "t_rise_s", desc: "Switch voltage rise time in seconds (s); switching-loss driver" },
      { name: "t_fall_s", desc: "Switch voltage fall time in seconds (s); switching-loss driver" },
      { name: "t_amb_c", desc: "Ambient temperature in degrees Celsius (degC) for junction estimate" },
      { name: "r_th_jc", desc: "Junction-to-case thermal resistance in K/W" },
      { name: "r_th_cs", desc: "Case-to-heatsink thermal resistance in K/W" },
      { name: "r_th_sa", desc: "Heatsink-to-ambient thermal resistance in K/W" },
      { name: "f_out_hz", desc: "Inverter output fundamental frequency in hertz (Hz)" },
      { name: "turns_ratio", desc: "Transformer turns ratio Np/Ns for isolated topologies (dimensionless)" },
      { name: "v_f_diode", desc: "Diode forward drop in volts (V); 0 means ideal rectifier" }
    ],
    outputs: [
      "Oscilloscope: switched / output voltage and inductor current waveforms over switching periods",
      "Metrics: mean output voltage, ripple, output power, efficiency, semiconductor losses, junction temperature",
      "Symbolic: ideal conversion-ratio relation for the selected topology",
      "Physics Verification: power-balance and duty-range checks (efficiency < 100%, no division by zero)"
    ],
    equations: [
      "Buck (CCM): V_out = D * V_in",
      "Boost (CCM): V_out = V_in / (1 - D)",
      "Inductor ripple: delta_I_L = (V_in - V_out) * D / (L * f_sw)",
      "Capacitor ripple: delta_V = delta_I_L / (8 * C * f_sw)",
      "Junction temperature: T_j = T_amb + P_loss * (R_th_jc + R_th_cs + R_th_sa)",
      "Efficiency: eta = P_out / P_in"
    ],
    tryThis: "Set topology to buck, v_in=24, duty=0.5, then raise duty to 0.9 and watch V_out approach V_in while efficiency and T_j in Metrics respond to r_ds_on."
  },
  tr: {
    tagline: "Anahtarlamalı dönüştürücüler (buck, boost, flyback, köprü, 3 fazlı evirici); kayıp ve sıcaklık hesabı.",
    overview: "Bu sayfa ELK 331E/342E dersinin temel sorusunu çözer: darbe genişlik modülasyonu, giriş gerilimi, görev oranı, manyetik elemanlar ve yarı iletken kayıplarını düzenlenmiş bir çıkışa nasıl dönüştürür. Endüktör, kondansatör ve soğutucu seçmeden önce çıkış gerilimini ve dalgalanmayı tahmin etmenizi sağlar. İTÜ müfredatında anahtarlama kuramını aygıt değerlerine, verime ve termal tasarıma bağlar.",
    inputs: [
      { name: "topology", desc: "Dönüştürücü tipi: buck, boost, flyback, full_bridge veya inverter_3ph_spwm (birimsiz)" },
      { name: "v_in", desc: "DC giriş gerilimi (volt, V)" },
      { name: "duty", desc: "Anahtarın açık kaldığı süre oranı D (0-1, birimsiz)" },
      { name: "mod_index", desc: "Evirici modları için SPWM modülasyon indeksi m_a (0-1, birimsiz)" },
      { name: "f_sw_hz", desc: "Anahtarlama frekansı (hertz, Hz)" },
      { name: "l_h", desc: "Endüktans / mıknatıslanma endüktansı (henry, H); flyback için turns_ratio kullanın" },
      { name: "c_f", desc: "Çıkış kondansatörü (farad, F)" },
      { name: "r_load", desc: "Yük direnci (ohm)" },
      { name: "r_ds_on", desc: "MOSFET açık-durum direnci (ohm); iletim kaybını belirler" },
      { name: "t_rise_s", desc: "Anahtar gerilimi yükselme süresi (saniye, s); anahtarlama kaybı sürücüsü" },
      { name: "t_fall_s", desc: "Anahtar gerilimi düşme süresi (saniye, s); anahtarlama kaybı sürücüsü" },
      { name: "t_amb_c", desc: "Ortam sıcaklığı (derece Celsius, degC); bağlantı sıcaklığı hesabı için" },
      { name: "r_th_jc", desc: "Bağlantı-kasa ısıl direnci (K/W)" },
      { name: "r_th_cs", desc: "Kasa-soğutucu ısıl direnci (K/W)" },
      { name: "r_th_sa", desc: "Soğutucu-ortam ısıl direnci (K/W)" },
      { name: "f_out_hz", desc: "Evirici çıkış temel frekansı (hertz, Hz)" },
      { name: "turns_ratio", desc: "İzole topolojilerde sarım oranı Np/Ns (birimsiz)" },
      { name: "v_f_diode", desc: "Diyot ileri gerilim düşümü (volt, V); 0 ideal doğrultucu demektir" }
    ],
    outputs: [
      "Osiloskop: anahtarlamalı/çıkış gerilimi ve endüktör akımı dalga biçimleri",
      "Metrikler: ortalama çıkış gerilimi, dalgalanma, çıkış gücü, verim, yarı iletken kayıpları, bağlantı sıcaklığı",
      "Sembolik: seçilen topoloji için ideal çevrim oranı bağıntısı",
      "Fizik Doğrulama: güç dengesi ve görev aralığı kontrolleri (verim <%100, sıfıra bölme yok)"
    ],
    equations: [
      "Buck (CCM): V_out = D * V_in",
      "Boost (CCM): V_out = V_in / (1 - D)",
      "Endüktör dalgalanması: delta_I_L = (V_in - V_out) * D / (L * f_sw)",
      "Kondansatör dalgalanması: delta_V = delta_I_L / (8 * C * f_sw)",
      "Bağlantı sıcaklığı: T_j = T_amb + P_loss * (R_th_jc + R_th_cs + R_th_sa)",
      "Verim: eta = P_out / P_in"
    ],
    tryThis: "topology alanını buck yapın, v_in=24 ve duty=0.5 ayarlayın; duty değerini 0,9'a çıkarıp V_out'un V_in'e yaklaştığını, verim ve T_j'nin r_ds_on'a tepkisini izleyin."
  }
},

"/api/c/control/studio": {
  en: {
    tagline: "Design and test PID, lead-lag, and LQR controllers against a transfer-function plant in closed loop.",
    overview: "This page solves the KON 313E problem of shaping closed-loop behaviour: given a plant G(s), choose a controller so the response is fast without excessive overshoot or oscillation. It turns root-locus and frequency-response theory into a live step response you can tune by hand. In ELKE_LS it is where modelling, stability margins, and actuator limits meet.",
    inputs: [
      { name: "plant", desc: "Plant transfer function object {num, den, name}: numerator/denominator coefficients, highest power first" },
      { name: "controller_type", desc: "pid, lead_lag, or lqr (no unit)" },
      { name: "kp", desc: "Proportional gain Kp (dimensionless, output/input)" },
      { name: "ki", desc: "Integral gain Ki (1/s); removes steady-state error" },
      { name: "kd", desc: "Derivative gain Kd (s); adds damping / phase lead" },
      { name: "ts", desc: "Simulation sample time / step-response time step in seconds (s)" }
    ],
    outputs: [
      "Oscilloscope: reference, plant output, and control effort vs time in closed loop",
      "Metrics: percent overshoot, settling time, rise time, steady-state error, stability flag",
      "Symbolic: closed-loop transfer function T(s) = L(s)/(1+L(s)) for the chosen controller",
      "Physics Verification: poles in left half-plane, finite response, actuator saturation warning"
    ],
    equations: [
      "PID: u(t) = Kp*e(t) + Ki*integral(e dt) + Kd*de/dt",
      "Loop gain: L(s) = C(s)*G(s); closed loop T(s) = L(s)/(1+L(s))",
      "Second order: zeta = damping ratio, omega_n = natural frequency (rad/s)",
      "Overshoot: Mp% = 100 * exp(-pi*zeta/sqrt(1-zeta^2)) for zeta<1",
      "Settling (2%): t_s approx 4/(zeta*omega_n)"
    ],
    tryThis: "Keep plant den=[1,3,2] and raise ki from 1 to 5: steady-state error vanishes faster, but watch overshoot grow and the controller effort saturate in the scope."
  },
  tr: {
    tagline: "PID, lead-lag ve LQR denetleyicilerini transfer fonksiyonu tesisi üzerinde kapalı çevrimde test edin.",
    overview: "Bu sayfa KON 313E dersinin kapalı çevrim davranışını şekillendirme problemini çözer: verilen G(s) tesisi için yanıtın aşırı salınım olmadan hızlı olmasını sağlayacak denetleyici seçimi. Kök-yer eğrisi ve frekans yanıtı kuramını elle ayarlayabileceğiniz canlı basamak yanıtına dönüştürür. ELKE_LS'de modelleme, kararlılık payları ve eyleyici sınırlarının buluştuğu yerdir.",
    inputs: [
      { name: "plant", desc: "Tesis transfer fonksiyonu nesnesi {num, den, name}: pay/payla katsayıları, en yüksek kuvvet önce" },
      { name: "controller_type", desc: "pid, lead_lag veya lqr (birimsiz)" },
      { name: "kp", desc: "Oransal kazanç Kp (birimsiz, çıkış/giriş)" },
      { name: "ki", desc: "İntegral kazanç Ki (1/s); kalıcı durum hatasını giderir" },
      { name: "kd", desc: "Türev kazanç Kd (s); sönüm/faz ilerlemesi ekler" },
      { name: "ts", desc: "Benzetim örnekleme süresi / basamak yanıtı zaman adımı (saniye, s)" }
    ],
    outputs: [
      "Osiloskop: referans, tesis çıkışı ve kontrol çabası-zaman (kapalı çevrim)",
      "Metrikler: yüzde aşım, oturma süresi, yükselme süresi, kalıcı durum hatası, kararlılık bayrağı",
      "Sembolik: seçilen denetleyici için kapalı çevrim T(s) = L(s)/(1+L(s))",
      "Fizik Doğrulama: sol yarı düzlemde kutuplar, sonlu yanıt, eyleyici doyumu uyarısı"
    ],
    equations: [
      "PID: u(t) = Kp*e(t) + Ki*integral(e dt) + Kd*de/dt",
      "Çevrim kazancı: L(s) = C(s)*G(s); kapalı çevrim T(s) = L(s)/(1+L(s))",
      "İkinci derece: zeta = sönüm oranı, omega_n = doğal frekans (rad/s)",
      "Aşım: Mp% = 100 * exp(-pi*zeta/sqrt(1-zeta^2)) (zeta<1 için)",
      "Oturma (%2): t_s yaklasik 4/(zeta*omega_n)"
    ],
    tryThis: "plant den=[1,3,2] kalsın, ki değerini 1'den 5'e çıkarın: kalıcı durum hatası daha hızlı gitsin; aşımın büyümesini ve kontrol çabasının doyuma ulaşmasını izleyin."
  }
},

"/api/c/machines/lab": {
  en: {
    tagline: "Induction, transformer, synchronous, DC machines and magnetic circuits from standard lab tests.",
    overview: "This page unifies the ELK 343E/356E/431E lab problem: turn no-load and short-circuit (or nameplate) measurements into an equivalent circuit, torque-speed curve, and efficiency. It answers whether a machine will start, pull out, and run efficiently at a given slip or load. It is the bridge between nameplate data and the machine-selection homework.",
    inputs: [
      { name: "machine_type", desc: "induction_motor, transformer_tests, synchronous_machine, dc_motor, or magnetic_circuit (no unit)" },
      { name: "v_ll", desc: "Rated line-line voltage in volts (V); v_t_ll is synchronous-machine terminal voltage (V)" },
      { name: "slip", desc: "Induction-motor slip s = (ns-n)/ns (dimensionless, 0 at synchronism)" },
      { name: "poles", desc: "Number of poles P (dimensionless); f_hz is supply frequency in Hz" },
      { name: "r1", desc: "Stator/primary resistance in ohms (ohm); x1 is its leakage reactance (ohm)" },
      { name: "r2", desc: "Rotor resistance referred to stator in ohms (ohm); x2 is rotor leakage reactance (ohm)" },
      { name: "xm", desc: "Magnetizing reactance in ohms (ohm)" },
      { name: "voc", desc: "Transformer open-circuit voltage in volts (V); ioc no-load current (A), poc no-load power (W)" },
      { name: "vsc", desc: "Short-circuit test voltage in volts (V); isc test current (A), psc test power (W)" },
      { name: "s_rated_va", desc: "Transformer rated apparent power in VA; power_factor is load power factor (dimensionless)" },
      { name: "p_core_w", desc: "Core (iron) loss in watts (W); p_fw_w friction-and-windage loss (W)" },
      { name: "xs_ohm", desc: "Synchronous reactance in ohms (ohm); power_mw is machine power in MW" },
      { name: "v_a", desc: "DC-machine armature voltage in volts (V); r_a armature resistance (ohm), k_e back-EMF constant (V·s/rad)" },
      { name: "b_sat_t", desc: "Saturation flux density in tesla (T); h0_a_per_m coercive field (A/m), core_length_m (m), core_area_m2 (m2), turns N, mmf_at (A·turn)" }
    ],
    outputs: [
      "Oscilloscope: torque-speed and (for rotating machines) electrical/mechanical transients vs slip or speed",
      "Metrics: synchronous speed, rotor speed, air-gap power, developed/mechanical power, efficiency, regulation, power factor",
      "Symbolic: per-phase equivalent-circuit relations and transformer Re/Xe from OC/SC tests",
      "Physics Verification: slip sign, power balance P_in = P_out + losses, pull-out slip inside [0,1]"
    ],
    equations: [
      "Synchronous speed: n_s = 120*f / P (rpm); omega_s = 2*pi*n_s/60 (rad/s)",
      "Slip: s = (n_s - n)/n_s; rotor frequency f_r = s*f",
      "Air-gap power: P_g = 3*I2^2*R2/s (three-phase); P_mech = (1-s)*P_g",
      "Torque: T = P_mech/omega_m (N·m)",
      "Transformer approx: Zeq = Vsc/Isc, Req = Psc/Isc^2, Xe = sqrt(Zeq^2-Req^2)",
      "OC core branch: Rc = Voc^2/Poc, Xm = Voc/Ioc_mag; regulation approx (power_factor dependent)",
      "Magnetic circuit: Phi = B*A (Wb); MMF = H*l = N*I (A·turn); reluctance R = l/(mu*A)"
    ],
    tryThis: "Set machine_type=induction_motor and sweep slip from 0.02 to 0.3: torque rises to pull-out then falls, while efficiency peaks well before pull-out slip."
  },
  tr: {
    tagline: "Asenkron, transformatör, senkron, DC makineler ve manyetik devreler; standart laboratuvar testlerinden.",
    overview: "Bu sayfa ELK 343E/356E/431E laboratuvar problemini birleştirir: yüksüz ve kısa devre (veya etiket) ölçümlerini eşdeğer devreye, tork-hız eğrisine ve verime dönüştürür. Makinenin verilen kayma/yükte kalkıp kalkmayacağını, devrilip devrilmeyeceğini ve verimli çalışıp çalışmayacağını yanıtlar. Etiket verisi ile makine seçimi ödevi arasındaki köprüdür.",
    inputs: [
      { name: "machine_type", desc: "induction_motor, transformer_tests, synchronous_machine, dc_motor veya magnetic_circuit (birimsiz)" },
      { name: "v_ll", desc: "Anma hat-hat gerilimi (volt, V); v_t_ll senkron makine uç gerilimidir (V)" },
      { name: "slip", desc: "Asenkron motor kayması s = (ns-n)/ns (birimsiz, senkronizanda 0)" },
      { name: "poles", desc: "Kutup sayısı P (birimsiz); f_hz besleme frekansıdır (Hz)" },
      { name: "r1", desc: "Stator/birincil direnci (ohm); x1 kaçak reaktansıdır (ohm)" },
      { name: "r2", desc: "Statore indirgenmiş rotor direnci (ohm); x2 rotor kaçak reaktansıdır (ohm)" },
      { name: "xm", desc: "Mıknatıslanma reaktansı (ohm)" },
      { name: "voc", desc: "Transformatör yüksüz gerilimi (volt, V); ioc yüksüz akımı (A), poc yüksüz gücü (W)" },
      { name: "vsc", desc: "Kısa devre test gerilimi (volt, V); isc test akımı (A), psc test gücü (W)" },
      { name: "s_rated_va", desc: "Transformatör anma görünür gücü (VA); power_factor yük güç faktörüdür (birimsiz)" },
      { name: "p_core_w", desc: "Demir (çekirdek) kaybı (watt, W); p_fw_w sürtünme ve rüzgâr kaybı (W)" },
      { name: "xs_ohm", desc: "Senkron reaktans (ohm); power_mw makine gücü (MW)" },
      { name: "v_a", desc: "DC makine endüi gerilimi (volt, V); r_a endüi direnci (ohm), k_e geri-EMK sabiti (V·s/rad)" },
      { name: "b_sat_t", desc: "Doyum akı yoğunluğu (tesla, T); h0_a_per_m zorlayıcı alan (A/m), core_length_m (m), core_area_m2 (m2), turns sarım N, mmf_at (A·sargı)" }
    ],
    outputs: [
      "Osiloskop: tork-hız ve (dönen makinelerde) elektriksel/mekanik geçici süreçler (kayma/hıza göre)",
      "Metrikler: senkron hız, rotor hızı, hava aralığı gücü, geliştirilen/mekanik güç, verim, regülasyon, güç faktörü",
      "Sembolik: faz başına eşdeğer devre bağıntıları ve OC/SC testlerinden Re/Xe",
      "Fizik Doğrulama: kayma işareti, güç dengesi P_in = P_out + kayıplar, devrilme kayması [0,1] aralığında"
    ],
    equations: [
      "Senkron hız: n_s = 120*f / P (rpm); omega_s = 2*pi*n_s/60 (rad/s)",
      "Kayma: s = (n_s - n)/n_s; rotor frekansı f_r = s*f",
      "Hava aralığı gücü: P_g = 3*I2^2*R2/s (üç faz); P_mech = (1-s)*P_g",
      "Tork: T = P_mech/omega_m (N·m)",
      "Transformatör yaklaşımı: Zeq = Vsc/Isc, Req = Psc/Isc^2, Xe = sqrt(Zeq^2-Req^2)",
      "OC çekirdek kolu: Rc = Voc^2/Poc, Xm = Voc/Ioc_mag; regülasyon güç faktörüne bağlıdır",
      "Manyetik devre: Phi = B*A (Wb); MMF = H*l = N*I (A·sargı); relüktans R = l/(mu*A)"
    ],
    tryThis: "machine_type=induction_motor ayarlayın ve slip değerini 0,02'den 0,3'e süpürün: tork devrilme noktasına çıkıp düşer, verim ise devrilmeden çok önce tepe yapar."
  }
},

"/api/c/illumination/photometric": {
  en: {
    tagline: "Room lighting layout: illuminance heatmap, lumen-method averages, and uniformity checks.",
    overview: "This page solves the ELK 307E lighting-design problem: how many luminaires, of what flux and beam, a room of given size and reflectances needs to meet a target illuminance on the workplane. It replaces a single average-lux guess with a spatial map showing dark corners and over-lit centres. It matters because ELKE_LS lighting design is judged on maintained uniformity, not just total lumens.",
    inputs: [
      { name: "length_m", desc: "Room length in metres (m); width_m room width (m)" },
      { name: "height_m", desc: "Ceiling height in metres (m); workplane_m workplane height above floor (m)" },
      { name: "rho_c", desc: "Ceiling reflectance rho_c (0-1, dimensionless)" },
      { name: "rho_w", desc: "Wall reflectance rho_w (0-1, dimensionless)" },
      { name: "rho_f", desc: "Floor reflectance rho_f (0-1, dimensionless)" },
      { name: "nx_lum", desc: "Number of luminaires along length (count); ny_lum along width (count)" },
      { name: "lumens_per_lum", desc: "Luminous flux per luminaire in lumens (lm)" },
      { name: "beam_angle_deg", desc: "Full beam angle in degrees (deg); narrower beam concentrates flux downward" },
      { name: "maintenance_factor", desc: "Maintenance (light-loss) factor MF (0-1, dimensionless)" },
      { name: "grid_nx", desc: "Heatmap grid points along length (count); grid_ny along width (count)" },
      { name: "luminaire_area_m2", desc: "Emitting area per luminaire in square metres (m2), for luminance/luminance-uniformity estimate" }
    ],
    outputs: [
      "Heatmap: maintained illuminance (lux) over the workplane grid, min/max/average annotated",
      "Metrics: average illuminance E_avg, uniformity U0=E_min/E_avg, total installed lumens, room index K",
      "Symbolic: lumen-method relation E_avg = N*Phi*CU*MF / A_room",
      "Physics Verification: reflectances in [0,1], MF<=1, no negative illuminance"
    ],
    equations: [
      "Room index: K = (L*W) / (h_m*(L+W)), h_m = height_m - workplane_m (m)",
      "Lumen method: E_avg = N * Phi_lum * CU * MF / (L*W) (lux = lm/m2)",
      "Point illuminance (inverse square): E = I(theta)*cos(theta)/d^2 (lux)",
      "Uniformity: U0 = E_min / E_avg (dimensionless, target typically >= 0.7 on task area)",
      "Utilization factor CU rises with K and with rho_c, rho_w, rho_f"
    ],
    tryThis: "Raise nx_lum/ny_lum from 3x2 to 5x4 at fixed lumens_per_lum: E_avg climbs but U0 improves more — compare the heatmap corners before/after."
  },
  tr: {
    tagline: "Oda aydınlatma yerleşimi: aydınlık ısı haritası, lümen yöntemi ortalamaları ve düzgünlük kontrolleri.",
    overview: "Bu sayfa ELK 307E aydınlatma tasarımı problemini çözer: belirli boyutta ve yansıtma katsayılı bir odada çalışma düzleminde hedef aydınlığı karşılamak için kaç armatür, hangi akı ve huzmeyle gerekir. Tek bir ortalama-lüks tahminini, karanlık köşeleri ve aşırı aydınlık merkezleri gösteren uzamsal bir haritayla değiştirir. ELKE_LS aydınlatma tasarımında ölçüt, sürdürülen düzgünlüktür; yalnızca toplam lümen değildir.",
    inputs: [
      { name: "length_m", desc: "Oda uzunluğu (metre, m); width_m oda genişliği (m)" },
      { name: "height_m", desc: "Tavan yüksekliği (metre, m); workplane_m çalışma düzlemi yüksekliği (m)" },
      { name: "rho_c", desc: "Tavan yansıtma katsayısı rho_c (0-1, birimsiz)" },
      { name: "rho_w", desc: "Duvar yansıtma katsayısı rho_w (0-1, birimsiz)" },
      { name: "rho_f", desc: "Döşeme yansıtma katsayısı rho_f (0-1, birimsiz)" },
      { name: "nx_lum", desc: "Uzunluk boyunca armatür sayısı (adet); ny_lum genişlik boyunca (adet)" },
      { name: "lumens_per_lum", desc: "Armatür başına ışık akısı (lümen, lm)" },
      { name: "beam_angle_deg", desc: "Tam huzme açısı (derece, deg); dar huzme akıyı aşağıda toplar" },
      { name: "maintenance_factor", desc: "Sürdürme (ışık kaybı) katsayısı MF (0-1, birimsiz)" },
      { name: "grid_nx", desc: "Uzunluk boyunca ısı haritası ızgara noktaları (adet); grid_ny genişlik boyunca (adet)" },
      { name: "luminaire_area_m2", desc: "Armatür başına ışıyan alan (metrekare, m2); parıltı tahmini için" }
    ],
    outputs: [
      "Isı Haritası: çalışma düzlemi ızgarasında sürdürülen aydınlık (lüks), min/maks/ortalama ile",
      "Metrikler: ortalama aydınlık E_avg, düzgünlük U0=E_min/E_avg, toplam kurulu lümen, oda indeksi K",
      "Sembolik: lümen yöntemi bağıntısı E_avg = N*Phi*CU*MF / A_room",
      "Fizik Doğrulama: yansıtma katsayıları [0,1] aralığında, MF<=1, negatif aydınlık yok"
    ],
    equations: [
      "Oda indeksi: K = (L*W) / (h_m*(L+W)), h_m = height_m - workplane_m (m)",
      "Lümen yöntemi: E_avg = N * Phi_lum * CU * MF / (L*W) (lüks = lm/m2)",
      "Nokta aydınlığı (ters kare): E = I(theta)*cos(theta)/d^2 (lüks)",
      "Düzgünlük: U0 = E_min / E_avg (birimsiz, görev alanında tipik hedef >= 0,7)",
      "Kullanım faktörü CU; K ve rho_c, rho_w, rho_f ile artar"
    ],
    tryThis: "lumens_per_lum sabitken nx_lum/ny_lum değerini 3x2'den 5x4'e çıkarın: E_avg artar ama U0 daha çok iyileşir; ısı haritasındaki köşeleri karşılaştırın."
  }
},

"/api/d/hv/dielectric-impulse": {
  en: {
    tagline: "High-voltage insulation: Schwaiger/Paschen breakdown, Marx surge, and Bewley lattice reflections.",
    overview: "This page solves the ELK 312E/405E problem of whether an insulation gap or cable will hold off a test or lightning voltage without flashover. It combines field-utilisation (Schwaiger), gas breakdown (Paschen), Marx generator output, and travelling-wave reflections in one place. In ELKE_LS it links dielectric strength to clearances, surge arresters, and substation insulation coordination.",
    inputs: [
      { name: "mode", desc: "schwaiger, paschen, marx_impulse, or bewley_lattice (no unit)" },
      { name: "geometry", desc: "coaxial or sphere_sphere electrode geometry (no unit)" },
      { name: "r_m", desc: "Inner conductor / sphere radius in metres (m); d_m is gap/separation in metres (m)" },
      { name: "v_kv", desc: "Applied voltage in kilovolts (kV peak/RMS as in mode)" },
      { name: "gas", desc: "Gas name, e.g. air (no unit); selects Paschen coefficients" },
      { name: "p_bar", desc: "Gas pressure in bar (bar); d_cm is gap in centimetres (cm) for Paschen pd product" },
      { name: "impulse_type", desc: "lightning (1.2/50 us) or switching (250/2500 us) standard impulse (no unit)" },
      { name: "v0_kv", desc: "Marx stage / charging voltage in kilovolts (kV)" },
      { name: "z1_ohm", desc: "First line surge impedance in ohms (ohm); z2_ohm second line/junction impedance (ohm)" },
      { name: "v_surge_kv", desc: "Incident surge voltage in kilovolts (kV)" },
      { name: "tau_us", desc: "One-way travel time along line in microseconds (us)" },
      { name: "n_reflections", desc: "Number of Bewley-lattice reflection steps to draw (count)" }
    ],
    outputs: [
      "Oscilloscope: standard impulse waveform (1.2/50 us lightning or switching) and lattice voltage at junction vs time",
      "Metrics: maximum field Emax, utilisation factor eta, Paschen breakdown voltage Vb, safety margin Vb/Vapplied",
      "Symbolic: coaxial Emax = V/(r*ln(R/r)), Paschen Vb(p·d), reflection coefficient Gamma=(Z2-Z1)/(Z2+Z1)",
      "Physics Verification: eta in (0,1], pd on correct Paschen branch, reflection |Gamma|<=1"
    ],
    equations: [
      "Coaxial field: E(r) = V / (r * ln(R/r)); Emax at inner conductor r",
      "Schwaiger utilisation: eta = E_mean / E_max = (V/d) / Emax (<=1; 1 = uniform field)",
      "Paschen: Vb = B*p*d / (ln(A*p*d) - ln(ln(1+1/gamma))) (kV, p in bar, d in cm)",
      "Marx (n stages): V_out = n * V_stage (kV) before wavefront/tail shaping",
      "Reflection: Gamma = (Z2 - Z1)/(Z2 + Z1); transmitted tau_T = 2*Z2/(Z1+Z2)",
      "Junction voltage after reflection: V = V_inc * (1 + Gamma)"
    ],
    tryThis: "In schwaiger mode shrink r_m from 0.01 to 0.005 m at fixed v_kv=100: Emax rises sharply and eta falls — the gap gets closer to breakdown even though V is unchanged."
  },
  tr: {
    tagline: "Yüksek gerilim yalıtımı: Schwaiger/Paschen delinmesi, Marx darbesi ve Bewley kafesi yansımaları.",
    overview: "Bu sayfa ELK 312E/405E dersinin yalıtım aralığı veya kablonun test ya da yıldırım gerilimine atlama yapmadan dayanıp dayanmayacağı problemini çözer. Alan kullanımı (Schwaiger), gaz delinmesi (Paschen), Marx üreteci çıkışı ve ilerleyen dalga yansımalarını tek yerde birleştirir. ELKE_LS'de dielektrik dayanımını açıklıklara, parafudrlara ve trafo merkezi yalıtım koordinasyonuna bağlar.",
    inputs: [
      { name: "mode", desc: "schwaiger, paschen, marx_impulse veya bewley_lattice (birimsiz)" },
      { name: "geometry", desc: "coaxial veya sphere_sphere elektrot geometrisi (birimsiz)" },
      { name: "r_m", desc: "İç iletken/küre yarıçapı (metre, m); d_m aralık/ayrım (m)" },
      { name: "v_kv", desc: "Uygulanan gerilim (kilovolt, kV; modda belirtilen tepe/RMS)" },
      { name: "gas", desc: "Gaz adı, örn. air (birimsiz); Paschen katsayılarını seçer" },
      { name: "p_bar", desc: "Gaz basıncı (bar, bar); d_cm Paschen pd çarpımı için aralık (santimetre, cm)" },
      { name: "impulse_type", desc: "lightning (1,2/50 us) veya switching (250/2500 us) standart darbe (birimsiz)" },
      { name: "v0_kv", desc: "Marx katı/şarj gerilimi (kilovolt, kV)" },
      { name: "z1_ohm", desc: "Birinci hat dalga empedansı (ohm); z2_ohm ikinci hat/kavşak empedansı (ohm)" },
      { name: "v_surge_kv", desc: "Gelen dalga gerilimi (kilovolt, kV)" },
      { name: "tau_us", desc: "Hat boyunca tek yön ilerleme süresi (mikrosaniye, us)" },
      { name: "n_reflections", desc: "Çizilecek Bewley-kafesi yansıma adımı sayısı (adet)" }
    ],
    outputs: [
      "Osiloskop: standart darbe dalga biçimi (1,2/50 us yıldırım veya anahtarlama) ve kavşak gerilimi-zaman",
      "Metrikler: en büyük alan Emax, kullanım faktörü eta, Paschen delinme gerilimi Vb, güvenlik payı Vb/Vapplied",
      "Sembolik: koaksiyel Emax = V/(r*ln(R/r)), Paschen Vb(p·d), yansıma katsayısı Gamma=(Z2-Z1)/(Z2+Z1)",
      "Fizik Doğrulama: eta (0,1] aralığında, pd doğru Paschen kolunda, |Gamma|<=1"
    ],
    equations: [
      "Koaksiyel alan: E(r) = V / (r * ln(R/r)); Emax iç iletkende (r)",
      "Schwaiger kullanımı: eta = E_mean / E_max = (V/d) / Emax (<=1; 1 = düzgün alan)",
      "Paschen: Vb = B*p*d / (ln(A*p*d) - ln(ln(1+1/gamma))) (kV, p bar, d cm)",
      "Marx (n kat): V_out = n * V_stage (kV); dalga önü/kuyruk şekillendirmesinden önce",
      "Yansıma: Gamma = (Z2 - Z1)/(Z2 + Z1); iletilen tau_T = 2*Z2/(Z1+Z2)",
      "Yansıma sonrası kavşak gerilimi: V = V_inc * (1 + Gamma)"
    ],
    tryThis: "schwaiger modunda v_kv=100 sabitken r_m değerini 0,01 m'den 0,005 m'ye küçültün: Emax hızla artar, eta düşer; gerilim aynı kalsa da aralık delinmeye yaklaşır."
  }
},

"/api/d/grid/transmission-loadflow": {
  en: {
    tagline: "Transmission lines and power flow: load flow, ABCD parameters, Ferranti rise, and faults.",
    overview: "This page solves the ELK 322E problem of predicting bus voltages, line flows, and losses on a transmission network before it is energised. Depending on mode it computes Newton-Raphson load flow on a preset, ABCD parameters and Ferranti effect for a long line, or fault currents. It is where per-unit system thinking from ELKE_LS meets the real grid.",
    inputs: [
      { name: "mode", desc: "load_flow, line_params, abcd_ferranti, or fault_analysis (no unit)" },
      { name: "preset", desc: "Network preset, e.g. ieee_9bus (no unit); selects buses, lines, and generators" },
      { name: "base_mva", desc: "Per-unit apparent-power base in MVA (MVA); Z_base = V_base^2 / S_base" }
    ],
    outputs: [
      "Heatmap/graph: bus voltage magnitudes (p.u.) and line loadings on the preset network",
      "Metrics: bus V/angle, slack generation, total losses, line P/Q flows; receiving-end rise for Ferranti mode",
      "Symbolic: ABCD relations V_s = A*V_r + B*I_r, I_s = C*V_r + D*I_r and per-unit conversions",
      "Physics Verification: power balance sum(P_gen)=sum(P_load)+losses, voltages near 1.0 p.u., convergence flag"
    ],
    equations: [
      "Per unit: V_pu = V/V_base, I_pu = I/I_base, Z_pu = Z/Z_base, Z_base = (kV_base^2)/MVA_base",
      "Load flow (Newton-Raphson): mismatch dP, dQ -> 0 by iterating bus angles and voltages",
      "Long line ABCD: A=D=cosh(gamma*l), B=Zc*sinh(gamma*l), C=sinh(gamma*l)/Zc",
      "Ferranti (open end): V_r = V_s / A; |A|<1 so V_r > V_s on light/long lines",
      "Three-phase fault: I_f = V_th / (Z_th + Z_f) (p.u. or A with bases applied)"
    ],
    tryThis: "Switch mode to abcd_ferranti and then to load_flow on ieee_9bus: compare the receiving-end voltage rise against the 9-bus voltage profile around 1.0 p.u."
  },
  tr: {
    tagline: "İletim hatları ve güç akışı: yük akışı, ABCD parametreleri, Ferranti yükselmesi ve arızalar.",
    overview: "Bu sayfa ELK 322E dersinin iletim gerçekleşmeden önce bara gerilimlerini, hat akışlarını ve kayıpları öngörme problemini çözer. Moda göre hazır şebekede Newton-Raphson yük akışı, uzun hat için ABCD parametreleri ve Ferranti etkisi veya arıza akımlarını hesaplar. ELKE_LS'deki pu (birim değer) sistem düşüncesinin gerçek şebekeyle buluştuğu yerdir.",
    inputs: [
      { name: "mode", desc: "load_flow, line_params, abcd_ferranti veya fault_analysis (birimsiz)" },
      { name: "preset", desc: "Şebeke hazır ayarı, örn. ieee_9bus (birimsiz); baraları, hatları ve generatörleri seçer" },
      { name: "base_mva", desc: "Birim değer görünür güç bazı (MVA); Z_base = V_base^2 / S_base" }
    ],
    outputs: [
      "Isı Haritası/grafik: hazır şebekede bara gerilim büyüklükleri (p.u.) ve hat yüklenmeleri",
      "Metrikler: bara V/açısı, referans generasyon, toplam kayıplar, hat P/Q akışları; Ferranti modunda alıcı uç yükselmesi",
      "Sembolik: ABCD bağıntıları V_s = A*V_r + B*I_r, I_s = C*V_r + D*I_r ve pu dönüşümleri",
      "Fizik Doğrulama: güç dengesi sum(P_gen)=sum(P_load)+kayıplar, gerilimler 1,0 p.u. civarında, yakınsama bayrağı"
    ],
    equations: [
      "Birim değer: V_pu = V/V_base, I_pu = I/I_base, Z_pu = Z/Z_base, Z_base = (kV_base^2)/MVA_base",
      "Yük akışı (Newton-Raphson): dP, dQ uyuşmazlığı bara açıları ve gerilimleri yinelenerek 0'a gider",
      "Uzun hat ABCD: A=D=cosh(gamma*l), B=Zc*sinh(gamma*l), C=sinh(gamma*l)/Zc",
      "Ferranti (açık uç): V_r = V_s / A; |A|<1 olduğundan hafif/uzun hatlarda V_r > V_s",
      "Üç faz arıza: I_f = V_th / (Z_th + Z_f) (p.u. veya bazlar uygulanmış A)"
    ],
    tryThis: "Modu abcd_ferranti yapın, sonra ieee_9bus üzerinde load_flow'a geçin: alıcı uç gerilim yükselmesini 1,0 p.u. civarındaki 9-bara gerilim profiliyle karşılaştırın."
  }
},

"/api/d/generation/economic-dispatch": {
  en: {
    tagline: "Cheapest feasible dispatch of thermal units under demand, losses, PV, and wind.",
    overview: "This page solves the ELK 421E problem: for a given system demand, which generators should carry how much power so total fuel cost is minimum while respecting p_min/p_max limits? It applies the equal-incremental-cost (lambda) rule, optionally with transmission losses (B-matrix) and must-take renewables. It is the optimisation core that ELKE_LS power-systems courses build market and unit-commitment logic on.",
    inputs: [
      { name: "generators", desc: "List of units {name, a, b, c, p_min, p_max}: cost C(P)=a+b*P+c*P^2 ($/h, P in MW), limits in MW" },
      { name: "p_demand_mw", desc: "Total active-power demand to meet in megawatts (MW)" },
      { name: "B_diag", desc: "Diagonal loss coefficients B_ii (1/MW) per generator; 0 = lossless dispatch" },
      { name: "pv_mw", desc: "Must-take photovoltaic injection in megawatts (MW); reduces net thermal demand" },
      { name: "wind_mw", desc: "Must-take wind injection in megawatts (MW); reduces net thermal demand" }
    ],
    outputs: [
      "Metrics: dispatched P_i per unit, incremental cost and system lambda ($/MWh), total fuel cost ($/h)",
      "Oscilloscope/chart: cost curves C_i(P_i) and marginal-cost lines intersecting at lambda",
      "Symbolic: KKT conditions dC_i/dP_i = lambda*(1 - 2*sum_j B_ij*P_j) with limit clipping",
      "Physics Verification: sum(P_i)+PV+wind = demand + losses; every P_i inside [p_min, p_max]"
    ],
    equations: [
      "Fuel cost: C_i(P_i) = a_i + b_i*P_i + c_i*P_i^2 ($/h, P_i in MW)",
      "Incremental cost: IC_i = dC_i/dP_i = b_i + 2*c_i*P_i ($/MWh)",
      "Lossless optimum: IC_1 = IC_2 = ... = lambda, sum P_i = P_demand - P_pv - P_wind",
      "With losses: P_loss = sum_ij P_i*B_ij*P_j (MW); IC_i = lambda*(1 - dP_loss/dP_i)",
      "Clipping: P_i = min(p_max, max(p_min, P_i(lambda)))"
    ],
    tryThis: "Raise G1 c from 0.02 to 0.04 (steeper cost): lambda rises and dispatch shifts power to G2/G3 even though G1 has the lowest b — watch the merit order flip."
  },
  tr: {
    tagline: "Talep, kayıplar, PV ve rüzgâr altında termik ünitelerin en ucuz uygulanabilir yük paylaşımı.",
    overview: "Bu sayfa ELK 421E dersinin problemini çözer: verilen sistem talebi için toplam yakıt maliyeti en küçük olacak ve p_min/p_max sınırlarına uyacak şekilde hangi generatör ne kadar güç taşımalıdır? Eşit artan maliyet (lambda) kuralını, isteğe bağlı iletim kayıplarıyla (B matrisi) ve zorunlu yenilenebilir üretimle uygular. ELKE_LS güç sistemleri derslerinin piyasa ve ünite taahhüdü mantığını kurduğu optimizasyon çekirdeğidir.",
    inputs: [
      { name: "generators", desc: "Ünite listesi {name, a, b, c, p_min, p_max}: maliyet C(P)=a+b*P+c*P^2 ($/sa, P MW); sınırlar MW" },
      { name: "p_demand_mw", desc: "Karşılanacak toplam aktif güç talebi (megawatt, MW)" },
      { name: "B_diag", desc: "Ünite başına köşegen kayıp katsayıları B_ii (1/MW); 0 = kayıpsız paylaşım" },
      { name: "pv_mw", desc: "Zorunlu fotovoltaik enjeksiyon (megawatt, MW); net termik talebi azaltır" },
      { name: "wind_mw", desc: "Zorunlu rüzgâr enjeksiyonu (megawatt, MW); net termik talebi azaltır" }
    ],
    outputs: [
      "Metrikler: ünite başına P_i, artan maliyet ve sistem lambdası ($/MWh), toplam yakıt maliyeti ($/sa)",
      "Osiloskop/grafik: maliyet eğrileri C_i(P_i) ve lambdada kesişen marjinal maliyet doğruları",
      "Sembolik: KKT koşulları dC_i/dP_i = lambda*(1 - 2*sum_j B_ij*P_j) sınır kırpmasıyla",
      "Fizik Doğrulama: sum(P_i)+PV+rüzgâr = talep + kayıplar; her P_i [p_min, p_max] içinde"
    ],
    equations: [
      "Yakıt maliyeti: C_i(P_i) = a_i + b_i*P_i + c_i*P_i^2 ($/sa, P_i MW)",
      "Artan maliyet: IC_i = dC_i/dP_i = b_i + 2*c_i*P_i ($/MWh)",
      "Kayıpsız optimum: IC_1 = IC_2 = ... = lambda, sum P_i = P_demand - P_pv - P_wind",
      "Kayıplarla: P_loss = sum_ij P_i*B_ij*P_j (MW); IC_i = lambda*(1 - dP_loss/dP_i)",
      "Kırpma: P_i = min(p_max, max(p_min, P_i(lambda)))"
    ],
    tryThis: "G1'in c değerini 0,02'den 0,04'e çıkarın (daha dik maliyet): lambda artar ve G1 en düşük b'ye sahip olsa bile güç G2/G3'e kayar; üstünlük sırasının değişimini izleyin."
  }
},

"/api/d/distribution/protection-plc": {
  en: {
    tagline: "Distribution design: cable voltage drop, breaker TCC coordination, and PLC ladder logic.",
    overview: "This page covers the ELK 406E/420E distribution problem in three modes: size a cable against a voltage-drop budget, check that protective devices coordinate (only the correct breaker trips), and sketch the PLC ladder that implements the interlock. It connects load current and cable impedance to standards-based drop limits and time-current curves. It is the practical wiring-and-protection layer of ELKE_LS.",
    inputs: [
      { name: "mode", desc: "cable_voltage_drop, tcc_coordination, or plc_ladder (no unit)" },
      { name: "current_a", desc: "Load/design current in amperes (A) (cable_voltage_drop mode)" },
      { name: "length_m", desc: "Cable route length in metres (m) (cable_voltage_drop mode)" },
      { name: "voltage_v", desc: "System voltage in volts (V, RMS line-line for 3-phase)" },
      { name: "pf", desc: "Load power factor (dimensionless, 0-1, lagging positive)" },
      { name: "phases", desc: "Number of phases, 1 or 3 (count)" },
      { name: "max_drop_pct", desc: "Maximum allowed voltage drop in percent (% of nominal voltage)" }
    ],
    outputs: [
      "Metrics: voltage drop (V and %), percent of budget used, minimum required cross-section hint, pass/fail flag",
      "Oscilloscope/chart: time-current (TCC) curves for upstream/downstream devices with coordination margin",
      "Symbolic: drop relations for single- and three-phase cables and PLC rung equations",
      "Physics Verification: drop% <= max_drop_pct, TCC curves do not cross in the coordination zone, ladder rungs well-formed"
    ],
    equations: [
      "Resistive+reactive drop (1-phase): dV = 2*I*L*(R'*cos(phi) + X'*sin(phi)) (V)",
      "Three-phase: dV_LL = sqrt(3)*I*L*(R'*cos(phi) + X'*sin(phi)) (V)",
      "Percent drop: dV% = 100*dV/V_nominal; design rule dV% <= max_drop_pct",
      "Breaker curve (approx): t = k / (I/In)^alpha for thermal region; magnetic pickup by multiple of In",
      "PLC rung: Output = Input1 AND (Input2 OR NOT Input3) (ladder contact logic)"
    ],
    tryThis: "In cable_voltage_drop mode double length_m and watch dV% breach max_drop_pct=3; then set phases=1 vs 3 at the same current to see the sqrt(3) factor change."
  },
  tr: {
    tagline: "Dağıtım tasarımı: kablo gerilim düşümü, devre kesici TCC koordinasyonu ve PLC ladder mantığı.",
    overview: "Bu sayfa ELK 406E/420E dağıtım problemini üç modda kapsar: kabloyu gerilim düşümü bütçesine göre boyutlandırma, koruyucu aygıtların koordine olduğunu (yalnızca doğru kesicinin açtığını) kontrol etme ve kilitlemeyi uygulayan PLC ladder taslağı. Yük akımı ve kablo empedansını standart temelli düşüm sınırlarına ve zaman-akım eğrilerine bağlar. ELKE_LS'nin pratik kablolama ve koruma katmanıdır.",
    inputs: [
      { name: "mode", desc: "cable_voltage_drop, tcc_coordination veya plc_ladder (birimsiz)" },
      { name: "current_a", desc: "Yük/tasarım akımı (amper, A) (cable_voltage_drop modu)" },
      { name: "length_m", desc: "Kablo güzergâh uzunluğu (metre, m) (cable_voltage_drop modu)" },
      { name: "voltage_v", desc: "Sistem gerilimi (volt, V, üç fazda RMS hat-hat)" },
      { name: "pf", desc: "Yük güç faktörü (birimsiz, 0-1, gecikmeli pozitif)" },
      { name: "phases", desc: "Faz sayısı, 1 veya 3 (adet)" },
      { name: "max_drop_pct", desc: "İzin verilen en büyük gerilim düşümü (yüzde, % nominal gerilim)" }
    ],
    outputs: [
      "Metrikler: gerilim düşümü (V ve %), bütçe kullanım yüzdesi, en küçük gerekli kesit ipucu, geçti/kaldı bayrağı",
      "Osiloskop/grafik: aşağı/yukarı aygıtlar için zaman-akım (TCC) eğrileri ve koordinasyon payı",
      "Sembolik: tek ve üç fazlı kablolar için düşüm bağıntıları ve PLC rung denklemleri",
      "Fizik Doğrulama: dV% <= max_drop_pct, TCC eğrileri koordinasyon bölgesinde kesişmez, ladder rung'ları düzgün"
    ],
    equations: [
      "Direnç+reaktans düşümü (1 faz): dV = 2*I*L*(R'*cos(phi) + X'*sin(phi)) (V)",
      "Üç faz: dV_LL = sqrt(3)*I*L*(R'*cos(phi) + X'*sin(phi)) (V)",
      "Yüzde düşüm: dV% = 100*dV/V_nominal; tasarım kuralı dV% <= max_drop_pct",
      "Kesici eğrisi (yaklaşık): t = k / (I/In)^alpha (termik bölge); manyetik açma In katıyla",
      "PLC rung: Output = Input1 AND (Input2 OR NOT Input3) (ladder kontak mantığı)"
    ],
    tryThis: "cable_voltage_drop modunda length_m değerini iki katına çıkarıp dV%'nin max_drop_pct=3 sınırını aştığını görün; sonra aynı akımda phases=1 ve 3'ü karşılaştırıp sqrt(3) faktörünü izleyin."
  }
},

"/api/e/cosim/drive-to-grid": {
  en: {
    tagline: "End-to-end chain: DC bus, SPWM inverter, induction motor, PID speed loop, and grid THD.",
    overview: "This is the ELK 4901E/4902E capstone co-simulation: a DC source feeds an SPWM inverter driving an induction motor under PID speed control, and the resulting current drawn from the grid is checked for harmonic distortion. It shows how a converter choice (modulation, switching frequency) propagates through the machine (slip, torque) to power quality at the point of common coupling. No single-course lab can show that chain; this page can.",
    inputs: [
      { name: "v_dc", desc: "DC-link voltage in volts (V)" },
      { name: "mod_index", desc: "SPWM modulation index m_a (0-1, dimensionless); fundamental output approx m_a*V_dc/2 per phase peak" },
      { name: "f_sw_hz", desc: "Inverter switching/carrier frequency in hertz (Hz)" },
      { name: "f_out_hz", desc: "Inverter fundamental output frequency in hertz (Hz); f_hz is grid/machine rated frequency (Hz)" },
      { name: "V_ll", desc: "Motor/grid nominal line-line RMS voltage in volts (V)" },
      { name: "slip", desc: "Induction-motor slip s (dimensionless); pairs with r1,x1,r2,x2,xm and poles below" },
      { name: "r1", desc: "Stator resistance in ohms (ohm); x1 stator leakage reactance (ohm)" },
      { name: "r2", desc: "Rotor resistance referred to stator (ohm); x2 rotor leakage reactance (ohm)" },
      { name: "xm", desc: "Magnetizing reactance in ohms (ohm); poles is motor pole count P (dimensionless)" },
      { name: "r_load", desc: "Equivalent load resistance in ohms (ohm) for the simple load/grid branch" },
      { name: "kp", desc: "Speed-loop PID proportional gain Kp (dimensionless); ki integral gain (1/s), kd derivative (s)" },
      { name: "J", desc: "Total shaft inertia in kg·m2; B shaft viscous friction in N·m·s/rad" },
      { name: "thd_limit_pct", desc: "IEEE 519 / grid current-THD limit in percent (%)" }
    ],
    outputs: [
      "Oscilloscope: DC-link voltage, phase voltage/current, motor speed and torque under PID control",
      "Metrics: output fundamental voltage, motor torque/power, speed error, grid current THD vs thd_limit_pct",
      "Symbolic: SPWM fundamental, induction-motor equivalent circuit at slip s, J/B mechanical equation",
      "Physics Verification: V_out <= V_dc capability, THD pass/fail, torque-speed consistency, stable speed loop"
    ],
    equations: [
      "SPWM fundamental (per phase peak): V1 = m_a * V_dc / 2 (V); line-line RMS approx sqrt(3)*V1/sqrt(2)",
      "Motor synchronous speed: omega_s = 4*pi*f_out/poles (rad/s mechanical); omega_r = (1-s)*omega_s",
      "Mechanical: J*d(omega)/dt + B*omega = T_e - T_load (N·m)",
      "Air-gap power: P_g = 3*I2^2*R2/s; T_e = P_g/omega_s (N·m)",
      "Current THD: THD% = 100*sqrt(sum Ih^2)/I1 (I1 fundamental current in A)"
    ],
    tryThis: "Raise f_sw_hz from 10 kHz to 20 kHz at fixed mod_index: THD falls and the motor current smooths, while switching loss (not modelled as heat here) would rise in the converter module."
  },
  tr: {
    tagline: "Uçtan uca zincir: DC bara, SPWM evirici, asenkron motor, PID hız çevrimi ve şebeke THD'si.",
    overview: "Bu sayfa ELK 4901E/4902E bitirme eş-benzetimidir: DC kaynak, PID hız denetimli asenkron motoru süren SPWM eviriciyi besler ve şebekeden çekilen akım harmonik bozulma açısından denetlenir. Dönüştürücü seçiminin (modülasyon, anahtarlama frekansı) makine üzerinden (kayma, tork) ortak bağlantı noktasındaki güç kalitesine nasıl yayıldığını gösterir. Tek derslik laboratuvar bu zinciri gösteremez; bu sayfa gösterebilir.",
    inputs: [
      { name: "v_dc", desc: "DC-link gerilimi (volt, V)" },
      { name: "mod_index", desc: "SPWM modülasyon indeksi m_a (0-1, birimsiz); faz başına temel çıkış yaklaşık m_a*V_dc/2 tepe" },
      { name: "f_sw_hz", desc: "Evirici anahtarlama/taşıyıcı frekansı (hertz, Hz)" },
      { name: "f_out_hz", desc: "Evirici temel çıkış frekansı (hertz, Hz); f_hz şebeke/makine anma frekansıdır (Hz)" },
      { name: "V_ll", desc: "Motor/şebeke anma hat-hat RMS gerilimi (volt, V)" },
      { name: "slip", desc: "Asenkron motor kayması s (birimsiz); aşağıdaki r1,x1,r2,x2,xm ve poles ile birlikte" },
      { name: "r1", desc: "Stator direnci (ohm); x1 stator kaçak reaktansı (ohm)" },
      { name: "r2", desc: "Statore indirgenmiş rotor direnci (ohm); x2 rotor kaçak reaktansı (ohm)" },
      { name: "xm", desc: "Mıknatıslanma reaktansı (ohm); poles motor kutup sayısı P (birimsiz)" },
      { name: "r_load", desc: "Basit yük/şebeke kolu için eşdeğer yük direnci (ohm)" },
      { name: "kp", desc: "Hız çevrimi PID oransal kazancı Kp (birimsiz); ki integral kazanç (1/s), kd türev (s)" },
      { name: "J", desc: "Toplam mil ataleti (kg·m2); B mil viskoz sürtünmesi (N·m·s/rad)" },
      { name: "thd_limit_pct", desc: "IEEE 519 / şebeke akım THD sınırı (yüzde, %)" }
    ],
    outputs: [
      "Osiloskop: DC-link gerilimi, faz gerilimi/akımı, PID denetimli motor hızı ve torku",
      "Metrikler: çıkış temel gerilimi, motor torku/gücü, hız hatası, thd_limit_pct'e göre şebeke akım THD'si",
      "Sembolik: s kaymasında SPWM temeli, asenkron motor eşdeğer devresi, J/B mekanik denklemi",
      "Fizik Doğrulama: V_out <= V_dc kapasitesi, THD geçti/kaldı, tork-hız tutarlılığı, kararlı hız çevrimi"
    ],
    equations: [
      "SPWM temeli (faz tepesi): V1 = m_a * V_dc / 2 (V); hat-hat RMS yaklaşık sqrt(3)*V1/sqrt(2)",
      "Motor senkron hızı: omega_s = 4*pi*f_out/poles (rad/s mekanik); omega_r = (1-s)*omega_s",
      "Mekanik: J*d(omega)/dt + B*omega = T_e - T_load (N·m)",
      "Hava aralığı gücü: P_g = 3*I2^2*R2/s; T_e = P_g/omega_s (N·m)",
      "Akım THD: THD% = 100*sqrt(sum Ih^2)/I1 (I1 temel akım, A)"
    ],
    tryThis: "mod_index sabitken f_sw_hz değerini 10 kHz'den 20 kHz'e çıkarın: THD düşer ve motor akımı yumuşar; anahtarlama kaybının (burada ısı olarak modellenmez) dönüştürücü modülünde artacağını unutmayın."
  }
},

"/api/e/lab/verify-and-report": {
  en: {
    tagline: "Compare measured lab data with simulation and generate a LaTeX lab report with BOM.",
    overview: "This ELK 4901E/4902E page closes the experimental loop: it takes a simulated trace and measured CSV, quantifies their agreement (error, correlation, fit), and emits a formatted LaTeX report skeleton with the bill of materials. It solves the weekly-lab problem of claiming a model is validated without numbers. In ELKE_LS it turns group lab work into auditable evidence.",
    inputs: [
      { name: "experiment_title", desc: "Lab experiment title text (no unit), e.g. RC Transient Lab" },
      { name: "course_code", desc: "Course code text, e.g. ELK 4901E (no unit)" },
      { name: "sim_trace", desc: "Simulated trace object {x:[...], y:[...]}: independent/dependent samples" },
      { name: "measured_csv", desc: "Measured data as CSV text with header row time,value; columns must align with sim_trace x" },
      { name: "bom", desc: "Bill of materials list {ref, description, qty} per component line" }
    ],
    outputs: [
      "Oscilloscope/chart: simulated vs measured traces overlaid with residual (error) trace",
      "Metrics: RMSE/MAE, max abs error, correlation coefficient, number of matched points",
      "Symbolic: LaTeX report source (title, course, table of BOM, results summary) ready to compile",
      "Physics Verification: matched sample counts, monotonic x, no NaN, BOM quantities positive"
    ],
    equations: [
      "Residual: e_i = y_meas,i - y_sim,i (same unit as y)",
      "RMSE = sqrt(mean(e_i^2)); MAE = mean(|e_i|)",
      "Correlation: r = cov(y_meas,y_sim)/(sigma_meas*sigma_sim) (dimensionless, -1..1)",
      "Relative error: 100 * e_i / y_sim,i (%) where y_sim not near zero"
    ],
    tryThis: "Corrupt one measured_csv value (e.g. 0.628 -> 0.90 at t=0.2): RMSE and max-error jump while correlation barely moves — that is why a lab report needs residuals, not just r."
  },
  tr: {
    tagline: "Ölçülen laboratuvar verisini benzetimle karşılaştırın ve BOM'lu LaTeX laboratuvar raporu üretin.",
    overview: "Bu ELK 4901E/4902E sayfası deneysel çevrimi kapatır: benzetim izi ve ölçülen CSV'yi alır, uyumlarını sayısallaştırır (hata, korelasyon, uyum) ve malzeme listeli biçimlendirilmiş bir LaTeX rapor iskeleti üretir. Modelin sayısal kanıt olmadan doğrulandığını iddia etme problemini çözer. ELKE_LS'de grup laboratuvar çalışmasını denetlenebilir kanıta dönüştürür.",
    inputs: [
      { name: "experiment_title", desc: "Laboratuvar deneyi başlığı metni (birimsiz), örn. RC Transient Lab" },
      { name: "course_code", desc: "Ders kodu metni, örn. ELK 4901E (birimsiz)" },
      { name: "sim_trace", desc: "Benzetim izi nesnesi {x:[...], y:[...]}: bağımsız/bağımlı örnekler" },
      { name: "measured_csv", desc: "Başlık satırlı time,value CSV metni olarak ölçülen veri; sütunlar sim_trace x ile hizalanmalıdır" },
      { name: "bom", desc: "Malzeme listesi {ref, description, qty} bileşen satırı başına" }
    ],
    outputs: [
      "Osiloskop/grafik: benzetim ölçülen izler üst üste ve artık (hata) izi",
      "Metrikler: RMSE/MAE, en büyük mutlak hata, korelasyon katsayısı, eşleşen nokta sayısı",
      "Sembolik: derlemeye hazır LaTeX rapor kaynağı (başlık, ders, BOM tablosu, sonuç özeti)",
      "Fizik Doğrulama: eşleşen örnek sayıları, monoton x, NaN yok, BOM miktarları pozitif"
    ],
    equations: [
      "Artık: e_i = y_meas,i - y_sim,i (y ile aynı birim)",
      "RMSE = sqrt(mean(e_i^2)); MAE = mean(|e_i|)",
      "Korelasyon: r = cov(y_meas,y_sim)/(sigma_meas*sigma_sim) (birimsiz, -1..1)",
      "Bağıl hata: 100 * e_i / y_sim,i (%), y_sim sıfıra yakın değilse"
    ],
    tryThis: "measured_csv içindeki bir değeri bozun (örn. t=0,2'de 0,628 -> 0,90): RMSE ve en büyük hata fırlar ama korelasyon neredeyse kıpırdamaz; laboratuvar raporunda bu yüzden yalnızca r değil artıklar da gerekir."
  }
},

"/api/e/electives/digital-protection": {
  en: {
    tagline: "Digital distance (mho) and differential relays: operating zones and bias restraint.",
    overview: "This ELK 415E page solves the protection-engineering problem of tripping a faulted line/transformer fast, while not tripping on load or an external fault. The mho characteristic maps measured impedance Z=V/I to zones along the line; the differential characteristic compares currents entering/leaving a protected zone with a percentage-bias restraint. Together they are the core algorithms of modern numerical relays in ELKE_LS.",
    inputs: [
      { name: "line_length_km", desc: "Protected line length in kilometres (km)" },
      { name: "z_line_ohm", desc: "Line impedance [R,X] in ohms (ohm); magnitude |Z_line| sets zone reaches" },
      { name: "fault_impedance_ohm", desc: "Fault impedance [R,X] in ohms (ohm); moves the apparent impedance seen by the relay" },
      { name: "i_diff_a", desc: "Differential current |I1+I2| in amperes (A)" },
      { name: "i_bias_a", desc: "Restraint/bias current (through current) in amperes (A); slope = I_diff/I_bias at trip boundary" }
    ],
    outputs: [
      "Heatmap/chart: R-X plane with mho circles (Zone1/2/3) and the apparent-impedance point for the fault",
      "Metrics: apparent Z (ohm and % of line), zone decision, differential operate/restrain verdict and margin",
      "Symbolic: mho circle equation |Z - Z_r/2| <= |Z_r/2| and percentage-bias line I_diff = k*I_bias",
      "Physics Verification: fault inside/outside line, bias slope 0..1 as fraction, pickup thresholds respected"
    ],
    equations: [
      "Apparent impedance: Z_app = V_fault / I_fault (ohm, complex R+jX)",
      "Mho reach (Zone n): Z_r,n = n * Z_line (n approx 0.8 Zone1, 1.2 Zone2); operate if |Z_app - Z_r/2| <= |Z_r/2|",
      "Distance along line: d% = 100 * Re/Im projection of Z_app onto Z_line direction (%)",
      "Differential operate: I_diff > k * I_bias + I_pickup (A); restrain otherwise",
      "Bias ratio at boundary: I_diff/I_bias = k (dimensionless slope, typically 0.2-0.5)"
    ],
    tryThis: "Increase fault_impedance_ohm R from 5 to 40 ohm: the R-X point walks right and exits the Zone-1 mho circle — the relay still sees it in Zone 2, but with longer delay."
  },
  tr: {
    tagline: "Sayısal mesafe (mho) ve diferansiyel röleler: çalışma bölgeleri ve bias frenleme.",
    overview: "Bu ELK 415E sayfası koruma mühendisliği problemini çözer: arızalı hattı/transformatörü hızlı açarken yükte veya dış arızada açmama. Mho karakteristiği ölçülen Z=V/I empedansını hat boyunca bölgelere eşler; diferansiyel karakteristiği korunan bölgeye giren/çıkan akımları yüzde-bias frenlemeyle karşılaştırır. Birlikte ELKE_LS'deki modern sayısal rölelerin çekirdek algoritmalarıdır.",
    inputs: [
      { name: "line_length_km", desc: "Korunan hat uzunluğu (kilometre, km)" },
      { name: "z_line_ohm", desc: "Hat empedansı [R,X] (ohm); |Z_line| büyüklüğü bölge erişimlerini belirler" },
      { name: "fault_impedance_ohm", desc: "Arıza empedansı [R,X] (ohm); rölenin gördüğü görünür empedansı kaydırır" },
      { name: "i_diff_a", desc: "Diferansiyel akım |I1+I2| (amper, A)" },
      { name: "i_bias_a", desc: "Frenleme/bias akımı (boyuna akım) (amper, A); açma sınırında eğim = I_diff/I_bias" }
    ],
    outputs: [
      "Isı Haritası/grafik: mho çemberleriyle (Zone1/2/3) R-X düzlemi ve arıza için görünür empedans noktası",
      "Metrikler: görünür Z (ohm ve hattın %'si), bölge kararı, diferansiyel çalışma/fren kararı ve payı",
      "Sembolik: mho çemberi denklemi |Z - Z_r/2| <= |Z_r/2| ve yüzde-bias doğrusu I_diff = k*I_bias",
      "Fizik Doğrulama: arıza hat içinde/dışında, bias eğimi kesir olarak 0..1, açma eşikleri sağlanmış"
    ],
    equations: [
      "Görünür empedans: Z_app = V_fault / I_fault (ohm, R+jX karmaşık)",
      "Mho erişimi (Zone n): Z_r,n = n * Z_line (n yaklaşık 0,8 Zone1, 1,2 Zone2); çalışma koşulu |Z_app - Z_r/2| <= |Z_r/2|",
      "Hat boyunca uzaklık: d% = Z_app'ın Z_line yönüne izdüşümünün %'si (%)",
      "Diferansiyel çalışma: I_diff > k * I_bias + I_pickup (A); aksi hâlde frenleme",
      "Sınırda bias oranı: I_diff/I_bias = k (birimsiz eğim, tipik 0,2-0,5)"
    ],
    tryThis: "fault_impedance_ohm R değerini 5'ten 40 ohm'a çıkarın: R-X noktası sağa yürür ve Zone-1 mho çemberinden çıkar; röle arızayı hâlâ Zone 2'de görür ama daha uzun gecikmeyle."
  }
},

"/api/e/electives/ev-drive-cycle": {
  en: {
    tagline: "EV drive cycle: tractive power, energy per cycle, and battery state-of-charge drain.",
    overview: "This ELK 428E/488E page solves the electric-vehicle problem of how much energy a given speed profile demands from the battery and what power the motor must deliver. It integrates tractive force (aerodynamic drag, rolling resistance, acceleration, grade) over the cycle to get kWh and depth of discharge. In ELKE_LS it links vehicle dynamics to motor sizing and battery capacity choices.",
    inputs: [
      { name: "time_s", desc: "Drive-cycle time samples in seconds (s), ascending" },
      { name: "speed_kmh", desc: "Vehicle speed samples in kilometres per hour (km/h), same length as time_s" },
      { name: "vehicle_mass_kg", desc: "Vehicle mass in kilograms (kg) (incl. payload/rotating-mass factor handled by model)" },
      { name: "battery_capacity_kwh", desc: "Usable battery capacity in kilowatt-hours (kWh) for SOC/range estimate" }
    ],
    outputs: [
      "Oscilloscope: speed profile, tractive force/power vs time, motor power envelope",
      "Metrics: total tractive energy (kWh), mean/max power (kW), SOC drop (%), estimated range factor",
      "Symbolic: tractive-force decomposition F = F_aero + F_roll + F_accel + F_grade",
      "Physics Verification: time strictly increasing, arrays equal length, energy >= 0, SOC within [0,100]%"
    ],
    equations: [
      "Aero drag: F_aero = 0.5 * rho * Cd * A * v^2 (N), v in m/s (speed_kmh/3.6)",
      "Rolling: F_roll = Crr * m * g * cos(theta) (N); grade: F_grade = m*g*sin(theta) (N)",
      "Acceleration: F_accel = m_eff * dv/dt (N), m_eff = 1.05*m approx (rotating mass)",
      "Tractive power: P = F * v (W); cycle energy E = integral(P dt) / 3.6e6 (kWh)",
      "SOC drop: dSOC% = 100 * E_regen-adjusted / battery_capacity_kwh (%)"
    ],
    tryThis: "Raise vehicle_mass_kg from 1500 to 2000: total energy and peak power climb roughly in proportion, but SOC drop grows faster at low speed where rolling/accel dominate over aero drag."
  },
  tr: {
    tagline: "Elektrikli araç sürüş çevrimi: çekiş gücü, çevrim başına enerji ve batarya şarj tüketimi.",
    overview: "Bu ELK 428E/488E sayfası elektrikli aracın verilen hız profilinin bataryadan ne kadar enerji istediği ve motorun ne güç sağlaması gerektiği problemini çözer. Çekiş kuvvetini (aerodinamik sürükleme, yuvarlanma direnci, ivme, eğim) çevrim boyunca bütünleştirerek kWh ve şarj derinliği elde eder. ELKE_LS'de araç dinamiğini motor boyutlandırma ve batarya kapasitesi seçimlerine bağlar.",
    inputs: [
      { name: "time_s", desc: "Sürüş çevrimi zaman örnekleri (saniye, s), artan sırada" },
      { name: "speed_kmh", desc: "Araç hızı örnekleri (kilometre/saat, km/h), time_s ile aynı uzunlukta" },
      { name: "vehicle_mass_kg", desc: "Araç kütlesi (kilogram, kg) (yük/dönen kütle faktörü modelde işlenir)" },
      { name: "battery_capacity_kwh", desc: "SOC/menzil tahmini için kullanılabilir batarya kapasitesi (kilovatsaat, kWh)" }
    ],
    outputs: [
      "Osiloskop: hız profili, zamana göre çekiş kuvveti/gücü, motor güç zarfı",
      "Metrikler: toplam çekiş enerjisi (kWh), ortalama/en büyük güç (kW), SOC düşüşü (%), tahmini menzil faktörü",
      "Sembolik: çekiş kuvveti ayrışımı F = F_aero + F_roll + F_accel + F_grade",
      "Fizik Doğrulama: zaman kesin artan, diziler eşit uzunlukta, enerji >= 0, SOC [0,100]% içinde"
    ],
    equations: [
      "Aero sürükleme: F_aero = 0.5 * rho * Cd * A * v^2 (N), v m/s (speed_kmh/3.6)",
      "Yuvarlanma: F_roll = Crr * m * g * cos(theta) (N); eğim: F_grade = m*g*sin(theta) (N)",
      "İvme: F_accel = m_eff * dv/dt (N), m_eff yaklaşık 1.05*m (dönen kütle)",
      "Çekiş gücü: P = F * v (W); çevrim enerjisi E = integral(P dt) / 3.6e6 (kWh)",
      "SOC düşüşü: dSOC% = 100 * E (rejenerasyon düzeltmeli) / battery_capacity_kwh (%)"
    ],
    tryThis: "vehicle_mass_kg değerini 1500'den 2000'e çıkarın: toplam enerji ve tepe güç kabaca orantılı artar; ancak düşük hızda yuvarlanma/ivme aero sürüklemeye baskın geldiği için SOC düşüşü daha hızlı büyür."
  }
},

"/api/e/electives/power-quality": {
  en: {
    tagline: "Power quality: harmonic spectrum, THD, and IEEE 519 individual/total distortion limits.",
    overview: "This ELK 495 page solves the power-quality problem of whether a nonlinear load's current harmonics are acceptable at the point of common coupling. Given percent harmonics it computes voltage/current THD and checks each order against IEEE 519 limits (tighter for higher orders and weaker grids). It is where ELKE_LS harmonic theory becomes a compliance verdict a utility engineer would sign.",
    inputs: [
      { name: "harmonic_spectrum_pct", desc: "Harmonic magnitudes as percent object {order: pct-of-fundamental}, e.g. {\"5\": 3.0} means 5th = 3% of fundamental" },
      { name: "fundamental_v", desc: "Fundamental voltage in volts (V, RMS); for scaling harmonic voltages if needed" },
      { name: "thd_limit_pct", desc: "Applicable THD limit in percent (%) (IEEE 519 total distortion limit for the bus class)" }
    ],
    outputs: [
      "Oscilloscope/chart: harmonic bar spectrum (orders vs %) with IEEE 519 per-order limit lines",
      "Metrics: THD% (RSS of harmonics), largest individual harmonic, pass/fail vs thd_limit_pct and per-order limits",
      "Symbolic: THD = sqrt(sum(Vh^2))/V1 and TDD = sqrt(sum(Ih^2))/I_L (load current, not demand peak)",
      "Physics Verification: harmonics non-negative, THD by RSS (not arithmetic sum), dominant order identified"
    ],
    equations: [
      "THD (voltage/current): THD% = 100 * sqrt(sum_{h>=2} X_h^2) / X_1 (%)",
      "IEEE 519 TDD: TDD% = 100 * sqrt(sum Ih^2) / I_L (I_L = max demand load current in A)",
      "Example RSS: sqrt(4.5^2+3.0^2+2.0^2+0.8^2) = 5.82% (> 5% limit, so FAIL on THD alone)",
      "Limit trend: individual harmonic limits tighten as order rises (e.g. ~4% at h<11 down to <1% at h>=35)"
    ],
    tryThis: "Add a 5th harmonic entry \"5\": 6.0 alongside the defaults: THD jumps past thd_limit_pct=5 and the 5th-order bar itself breaches its individual IEEE 519 limit — two different failures."
  },
  tr: {
    tagline: "Güç kalitesi: harmonik spektrum, THD ve IEEE 519 bireysel/toplam bozulma sınırları.",
    overview: "Bu ELK 495 sayfası doğrusal olmayan yükün akım harmoniklerinin ortak bağlantı noktasında kabul edilebilir olup olmadığı güç kalitesi problemini çözer. Yüzde harmonikler verildiğinde gerilim/akım THD'sini hesaplar ve her mertebeyi IEEE 519 sınırlarına göre denetler (yüksek mertebeler ve zayıf şebekelerde daha sıkı). ELKE_LS harmonik kuramının şebeke mühendisinin imzalayacağı bir uygunluk hükmüne dönüştüğü yerdir.",
    inputs: [
      { name: "harmonic_spectrum_pct", desc: "Harmonik büyüklükleri yüzde nesnesi {mertebe: temelin %'si}, örn. {\"5\": 3.0} 5. mertebe = temelin %3'ü demektir" },
      { name: "fundamental_v", desc: "Temel gerilim (volt, V RMS); gerekirse harmonik gerilimleri ölçeklemek için" },
      { name: "thd_limit_pct", desc: "Uygulanabilir THD sınırı (yüzde, %) (bara sınıfı için IEEE 519 toplam bozulma sınırı)" }
    ],
    outputs: [
      "Osiloskop/grafik: IEEE 519 mertebe-başı sınır doğrularıyla harmonik çubuk spektrumu (mertebe-% )",
      "Metrikler: THD% (harmoniklerin RSS'i), en büyük bireysel harmonik, thd_limit_pct ve mertebe-başı sınırlara göre geçti/kaldı",
      "Sembolik: THD = sqrt(sum(Vh^2))/V1 ve TDD = sqrt(sum(Ih^2))/I_L (yük akımı, talep tepesi değil)",
      "Fizik Doğrulama: harmonikler negatif değil, THD RSS ile (aritmetik toplam değil), baskın mertebe belirlenmiş"
    ],
    equations: [
      "THD (gerilim/akım): THD% = 100 * sqrt(sum_{h>=2} X_h^2) / X_1 (%)",
      "IEEE 519 TDD: TDD% = 100 * sqrt(sum Ih^2) / I_L (I_L = en büyük talep yük akımı, A)",
      "Örnek RSS: sqrt(4.5^2+3.0^2+2.0^2+0.8^2) = 5.82% (> %5 sınırı, yalnızca THD'den KALDI)",
      "Sınır eğilimi: bireysel harmonik sınırları mertebe arttıkça sıkılaşır (örn. h<11'de ~%4, h>=35'te <%1)"
    ],
    tryThis: "Varsayılanların yanına \"5\": 6.0 beşinci harmonik girdisi ekleyin: THD thd_limit_pct=5 sınırını aşar ve 5. mertebe çubuğunun kendisi de bireysel IEEE 519 sınırını ihlal eder; iki farklı başarısızlık."
  }
}

});

