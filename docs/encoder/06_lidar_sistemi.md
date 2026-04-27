# Midea M7 Pro — Döner Lidar (360° LDS) Dokümantasyonu

> ✅ **Donanım Notu**: Bu robotta **yalnızca döner (rotary) 360° LDS** bulunmaktadır.
> Hat lidar (LDLidar) sistemi bu kurulumda yoktur.

---

## 📌 Genel Bakış

| Parametre | Değer |
|---|---|
| Tip | 360° döner lidar (CEAILidar / YDLIDAR) |
| Seri port | `/dev/ttyS1` |
| Baud rate | 115200 |
| Min menzil | 0.30 m (300 mm) |
| Maks menzil | 6.00 m (6000 mm) |
| Tarama frekansı | ~6.67 Hz (150ms/tarama) |
| LDS tipi kodu | `lds_type = 1` |
| ROS2 topic | `/scan` |
| ROS2 frame | `laser` |

---

## 🔬 Model Tespiti

### laserconfig.ini (Robot dosya sisteminden)

```ini
[ROBOT]
version      = 2.0
OffsetAngle  = 19.000000    # Açısal ofset 1 (derece)
OffsetAngle2 = -38.717026   # Açısal ofset 2 (derece)
cur_seq      = 5.976096     # Kalibrasyon spin frekansı (Hz)
cur_seq2     = 5.976096
lds_type     = 1.000000     # LDS model tipi
```

### LDS Tipi Çözümlemesi

Binary analizi (`clean_robotic` sembolleri):
```
SLAM::%s - The lds_type is EAI   → tip = 0 (EAI marka)
SLAM::%s - The lds_type is LEAN  → tip = ?
SLAM::%s - The lds_type is LD    → tip = ?
SLAM::%s - The lds_type is NAN   → bilinmiyor
```

Sistemde bulunan sürücüler:
- **`CEAILidar`** → vtable for CEAILidar (ana lidar sürücü sınıfı)
- `/usr/navi/ydlidar_test m7` → YDLIDAR test binary'si

> 💡 `lds_type=1` ve `ydlidar_test m7` binary'sinin birlikte bulunması,
> lidarın **YDLIDAR serisi** (X4, G2 veya benzeri) olduğuna işaret ediyor.
> Kesin model için fiziksel inceleme gerekiyor.

---

## 📡 Seri Port & Haberleşme

### config.ini Değerleri

```ini
lidar_dev_name = /dev/ttyS1   # Seri port
lidar_baund    = 115200        # Baud rate
lidar_period   = 150           # Tarama periyodu (ms) → 6.67 Hz
lidar_turn_rate= 0.1           # Dönüş hızı faktörü
lidar_min_dist = 300           # Min menzil (mm)
lidar_max_dist = 6000          # Maks menzil (mm)
```

### Raspberry Pi'da Port Bağlantısı

```
Lidar ──── UART ────► /dev/ttyS1 (GPIO 14/15, RX/TX)
                       115200 baud, 8N1
```

---

## ⚙️ Spin Motor — PWM Kontrolü

Lidar'ın döner kafası Raspberry Pi'ın **PWM çıkışı** ile kontrol edilir.

### Başlangıç Komutu Dizisi (CPwmctrl sınıfı — binary analizi)

```bash
# 1. Lidar güç aç
echo 1 > /sys/class/midea/lds_power

# 2. PWM kanalını hazırla
echo 0 > /sys/class/pwm/pwmchip1/export

# 3. PWM parametrelerini ayarla
echo 800000 > /sys/class/pwm/pwmchip1/pwm0/period      # 800μs periyot
echo 300000 > /sys/class/pwm/pwmchip1/pwm0/duty_cycle  # 300μs açık → %37.5 duty
echo normal  > /sys/class/pwm/pwmchip1/pwm0/polarity

# 4. PWM başlat
echo 1 > /sys/class/pwm/pwmchip1/pwm0/enable
```

### PWM → Spin Hız İlişkisi

```
Period    = 800.000 ns  → f_carrier = 1/0.0008 = 1250 Hz
Duty      = 300.000 ns  → %37.5
Spin hız  ≈ 6–7 Hz      ← config.ini lidar_period=150ms ile uyuşuyor
cur_seq   = 5.976096 Hz ← laserconfig.ini kalibasyon spin frekansı
```

**Dinamik Frekans Ayarı:**
```bash
# Frekans değiştirme (runtime):
echo <period_ns> > /sys/class/pwm/pwmchip1/pwm0/period
echo <duty_ns>   > /sys/class/pwm/pwmchip1/pwm0/duty_cycle
```

### Kapatma

```bash
echo 0 > /sys/class/pwm/pwmchip1/pwm0/enable
echo 0 > /sys/class/pwm/pwmchip1/unexport
echo 0 > /sys/class/midea/lds_power
```

---

## 📐 Robot Üzerindeki Konumu (TF)

### config.ini Değerleri (M7 Pro)

```ini
m7_transform_x     = 0      # mm — sol/sağ ofset (merkez)
m7_transform_y     = 80     # mm — ileri ofset (robot merkezinden 80mm ileri)
m7_transform_z     = 0      # mm — yükseklik (z ekseninde ofset yok)
m7_transform_theta = 36.0   # derece — lidar açısal döndürme
```

### ROS2 URDF (base_link → laser)

```xml
<joint name="laser_joint" type="fixed">
  <parent link="base_link"/>
  <child link="laser"/>
  <!--
    x = 0.080 m  (m7_transform_y=80mm — orijinal Y=ileri, ROS2'de X=ileri)
    y = 0.000 m  (m7_transform_x=0)
    z = ~0.075 m (tahmini yükseklik — fiziksel ölçüm gerekiyor)
    yaw = 36.0° = 0.6283 rad (m7_transform_theta)
  -->
  <origin xyz="0.080 0 0.075" rpy="0 0 0.6283"/>
</joint>
```

> ⚠️ **Koordinat dönüşümü**: Orijinal sistemde Y=ileri yön. ROS2 REP103'te X=ileri.
> Bu yüzden `m7_transform_y=80mm` → URDF'de `x=0.080m` olarak uygulandı.

---

## 🗂️ Tarama Bölgeleri (M7 için — MCU'ya gönderilen)

```ini
# config.ini satır 268-275
m7_buffer_front_left_start  = 0°     # ön sol başlangıç
m7_buffer_front_left_end    = 30°    # ön sol bitiş
m7_buffer_front_right_start = 330°   # ön sağ başlangıç
m7_buffer_front_right_end   = 360°   # ön sağ bitiş
m7_buffer_left_start        = 30°    # sol başlangıç
m7_buffer_left_end          = 50°    # sol bitiş
m7_buffer_right_start       = 305°   # sağ başlangıç
m7_buffer_right_end         = 330°   # sağ bitiş
```

Bu bölgeler orijinal sistemde MCU'ya "engel var mı?" kontrolü için gönderilir.
ROS2'de SLAM Toolbox tam 360° kullanır; bu bölgeler referans amaçlıdır.

---

## 🔧 ROS2 Nav2 Konfigürasyonu

```yaml
# nav2_params.yaml — lidar_node
lidar_node:
  ros__parameters:
    port:         "/dev/ttyS1"    # lidar_dev_name
    baud_rate:    115200           # lidar_baund
    frame_id:     "laser"

    # Menzil (config.ini)
    range_min:    0.30             # lidar_min_dist=300mm → 0.30m
    range_max:    6.00             # lidar_max_dist=6000mm → 6.00m

    # Frekans (config.ini + laserconfig.ini)
    scan_frequency: 6.0            # cur_seq=5.976096 Hz → 6.0 Hz

    # Kalibasyon (laserconfig.ini)
    offset_angle:   19.0           # OffsetAngle=19.000000°
    offset_angle2: -38.717026      # OffsetAngle2=-38.717026°

    # Tam tur
    angle_min:   -3.14159          # -180°
    angle_max:    3.14159          # +180°
```

```yaml
# SLAM Toolbox için lidar ayarları
slam_toolbox:
  ros__parameters:
    scan_topic:      /scan
    max_laser_range: 6.0           # lidar_max_dist=6000mm
    minimum_time_interval: 0.02    # mcu_interval=20ms
    resolution: 0.05               # motion_plan_gridmm=50mm
```

---

## 📊 Doğrulanmış Değerler Özeti

| Parametre | Değer | Kaynak | Durum |
|---|---|---|---|
| Seri port | `/dev/ttyS1` | `config.ini` | ✅ |
| Baud rate | 115200 | `config.ini` | ✅ |
| Min menzil | 0.30 m | `config.ini` | ✅ |
| Maks menzil | 6.00 m | `config.ini` | ✅ |
| Tarama periyodu | 150ms | `config.ini` | ✅ |
| Spin frekansı | 5.976 Hz | `laserconfig.ini: cur_seq` | ✅ |
| LDS tip kodu | 1 | `laserconfig.ini: lds_type` | ✅ |
| Açısal ofset 1 | +19.000° | `laserconfig.ini` | ✅ |
| Açısal ofset 2 | -38.717° | `laserconfig.ini` | ✅ |
| PWM period | 800.000 ns | Binary analizi | ✅ |
| PWM duty | 300.000 ns (%37.5) | Binary analizi | ✅ |
| TF — ileri | 80mm → x=0.080m | `config.ini: m7_transform_y` | ✅ |
| TF — yaw | 36.0° = 0.6283 rad | `config.ini: m7_transform_theta` | ✅ |
| Lidar modeli (tam) | YDLIDAR serisi (tahmin) | Binary + lds_type | ⚠️ |
| Lidar Z yüksekliği | ~0.075m | Fiziksel ölçüm | ⚠️ |

---

## 🔗 İlgili Dosyalar

- [nav2_params.yaml](./nav2_params.yaml) — Tam Nav2 konfigürasyonu
- [midea_m7_pro.urdf.xml](./midea_m7_pro.urdf.xml) — `laser_joint` TF
- `/home/cagdas/robot_dump/oem/laserconfig.ini` — Ham kalibrasyon dosyası
- `/home/cagdas/robot_dump/oem/laserdetect.ini` — Lidar durum (`lidarIsOk=1`)
