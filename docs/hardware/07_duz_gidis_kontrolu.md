# Midea M7 Pro — Düz Gidiş Kontrol Sistemi

> **Kaynak**: Binary string analizi (`clean_robotic.strings.demangled.txt`) + `/oem/product/config.ini`  
> **Yöntem**: Reverse engineering — `CMotionControl`, `StuckIdentify`, `DWA` modülleri

---

## 📌 Genel Mimari

M7 Pro'da düz gidiş **tek bir mekanizmayla değil, iç içe geçmiş 4 katmanlı** bir kontrol sistemiyle sağlanır.

```
┌────────────────────────────────────────────────────────┐
│  Katman 4: SLAM Geri Beslemesi (uzun vadeli drift)      │
│    line_vel_slam vs line_vel_encoder                    │
├────────────────────────────────────────────────────────┤
│  Katman 3: Encoder / Gyro Çapraz Kontrol                │
│    angle_vel_encoder vs angle_vel_gyro                  │
├────────────────────────────────────────────────────────┤
│  Katman 2: MotionStaight() — Gyro Yaw Düzeltmesi        │
│    up_yawdegree × dwa_ctr_k1/k2                         │
├────────────────────────────────────────────────────────┤
│  Katman 1: MCU Dahili PID (donanım seviyesi, ~10ms)     │
│    SendSpeedTask(v_left_wheel, v_right_wheel)           │
└────────────────────────────────────────────────────────┘
```

---

## 🔴 Katman 1 — MCU Dahili PID

### Nasıl Çalışır?

Navigation yazılımı, MCU'ya **hedef tekerlek hızlarını** gönderir — PWM'e hiç dokunmaz.  
MCU, kendi dahili PID kontrolcüsüyle her motor için gerçek PWM'i hesaplar.

```
Navigation CPU                  MCU (STM32 vb.)
─────────────────────────────   ────────────────────────
SendSpeedTask()              →  PID(v_hedef_left)  → PWM_left
  v_left_wheel  = 0.25 m/s      PID(v_hedef_right) → PWM_right
  v_right_wheel = 0.25 m/s
  task_id       = 42
```

**Log kanıtı:**
```
%s::[%s][%d] - first set speed, v_left_wheel=%.3f, v_right_wheel=%.3f, task_id=%d
```

### Stuck Detection Gözlemi

MCU, motor başarısız olduğunda ADC ölçümü ve PWM farkını raporlar:

```
ad_left:[%d]         ← sol motor ADC güç seviyesi
ad_right:[%d]        ← sağ motor ADC güç seviyesi
l_pwm_diff:[%.3f]    ← sol PID düzeltme miktarı
r_pwm_diff:[%.3f]    ← sağ PID düzeltme miktarı
```

> 💡 `l_pwm_diff ≈ r_pwm_diff ≈ 0` → motor eşit çalışıyor  
> `l_pwm_diff >> r_pwm_diff` → sol taraf kayıyor/dirençli

---

## 🟡 Katman 2 — `CMotionControl::MotionStaight()` (Yaw Düzeltme)

### Fonksiyonlar

```cpp
// Binary'den tespit edilen iki düz gidiş fonksiyonu:
CMotionControl::MotionStaight(LocalPlanMap const&)      // temel
CMotionControl::MotionStaight02(LocalPlanMap const&)    // gelişmiş versiyon
```

### Algoritma (Pseudo-code)

```python
# Görev başlangıcında:
target_yaw = current_yaw  # up_yawdegree'den al — referans açı

# Her MCU heartbeat döngüsünde (50Hz):
current_yaw = up_yawdegree / SCALE_FACTOR  # ölçek: ×100 veya ×1000

yaw_error = target_yaw - current_yaw        # açısal sapma
d_yaw_error = yaw_error - prev_yaw_error    # türev terimi

# dwa_ctr_k katsayılarıyla düzeltme:
omega_correction = k1 * yaw_error + k2 * d_yaw_error

# MCU'ya gönderilecek komut:
v_linear  = dwa_max_line_speed   # 300 mm/s = 0.30 m/s
v_angular = omega_correction     # pozitif = sola, negatif = sağa dön
```

### Katsayılar (`config.ini`)

```ini
dwa_ctr_k1 = 0.2   # yaw hata (P) kazancı
dwa_ctr_k2 = 0.1   # yaw hata türevi (D) kazancı
dwa_ctr_k3 = 0.5   # gyro ağırlığı (füzyon)
dwa_ctr_k4 = 2.0   # encoder ağırlığı (füzyon)
```

> 📐 **k4 > k3** → Sistem düz gidişte **encoder'a daha çok güveniyor**, dönüşlerde gyro öne çıkıyor.

### ENavigationForward Log

```
%s - ENavigationFoward
  oOdoStart(%.2lf, %.2lf)     ← başlangıç odometri pozisyonu
  m_oEndOdo(%.2lf ,%.2lf)     ← hedef odometri pozisyonu
  taskID=%d
  nav_type=%d
  min_stop_dist=%d             ← hedefe durma mesafesi (mm)
  max_side_dist=%d             ← maksimum yan sapma toleransı (mm)
```

---

## 🟢 Katman 3 — Encoder / Gyro Çapraz Kontrol

### Karşılaştırma Mantığı

Her döngüde iki bağımsız açısal hız hesaplanır ve karşılaştırılır:

```
angle_vel_encoder  = (delta_right - delta_left) / wheelbase / dt
angle_vel_gyro     = d(up_yawdegree) / dt

fark = |angle_vel_encoder - angle_vel_gyro|
```

| Durum | Belirti | Anlamı |
|---|---|---|
| `fark ≈ 0` | Normal | Her şey yolunda |
| `angle_vel_encoder >> angle_vel_gyro` | Tekerlek dönüyor ama robot dönmüyor | Zemin kayması |
| `angle_vel_gyro >> angle_vel_encoder` | Robot dönüyor ama encoder yakalamıyor | Encoder hatası |

**Log formatı** (StuckDetection):
```
stuck_status_diffvel:[%u]
line_vel_slam:[%.3f]
line_vel_encoder:[%.3f]
angle_vel_gyro:[%.3f]
angle_vel_encoder:[%.3f]
l_pwm_win_cnt:[%d]   r_pwm_win_cnt:[%d]
l_pwm_diff:[%.3f]    r_pwm_diff:[%.3f]
```

### M7 Platformu Özel Konfigürasyonu

```
StuckIdentify::M7_Platform
DifferentVelocity::InitializeForM7()
```

M7 için stuck detection eşikleri binary'de hard-coded — config.ini'de görünmüyor, MCU firmware analizi gerekir.

**4 Paralel Stuck Detection Modülü:**

```
StuckIdentifyICP::Start              ← Lidar ICP tabanlı
StuckIdentifyDifferentVelocity::Start ← Encoder/Gyro fark tabanlı ← DÜZ GİDİŞ
StuckIdentifyAttitudeAngle::Start    ← IMU eğim tabanlı (imu_gyro_roll/pitch)
StuckIdentifyStuckSubmap::Start      ← Harita tabanlı
```

---

## 🔵 Katman 4 — SLAM Uzun Vadeli Drift Kontrolü

### Çalışma Prensibi

Lidar tabanlı SLAM, lidar ile gerçek konumu bağımsız olarak hesaplar.  
Encoder odometrisi zamanla **sürüklenir (drift)**; SLAM bunu kapatır.

```
SlamOdomPose:
  x, y, theta   ← SLAM'dan (lidar referanslı gerçek konum)
  vx, vy, vtheta ← SLAM'dan türetilen hız
```

```
line_vel_slam > eşik   &&   line_vel_encoder ≈ 0
  → Tekerlek kayması tespit → SlipJam bildirimi
  → MSG_ERROR_SLIPJAM / MSG_RECOVER_SLIPJAM
```

**Slip yönetimi:**
```
CleanModelCtrl - slip too long(%lfmm)       ← toplam kayma mesafesi
CleanModelCtrl - slip2 too long(%lfmm:...)  ← çift kayma tespiti
CSlipReason = %d                            ← kayma nedeni kodu
```

---

## 🔄 `TrajFollow` — Gelişmiş Yol Takibi

Nokta-nokta navigasyonda `clean_robot::motion_plan::TrajFollow` sınıfı devreye girer:

```cpp
TrajFollow::Start()
TrajFollow::Stop()
TrajFollow::_init

// Hedef değişimi:
"target change: current_pose (%.2f, %.2f), change_pose (%.2f, %.2f), next_target_index: %d"
```

`CSideWalker` ile entegre:
```
CSideWalker::%s - trajectory follow out area, go forward
CSideWalker::%s - EForwardWall
```

---

## 📐 ROS2 Karşılığı — DWB Local Planner Ayarları

```yaml
# nav2_params.yaml — controller_server
controller_server:
  ros__parameters:
    FollowPath:
      plugin: "dwb_core::DWBLocalPlanner"

      # Düz gidiş için heading koruması
      # dwa_ctr_k1=0.2, k2=0.1 → yaw düzeltme agresifliği
      GoalHeading.scale:   0.8   # dwa_weight_goal_head
      PathAlign.scale:     1.0   # dwa_weight_center_head (düz tutma!)
      BaseObstacle.scale:  0.8   # dwa_weight_obstacle_dist

      # Hız limitleri (düz gidişte kullanılan)
      max_vel_x:      0.30    # dwa_max_line_speed_mms=300
      min_vel_x:      0.10    # dwa_min_line_speed_mms=100
      max_vel_theta:  1.0     # dwa_max_angle_speed_mrads=1000
      acc_lim_x:      1.0     # dwa_line_acc_mmss=1000
      acc_lim_theta: 12.0     # dwa_angle_acc_mradss=12000

      # Simülasyon (drift'i yakalamak için)
      sim_time:           1.0    # dwa_predict_time_length
      sim_granularity:    0.05   # dwa_predict_intervel
```

### `robot_localization` — Encoder + Gyro Füzyon

Orijinal sistemdeki katman 2/3'ü ROS2'de `robot_localization` paketi karşılar:

```yaml
ekf_node:
  ros__parameters:
    frequency: 50.0       # mcu_interval=20ms → 50Hz

    odom0: /odom          # encoder odometrisi
    odom0_config: [true, true, false,
                   false, false, true,   # x, y, yaw
                   true, false, false,
                   false, false, true,   # vx, vtheta
                   false, false, false]

    imu0: /imu            # up_yawdegree → yaw
    imu0_config: [false, false, false,
                  false, false, true,    # yaw orientation
                  false, false, false,
                  false, false, true,    # yaw rate
                  false, false, false]

    # k3/k4 oranı → process noise ayarı
    # k4=2.0 >> k3=0.5 → encoder'a daha fazla güven
    process_noise_covariance: [0.005, 0, 0, 0, 0, 0,
                                0, 0.005, 0, 0, 0, 0,
                                0, 0, 0.06, 0, 0, 0,
                                0, 0, 0, 0.03, 0, 0,
                                0, 0, 0, 0, 0.03, 0,
                                0, 0, 0, 0, 0, 0.02]
```

---

## ✅ Özet Tablosu

| Katman | Mekanizma | Döngü Hızı | Kaynak | ROS2 Karşılığı |
|---|---|---|---|---|
| 1 — MCU PID | Motor PWM kontrolü | ~1000Hz (MCU) | MCU firmware | ESP32/MCU dahili |
| 2 — MotionStaight | Gyro yaw hatası × k1/k2 | 50Hz | `up_yawdegree` | `robot_localization` EKF |
| 3 — Encoder/Gyro | `angle_vel` çapraz kontrol | 50Hz | Stuck Detection | `robot_localization` EKF |
| 4 — SLAM | Uzun vadeli drift düzeltme | 6Hz (lidar) | SLAM lidar | SLAM Toolbox / AMCL |

---

## 🔗 İlgili Dosyalar

- [01_encoder_genel_bakis.md](./01_encoder_genel_bakis.md) — Encoder mimarisi
- [03_odometri_matematigi.md](./03_odometri_matematigi.md) — Kinematik denklemler
- [06_imu_sistemi.md](./06_imu_sistemi.md) — `up_yawdegree` detayları
- [05_motor_surucu_parametreleri.md](./05_motor_surucu_parametreleri.md) — `dwa_ctr_k` katsayıları
- `../ros2_config/params/nav2_params.yaml` — DWB parametreleri
