# Midea M7 Pro — ROS2 Geçiş Dokümantasyonu

> **Proje**: Midea M7 Pro robotun ROS2/Nav2 ortamına taşınması  
> **Yöntem**: Orijinal firmware dump'ından reverse engineering  
> **Kaynak**: `/home/cagdas/robot_dump/oem/product/config.ini`

---

## 📁 Klasör Yapısı

```
docs/
├── README.md                          ← Bu dosya (ana index)
│
├── hardware/                          ← Donanım dokümantasyonu
│   ├── 01_encoder_genel_bakis.md      ← Encoder mimarisi, MCU veri akışı
│   ├── 02_mcu_haberlesme_protokolu.md ← Binary protokol, paket yapısı
│   ├── 03_odometri_matematigi.md      ← Kinematik denklemler, Python kodu
│   ├── 04_lidar_sistemi.md            ← LDS parametreleri, PWM, TF
│   ├── 05_motor_surucu_parametreleri.md ← Hız limitleri, motor telemetri
│   └── 06_imu_sistemi.md              ← IMU verisi, gyro füzyonu
│
└── ros2_config/                       ← ROS2 konfigürasyon dosyaları
    ├── 01_ros2_entegrasyonu.md        ← Mimari, encoder_node kodu
    ├── 02_nav2_parametre_esleme.md    ← config.ini → Nav2 eşleme tablosu
    ├── params/
    │   ├── nav2_params.yaml           ← Tam Nav2 parametre seti
    │   └── midea_m7_params.yaml       ← Donanım parametre referansı
    ├── urdf/
    │   └── midea_m7_pro.urdf          ← Robot URDF modeli
    └── launch/
        └── midea_m7_bringup.launch.py ← Bringup launch dosyası
```

---

## 🔑 En Kritik Değerler (Hızlı Referans)

| Parametre | Değer | Kaynak | Durum |
|---|---|---|---|
| **Encoder — sol** | `0.000095 m/pulse` | `m7_mcu_miles_per_left` | ✅ |
| **Encoder — sağ** | `0.000095 m/pulse` | `m7_mcu_miles_per_right` | ✅ |
| **Tekerlek aralığı** | `0.2342 m` | `m7_wheel_distance` | ✅ |
| **MCU port** | `/dev/ttyS2`, 115200 baud | `mcu_dev_name` | ✅ |
| **MCU heartbeat** | 50 Hz (20ms) | `mcu_interval=20` | ✅ |
| **Lidar port** | `/dev/ttyS1`, 115200 baud | `lidar_dev_name` | ✅ |
| **Lidar menzil** | 0.30m – 6.00m | `lidar_min/max_dist` | ✅ |
| **Lidar frekans** | 5.976 Hz | `cur_seq` | ✅ |
| **Lidar açı ofset 1** | +19.000° | `OffsetAngle` | ✅ |
| **Lidar açı ofset 2** | -38.717° | `OffsetAngle2` | ✅ |
| **Lidar TF — ileri** | x = 0.080 m | `m7_transform_y=80` | ✅ |
| **Lidar TF — yaw** | 36.0° = 0.6283 rad | `m7_transform_theta` | ✅ |
| **Max hız** | 0.30 m/s | `dwa_max_line_speed_mms=300` | ✅ |
| **Max dönüş** | 1.0 rad/s | `dwa_max_angle_speed_mrads=1000` | ✅ |
| **Robot yarıçapı** | 0.170 m | `motion_plan_radius=170` | ✅ |
| **Grid çözünürlük** | 0.05 m | `motion_plan_gridmm=50` | ✅ |
| **Tekerlek yarıçapı** | ~0.036 m | Tahmini | ⚠️ |
| **Encoder PPR** | ~2381 | Tahmini | ⚠️ |
| **Lidar Z yüksekliği** | ~0.075 m | Tahmini | ⚠️ |
| **IMU up_yawdegree ölçeği** | ×100 veya ×1000 | Tahmini | ⚠️ |

---

## 🚀 Hızlı Başlangıç

```bash
# 1. ROS2 workspace'e kopyala
cp -r docs/ros2_config/params/nav2_params.yaml  ~/ros2_ws/src/midea_m7_bringup/config/
cp -r docs/ros2_config/urdf/midea_m7_pro.urdf   ~/ros2_ws/src/midea_m7_bringup/urdf/
cp -r docs/ros2_config/launch/midea_m7_bringup.launch.py  ~/ros2_ws/src/midea_m7_bringup/launch/

# 2. Build
cd ~/ros2_ws && colcon build --packages-select midea_m7_bringup midea_m7_hardware
source install/setup.bash

# 3. SLAM haritalama başlat
ros2 launch midea_m7_bringup midea_m7_bringup.launch.py slam:=True

# 4. Navigasyon (harita varsa)
ros2 launch midea_m7_bringup midea_m7_bringup.launch.py slam:=False map:=/path/map.yaml
```

---

## 📋 Fiziksel Doğrulama Listesi

- [ ] Tekerlek çapı kumpas ile ölç → `wheel_radius` güncelle
- [ ] PPR ölçümü: tekerleği elle döndür, MCU log'dan pulse say
- [ ] Lidar yüksekliği ölç → URDF `laser_joint.origin.z` güncelle
- [ ] 1m düz git → `/odom x ≈ 1.0` kontrol et
- [ ] 360° dön → `/odom theta ≈ 6.28` kontrol et
- [ ] `up_yawdegree` ölçeğini MCU log'dan doğrula (×100 veya ×1000)

---

## 📂 Ham Firmware Dosyaları

| Dosya | İçerik |
|---|---|
| `/home/cagdas/robot_dump/oem/product/config.ini` | Ana konfigürasyon (tüm parametreler) |
| `/home/cagdas/robot_dump/usr_navi/config.ini` | Navigation konfigürasyonu |
| `/home/cagdas/robot_dump/oem/laserconfig.ini` | Lidar kalibrasyon değerleri |
| `/home/cagdas/robot_dump/oem/laserdetect.ini` | Lidar durum dosyası |
| `/home/cagdas/robot_dump/clean_robotic.strings.demangled.txt` | Binary string analizi |
