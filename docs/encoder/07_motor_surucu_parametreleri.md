# Midea M7 Pro — Motor Sürme & Hız Parametreleri

## 📌 Mimari Özeti

```
Navigation Stack (clean_robotic)
        │
        │  SendSpeedTask / SendRobotSpeedTask
        │  sendTurn (CMcuOperator)
        ▼
    MCU (STM32 veya benzeri)   ← UART /dev/ttyS2, 115200 baud
        │
        │  PID hız kontrolü (MCU dahili)
        ▼
  Sol Motor ─── Encoder (m_detaleftwheelcount)
  Sağ Motor ─── Encoder (m_detarightwheelcount)
```

> ⚠️ **Önemli**: Motor gücü (PWM, akım) doğrudan navigation yazılımından değil,
> **MCU'nun dahili PID kontrolcüsünden** yönetilir.
> Navigation yazılımı MCU'ya sadece **lineer + açısal hız** (mm/s + mrad/s) gönderir.

---

## ⚡ Hız Limitleri (config.ini — DWA Planlayıcısından)

### Lineer Hız

```ini
# config.ini satır 368-369
dwa_min_line_speed_mms = 100     # minimum lineer hız: 100 mm/s = 0.10 m/s
dwa_max_line_speed_mms = 300     # maksimum lineer hız: 300 mm/s = 0.30 m/s
dwa_line_speed_resolution = 20   # hız adımı: 20 mm/s = 0.02 m/s
```

### Açısal Hız

```ini
# config.ini satır 370-371
dwa_min_angle_speed_mrads = -1000   # minimum dönüş: -1000 mrad/s = -57.3 °/s
dwa_max_angle_speed_mrads =  1000   # maksimum dönüş: +1000 mrad/s = +57.3 °/s
dwa_angle_speed_resolution = 100    # dönüş adımı: 100 mrad/s = 5.73 °/s
```

### İvme Limitleri

```ini
# config.ini satır 372-373
dwa_line_acc_mmss  = 1000    # lineer ivme: 1000 mm/s² = 1.0 m/s²
dwa_angle_acc_mradss = 12000 # açısal ivme: 12000 mrad/s² = 12.0 rad/s²
```

### ROS2 Karşılığı

| config.ini | Değer | ROS2 Parametresi |
|---|---|---|
| `dwa_max_line_speed_mms=300` | **0.30 m/s** | `max_vel_x` |
| `dwa_min_line_speed_mms=100` | **0.10 m/s** | alt sınır referansı |
| `dwa_max_angle_speed_mrads=1000` | **1.0 rad/s** | `max_vel_theta` |
| `dwa_line_acc_mmss=1000` | **1.0 m/s²** | `acc_lim_x` |
| `dwa_angle_acc_mradss=12000` | **12.0 rad/s²** | `acc_lim_theta` |

---

## 🎛️ Motor Sürücü Paketi (MCU Haberleşmesi)

### Komut Fonksiyonları (CMcuOperator — binary analizi)

```
SendSpeedTask        → Navigasyon hız komutu gönder (lineer + açısal)
SendRobotSpeedTask   → Robot hız görevi gönder
sendTurn             → Dönüş açısı gönder
SetTurnTask          → Dönüş görevi ayarla
```

### sendTurn Logu

```
%s - degree = %f in CMcuOperator::sendTurn(), transport %d
```
→ Dönüş açısı derece cinsinden MCU'ya gönderilir.

### Hız Görev Logu

```
%s - SendSpeedTask new ID: %d
%s::[%s][%d] - first set speed, v_left_wheel=%.3f, v_right_wheel=%.3f, task_id=%d
```
→ Sol ve sağ tekerlek hızları **m/s cinsinden** görev olarak gönderilir.

---

## 📊 MCU Telemetri Verileri (Heartbeat Paketi)

Binary'den çıkarılan MCU durum log formatı:

```
TaskID=%d, sendID=%d, recvcount=%d,
walkstate=%d,       ← yürüme durumu
sideState=%d,       ← yan fırça durumu
version=%d,
battStat=%d,        ← pil durumu
McuADv=%d,          ← MCU ADC voltaj ölçümü
McuADa=%d,          ← MCU ADC akım ölçümü (motor akımı!)
battery=%d,         ← batarya yüzdesi
wheelL=%d,          ← sol tekerlek encoder sayacı
wheelR=%d,          ← sağ tekerlek encoder sayacı
bldcMotorUnderload=%d, ← BLDC motor aşırı yük durumu
Algorithm=%d,
Ultrasonic=%d,
robotType=%d,
robotStatus=%d,
isOncharge=%d,      ← şarjda mı?
71value=%d,
73value=%d
```

**Motor akımı** `McuADa` alanından okunuyor — bu değer analog-dijital çevirici ölçümü.

---

## 🔋 Motor Akımı (Current) — Telemetri

```
%s - Current, lWheel: %u, rWheel: %u, lSideBrush: %u, rSideBrush: %u,
     mainBrush: %u, vibMop: %u, BLDCMotor: %u
```

| Alan | Açıklama |
|---|---|
| `lWheel` | Sol tekerlek motor akımı (ham ADC birimi) |
| `rWheel` | Sağ tekerlek motor akımı |
| `lSideBrush` | Sol yan fırça akımı (M7 Pro'da yok) |
| `rSideBrush` | Sağ yan fırça akımı |
| `mainBrush` | Ana fırça akımı |
| `vibMop` | Titreşimli paspas akımı |
| `BLDCMotor` | BLDC fırçasız motor akımı |

> 💡 **M7 Pro'da yalnızca `lWheel`, `rWheel`, `mainBrush` geçerli.**
> Yan fırça ve paspas modeli bağlı olabilir ya da olmayabilir.

---

## 🧲 Motor Tipleri

```
bldcMotorUnderload=%d    ← BLDC (Brushless DC) motor aşırı yük
```

- **Tekerlek motorları**: BLDC (fırçasız DC) — MCU dahili FOC/PID ile kontrol
- **Ana fırça motoru**: DC veya BLDC — kendi akım sensörü ile izleniyor

---

## 🔄 Stuck Detection — PWM Farkı İzleme

Sistem sıkışma (stuck) tespiti için **sol-sağ motor PWM farkını** izler:

```
ad_left:[%d],         ← sol motor ADC (analog güç seviyesi)
ad_right:[%d],        ← sağ motor ADC
l_pwm_win_cnt:[%d],   ← sol PWM pencere sayacı
r_pwm_win_cnt:[%d],   ← sağ PWM pencere sayacı
l_pwm_diff:[%.3f],    ← sol motor PWM farkı (beklenen - gerçek)
r_pwm_diff:[%.3f]     ← sağ motor PWM farkı
```

> 🔑 **Önemli**: `l_pwm_diff` / `r_pwm_diff` değerleri robotun
> motor gücünü ne kadar **aktif olarak düzelttiğini** gösterir.
> Sıfıra yakın = düzgün gidiş, büyük fark = kayma veya sıkışma.

---

## 🎯 Hareket Tipleri (Navigation Task Types)

```
ENavigationFoward  → Nokta-nokta navigasyon (DWA kullanır)
ECoverageFoward    → Alan temizleme hareketi
EForwardWall       → Duvar takibi (zig-zag)
ETurnLeft          → Sola dönüş (encoder tabanlı)
ETurnRight         → Sağa dönüş (encoder tabanlı)
EArroundBarrier    → Engel çevirme
EGotoCharge        → Şarj istasyonuna git
ELeaveCharge       → Şarj istasyonundan ayrıl
EOriginTurn        → Başlangıç orientasyonu
EOriginTurnCharge  → Şarj öncesi orientasyon
ELittleAreaFoward  → Küçük alan hareketi
```

### Hareket Parametreleri

```
ENavigationFoward → nav_type=%d, min_stop_dist=%d, max_side_dist=%d
ETurnLeft/Right   → angel=%d (derece)
```

---

## 🚦 IOT Hız Seviyesi

```
[IOT MCU]: set fan=%d, water=%d, walkspeed=%d
%s state=%d, fan=%d, water=%d, walkspeed=%d, volume=%d, battery=%d
```

**`walkspeed`** — Kullanıcının uygulama üzerinden seçtiği hız seviyesi:
- Değer aralığı: Muhtemelen 0-2 veya 0-3 (yavaş/normal/hızlı)
- Bu değer navigation yazılımına iletilerek DWA parametrelerini modifiye edebilir

---

## 🖥️ CPU Frekans Yönetimi (Motor yüküyle ilgili)

```bash
# Normal çalışma:
echo interactive > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
echo 1296000 > /sys/devices/system/cpu/cpu0/cpufreq/scaling_setspeed

# Düşük güç modu:
echo userspace > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
echo 408000 > /sys/devices/system/cpu/cpu0/cpufreq/scaling_setspeed
```

→ Navigasyon sırasında CPU **1.296 GHz** frekansında çalışır.

---

## 📐 ROS2 ESP32/Motor Kontrol İçin Özet

```yaml
# Tekerlek hız limitleri (config.ini DWA değerlerinden)
motor_control:
  max_linear_speed:   0.30    # m/s  (dwa_max_line_speed_mms=300)
  min_linear_speed:   0.10    # m/s  (dwa_min_line_speed_mms=100)
  max_angular_speed:  1.0     # rad/s (dwa_max_angle_speed_mrads=1000)
  min_angular_speed: -1.0     # rad/s (dwa_min_angle_speed_mrads=-1000)
  linear_accel:       1.0     # m/s² (dwa_line_acc_mmss=1000)
  angular_accel:      12.0    # rad/s² (dwa_angle_acc_mradss=12000)
  
  # Tekerlek geometrisi (encoder hesabı için)
  wheel_separation:   0.2342  # m (m7_wheel_distance)
  wheel_radius:       0.036   # m (tahmini)
  meters_per_pulse:   0.000095  # m/pulse (m7_mcu_miles_per_left)
```

> ⚠️ **Gerçek PWM değerleri**: Motor PWM'i MCU'nun dahili PID kontrolcüsü ayarlar.
> Navigation yazılımı sadece **hedef hızı** (mm/s) MCU'ya gönderir.
> Gerçek motor PWM duty cycle değerlerini görmek için MCU firmware gerekir.
