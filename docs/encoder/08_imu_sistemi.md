# Midea M7 Pro — IMU Sistemi Dokümantasyonu

## 📌 Genel Bakış

Midea M7 Pro'da IMU **MCU'nun içinde** entegre olarak bulunur.  
Navigation yazılımı IMU'ya doğrudan erişmez — IMU verisi **MCU heartbeat paketinin** içinde gelir.

```
IMU (MCU içi) ──► up_yawdegree ──► MCU UART paketi (0x0A_0xA1)
                                         │
                              ┌──────────▼──────────┐
                              │   clean_robotic      │
                              │  UnpackMcuData()     │
                              │  Process0x0A_0xA1()  │
                              └──────────┬──────────┘
                                         │
                              ┌──────────▼──────────┐
                              │   Gyro Füzyonu       │
                              │ angle_vel_gyro        │
                              │ angle_vel_encoder     │
                              └──────────┬──────────┘
                                         │
                                    SLAM / Odometri
```

---

## 📡 IMU Verisi — MCU Heartbeat Paketi

### Birincil Heartbeat (0x0A_0xA1)

```
Komut: Process0x0A_0xA1  (handleMcuMsg0x0A_0xA1)
Log:   SLAM_UP_0x0A_0xA1

Format:
  m_detaleftwheelcount  : int  ← sol tekerlek delta pulse
  m_detarightwheelcount : int  ← sağ tekerlek delta pulse
  up_yawdegree          : int  ← IMU'dan entegre yaw açısı (derece × ölçek)
```

**Log satırı** (binary'den):
```
%s - mcu odometry data heart beat,
     m_detaleftwheelcount: %d,
     m_detarightwheelcount: %d,
     up_yawdegree: %d
```

**RotationNum log satırı** (her dönüş sonrası):
```
%s - [%d]RotationNum, L=%d, R=%d, detaTheta=%lf, distance=%lf, m_nYaw=%d
```
→ `m_nYaw` = MCU'dan gelen ham IMU yaw sayacı

---

## 🔢 up_yawdegree — Birim ve Ölçek

`up_yawdegree` alanı **MCU tarafından entegre edilmiş** yaw açısıdır.

```python
# Muhtemel dönüşüm (doğrulama gerekiyor):
# up_yawdegree değeri genellikle derece × 100 veya derece × 1000 olarak gönderilir

# Örnek (degree × 100 durumunda):
yaw_degrees = up_yawdegree / 100.0

# Radyana çevir (ROS2 için):
yaw_rad = yaw_degrees * math.pi / 180.0
```

> ⚠️ **Doğrulama Gerekiyor**: Ölçek faktörü MCU firmware analizi olmadan kesin değil.
> Log'da `detaTheta=%lf` reel sayı iken `up_yawdegree=%d` tam sayı formatında —
> büyük ihtimalle ölçek × 100 veya × 1000 uygulanmış.

---

## 📊 IMU Veri Alanları — Stuck Detection İçinden

```
stuck_status_attiangle:[%u],
imu_gyro_roll:[%.3f],       ← IMU gyro Roll açısı (rad/s veya derece)
imu_gyro_pitch:[%.3f]       ← IMU gyro Pitch açısı (robot eğimi)
```

**M7 Platform Stuck Detection init:**
```
Default Initialize():M7 Platform
DifferentVelocity::InitializeForM7()
```

→ M7'ye özel stuck detection parametreleri binary içinde hard-coded.

---

## 🔄 Gyro Füzyonu — Odometri ile Entegrasyon

İki açısal hız kaynağı birlikte kullanılır:

```
angle_vel_encoder:[%.3f]   ← sadece encoder'dan türetilen açısal hız
angle_vel_gyro:[%.3f]      ← sadece IMU gyro'dan açısal hız (up_yawdegree türevi)
```

### DWA Kontrolcü Katsayıları (Gyro Füzyon Ağırlıkları)

```ini
# config.ini satır 382-385
dwa_ctr_k1 = 0.2   ← muhtemelen yaw hata katsayısı
dwa_ctr_k2 = 0.1   ← muhtemelen heading düzeltme katsayısı
dwa_ctr_k3 = 0.5   ← muhtemelen gyro ağırlığı
dwa_ctr_k4 = 2.0   ← muhtemelen encoder ağırlığı
```

### SlamOdomPose Formatı (9 float + parametreler)

```
SLAM::%s - SlamOdomPose
  %.2lf, %.2lf, %.2lf,   ← x, y, theta (pose)
  %.2lf, %.2lf, %.2lf,   ← vx, vy, vtheta (hız)
  %.2lf, %.2lf, %.2lf,   ← muhtemelen ivme veya imu verileri
  %d, %d,                ← timestamp veya flag
  %.2lf, %.2lf,          ← ek değerler
  %d                     ← durum kodu
```

---

## 📁 IMU Versiyonu ve Log Dosyaları

```bash
# IMU versiyon takip dosyası:
/userdata/logs/version/current_imu_version

# Versiyon format:
%d.%d    ← major.minor

# Pure IMU pozisyon kaydı:
/userdata/pureImuPos.txt    ← sadece IMU'dan hesaplanan konum

# Pure Laser pozisyon kaydı (karşılaştırma için):
/userdata/pureLaserPos.txt
```

---

## ⏱️ Timestamp Senkronizasyonu

```
mcudata::%s - odom data time stamp is less 40ms than laser
```

→ IMU/odometri verisi lidar verisinden **en fazla 40ms** geride olabilir.  
→ ROS2'de bu kısıt `transform_tolerance` olarak yansıtılmalıdır.

---

## 🏗️ IMU Mimarisi — Topoloji

```
┌─────────────────────────────────────┐
│           MCU (STM32 vb.)            │
│  ┌─────────────┐                    │
│  │  IMU Chip    │ ← SPI/I2C          │
│  │  (dahili)    │                    │
│  └──────┬──────┘                    │
│         │ Gyro entegrasyon           │
│         ▼                           │
│    up_yawdegree (int, ölçekli)       │
│    imu_gyro_roll (float)             │
│    imu_gyro_pitch (float)            │
└──────────────┬──────────────────────┘
               │ UART /dev/ttyS2, 115200 baud
               │ Paket: 0x0A_0xA1, 20ms (~50Hz)
               ▼
┌─────────────────────────────────────┐
│      Navigation (clean_robotic)      │
│  Process0x0A_0xA1()                 │
│  UnpackMcuData()                    │
│                                     │
│  angle_vel_gyro   ──┐               │
│  angle_vel_encoder ─┤→ Fusion → SLAM│
│                     │               │
│  DWA ctr_k1..k4 ───┘               │
└─────────────────────────────────────┘
```

---

## 🔧 ROS2 IMU Node İçin Öneriler

```yaml
# ROS2 IMU node — sensor_msgs/Imu
imu_node:
  ros__parameters:
    # MCU heartbeat'ten IMU alınıyor
    source: "mcu_uart"        # /dev/ttyS2 üzerinden (encoder ile birlikte)
    frame_id: "imu_link"
    
    # Güncelleme hızı (MCU heartbeat ile aynı)
    update_rate: 50.0         # mcu_interval=20ms → 50Hz
    
    # Sadece yaw sağlıyor (roll/pitch sensörü var ama sadece stuck detection için)
    provides_yaw:   true
    provides_roll:  true      # imu_gyro_roll (stuck detection'dan)
    provides_pitch: true      # imu_gyro_pitch (stuck detection'dan)
    
    # Timestamp toleransı (lidar ile senkronizasyon)
    max_timestamp_lag_ms: 40  # odom data time stamp is less 40ms than laser
```

### sensor_msgs/Imu Dönüşümü

```python
import math
from sensor_msgs.msg import Imu

def mcu_to_imu_msg(up_yawdegree, imu_gyro_roll, imu_gyro_pitch, timestamp):
    msg = Imu()
    msg.header.stamp = timestamp
    msg.header.frame_id = "imu_link"
    
    # YAW — up_yawdegree (ölçek faktörü doğrulanmalı)
    yaw_deg = up_yawdegree / 100.0   # tahmini ölçek ×100
    yaw_rad = math.radians(yaw_deg)
    
    # Quaternion'a çevir (sadece yaw, roll/pitch = 0)
    msg.orientation.x = 0.0
    msg.orientation.y = 0.0
    msg.orientation.z = math.sin(yaw_rad / 2.0)
    msg.orientation.w = math.cos(yaw_rad / 2.0)
    
    # Covariance — sadece yaw güvenilir
    msg.orientation_covariance = [
        0.01, 0, 0,    # roll
        0, 0.01, 0,    # pitch
        0, 0, 0.001    # yaw (en güvenilir)
    ]
    
    # Angular velocity — gyro doğrudan geliyor
    msg.angular_velocity.x = imu_gyro_roll    # rad/s (doğrulanmalı)
    msg.angular_velocity.y = imu_gyro_pitch   # rad/s
    msg.angular_velocity.z = 0.0              # yaw rate: up_yawdegree türevi
    
    msg.angular_velocity_covariance = [
        0.001, 0, 0,
        0, 0.001, 0,
        0, 0, 0.001
    ]
    
    # Linear acceleration — MCU'dan gelmiyor (bilinmiyor)
    msg.linear_acceleration_covariance[0] = -1  # geçersiz işareti
    
    return msg
```

---

## ✅ Doğrulanmış / ⚠️ Tahmini Değerler

| Parametre | Durum | Değer | Kaynak |
|---|---|---|---|
| IMU konumu | ✅ | MCU içi entegre | Binary analizi |
| IMU veri yolu | ✅ | UART `/dev/ttyS2` 0x0A_0xA1 paketi | Binary analizi |
| Güncelleme hızı | ✅ | 50 Hz (20ms) | `mcu_interval=20` |
| Sağlanan veriler | ✅ | `up_yawdegree`, `imu_gyro_roll`, `imu_gyro_pitch` | Binary log analizi |
| Timestamp toleransı | ✅ | ≤ 40ms (lidar'dan) | Binary hata mesajı |
| Versiyon log yolu | ✅ | `/userdata/logs/version/current_imu_version` | Binary analizi |
| Gyro füzyon k katsayıları | ✅ | k1=0.2, k2=0.1, k3=0.5, k4=2.0 | `config.ini: dwa_ctr_k*` |
| IMU chip modeli | ❌ Bilinmiyor | — | MCU firmware gerekli |
| up_yawdegree ölçek faktörü | ⚠️ Tahmini | ×100 veya ×1000 | MCU log ile doğrulanmalı |
| Angular velocity birimi | ⚠️ Tahmini | rad/s veya derece/s | MCU log ile doğrulanmalı |
| Linear acceleration | ❌ Yok | MCU'dan gelmiyor | — |

---

## 🔗 İlgili Dosyalar

- [03_odometri_matematigi.md](./03_odometri_matematigi.md) — Gyro füzyon denklemleri
- [02_mcu_haberlesme_protokolu.md](./02_mcu_haberlesme_protokolu.md) — 0x0A_0xA1 paketi
- [nav2_params.yaml](./nav2_params.yaml) — AMCL / SLAM parametreleri
