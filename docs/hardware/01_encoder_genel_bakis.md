# Midea M7 Pro Robot — Encoder Çalışma Yapısı

## 📌 Genel Bakış

Midea M7 Pro robotu, diferansiyel tahrikli (differential drive) bir platform kullanır. Odometri (konum tahmini) sistemi şu üç kaynaktan beslenir:

| Kaynak | Değişken | Açıklama |
|---|---|---|
| Sol tekerlek enkoderi | `m_detaleftwheelcount` | Sol tekerleğin delta pulse sayısı |
| Sağ tekerlek enkoderi | `m_detarightwheelcount` | Sağ tekerleğin delta pulse sayısı |
| IMU / Gyro | `up_yawdegree` | MCU'dan gelen entegre yaw açısı (derece) |

Bu veriler **MCU (Motor Control Unit)** üzerinden seri port (`CSerialPort`) aracılığıyla Raspberry Pi / Navigation CPU'ya iletilir.

---

## 🔩 Donanım Mimarisi

```
[ Sol Motor ] ---> [ Sol Encoder ] --+
                                     |
                               [ MCU (STM32/ESP32) ]
                                     |
[ Sağ Motor ] ---> [ Sağ Encoder ] --+
                                     |
                               UART / Serial
                                     |
                          [ Navigation CPU (RPi) ]
                            clean_robotic binary
```

- **Encoder tipi**: Quadrature encoder (çeyrek dalga — 2 kanallı A/B)
- **Veri tipi**: Delta (artırımlı) — her frame'de bir önceki frame'den bu yana geçen pulse farkı gönderilir
- **Bağlantı**: UART Seri Port — `CSerialPort::Init DevName:%s BaudRate:%d`

---

## 📡 MCU → Navigation CPU Veri Akışı

### İşlem Zinciri

```
MCU raw frame
     |
     v
[RecvRun thread]           ← CMcuOperator.cpp
     |
     v
[UnpackMcuData]            ← CheckSum doğrulaması
     |
     v
[Process0x0A_0xA1]         ← Odometri paketi işleyici
     |
     v
[DealWithWheelCount]       ← Encoder değerlerini yorumla
     |
     v
[InterfaceDataOdomPoseStruct] ← Odometri pose yapısı
     |
     v
[CMcuSensorsData::SaveMcuData_Run]
     |
     v
[SLAM / laser_slam_allen]  ← ODOM_POSE_LASER_DATA ile SLAM'a besleme
```

---

## 📦 MCU Veri Paketi Formatı

`UnpackMcuData` fonksiyonu ile parse edilen paketin format özeti:

```
[HEAD][CMD1][CMD2][LEN_L][LEN_H][PAYLOAD...][CHECKSUM]
```

- **HEAD**: Paket başlığı (sync byte arama: `FindHeadFlag`)
- **CMD Çifti**: `0x0A_0xA1` → Odometri heartbeat paketi
- **CHECKSUM**: XOR veya toplam bazlı doğrulama (`CheckSum` → `CheckSum Error sum=%d`)

### Odometri Paketi (0x0A_0xA1) Log Formatı

```
mcu odometry data heart beat,
  m_detaleftwheelcount: %d,
  m_detarightwheelcount: %d,
  up_yawdegree: %d
```

---

## ⚙️ Encoder → Odometri Dönüşümü

### Adım 1: Mesafe Hesabı (MilesPerLeft / MilesPerRight)

Her tekerlek için **metre/pulse** dönüşüm sabiti mevcuttur:

```
MilesPerLeft:   <sol tekerlek için m/pulse katsayısı>
MilesPerRight:  <sağ tekerlek için m/pulse katsayısı>
```

Bu sabitler robot tipine göre yüklenir (M7 Type):

```
M7 Type → MilesPerLeft, MilesPerRight, trans_x, trans_y, trans_z, trans_theta
```

### Adım 2: Delta Mesafe Hesabı

```
delta_left  = m_detaleftwheelcount  * MilesPerLeft
delta_right = m_detarightwheelcount * MilesPerRight

delta_distance = (delta_left + delta_right) / 2.0
delta_theta    = (delta_right - delta_left) / wheelbase
```

### Adım 3: Pose Güncelleme

Log kanıtı: `RotationNum, L=%d, R=%d, detaTheta=%lf, distance=%lf, m_nYaw=%d`

```c
// Pseudo code (reverse engineered)
x   += delta_distance * cos(theta + delta_theta / 2.0)
y   += delta_distance * sin(theta + delta_theta / 2.0)
theta += delta_theta
```

**Gyro füzyonu**: `up_yawdegree` (IMU'dan gelen yaw) — encoder theta ile karşılaştırılır, kayma tespitinde kullanılır.

---

## 🔄 Stuck (Takılma) Tespitinde Encoder Rolü

Encoder verileri stuck detection sistemine de beslenir:

```
stuck_status_diffvel:[%u]      ← Sol/sağ tekerlek hız farkı anomalisi
line_vel_encoder:[%.3f]        ← Encoderdan ölçülen doğrusal hız
angle_vel_encoder:[%.3f]       ← Encoderdan ölçülen açısal hız
line_vel_slam:[%.3f]           ← SLAM'dan ölçülen doğrusal hız
angle_vel_gyro:[%.3f]          ← Gyrodan ölçülen açısal hız
```

Bu veriler karşılaştırılarak robotun gerçekten hareket edip etmediği belirlenir:
- `line_vel_encoder` ≈ 0 ama `line_vel_slam` ≠ 0 → **Tekerlek kayması**
- `line_vel_encoder` ≠ 0 ama `line_vel_slam` ≈ 0 → **Tekerlek takılı / zemin kayması**

---

## 📂 İlgili Kaynak Dosyalar (Reverse Engineered Path)

```
/x9_workspace/.../clean_robotic/comm/CMcuMsgHandler.cpp  ← MCU mesaj işleyici
/x9_workspace/.../clean_robotic/comm/commdata.cpp        ← Veri yapıları (OdomPose)
/x9_workspace/.../clean_robotic/lower/CMcuOperator.cpp   ← Seri port + unpack
```

---

## ✅ Özet

| Özellik | Değer |
|---|---|
| Encoder Türü | Artırımlı (Incremental / Quadrature) |
| Veri Formatı | Delta pulse (frame başına fark) |
| Haberleşme | UART seri port |
| Gyro Füzyonu | Evet (up_yawdegree ile IMU entegrasyonu) |
| Stuck Tespiti | Encoder + SLAM + Gyro karşılaştırması |
| Robot Tipi | M7 Platform (MilesPerLeft/Right sabitleri) |
