# Encoder Dokümantasyonu — İçindekiler

## 📂 Klasör Yapısı

```
docs/encoder/
├── README.md                        ← Bu dosya (İçindekiler)
├── 01_encoder_genel_bakis.md        ← Donanım ve sistem genel bakışı
├── 02_mcu_haberlesme_protokolu.md   ← Binary protokol detayları
├── 03_odometri_matematigi.md        ← Kinematik denklemler
├── 04_ros2_entegrasyonu.md          ← ROS2 node implementasyonu
└── midea_m7_params.yaml             ← Doğrulanmış fiziksel parametreler ✅
```

---

## 📋 Belge Özeti

| Dosya | Kapsam | Kaynak |
|---|---|---|
| [01_encoder_genel_bakis.md](./01_encoder_genel_bakis.md) | Donanım mimarisi, veri akışı, stuck detection | Reverse engineering — `clean_robotic.strings.demangled.txt` |
| [02_mcu_haberlesme_protokolu.md](./02_mcu_haberlesme_protokolu.md) | UART binary protokol, komut tablosu, checksum | Reverse engineering — `CMcuOperator.cpp` sembol analizi |
| [03_odometri_matematigi.md](./03_odometri_matematigi.md) | Diferansiyel kinematik, gyro füzyonu, ROS2 dönüşümü | Reverse engineering + standart kinematik model |
| [04_ros2_entegrasyonu.md](./04_ros2_entegrasyonu.md) | encoder_node, parametre dosyası, kalibrasyon | Özgün implementasyon |

---

## 🔑 Kritik Bulgular (Reverse Engineering)

### 1. Veri Yapısı
Robotun MCU'su her heartbeat çevriminde şunları gönderir:
```
m_detaleftwheelcount  : int — sol tekerlek delta pulse
m_detarightwheelcount : int — sağ tekerlek delta pulse  
up_yawdegree          : int — MCU entegre yaw (gyro)
```

### 2. İşlem Zinciri
```
MCU UART → UnpackMcuData → DealWithWheelCount → InterfaceDataOdomPoseStruct → SLAM
```

### 3. Seri Port
```
CSerialPort::Init DevName:%s BaudRate:%d
```

### 4. Timestamp Kısıtı
Odom verisi lazer verisinden **en fazla 40ms** geride olabilir.

### 5. Komut Çifti
`0x0A_0xA1` → Odometri paketi (birincil kaynak)

---

## ❓ Henüz Bilinmeyenler

> [!WARNING]
> Aşağıdaki değerler fiziksel ölçüm veya derin binary analiz gerektiriyor:

| Parametre | Durum | Değer | Kaynak |
|---|---|---|---|
| `MilesPerLeft` (mm/pulse) | ✅ DOĞRULANDI | **0.095** | `config.ini` satır 149 |
| `MilesPerRight` (mm/pulse) | ✅ DOĞRULANDI | **0.095** | `config.ini` satır 150 |
| `meters_per_pulse` (m/pulse) | ✅ DOĞRULANDI | **0.000095** | 0.095/1000 |
| Wheelbase / Tekerlek aralığı | ✅ DOĞRULANDI | **0.2342 m** | `m7_wheel_distance=0.2342` |
| MCU seri port | ✅ DOĞRULANDI | **/dev/ttyS2** | `mcu_dev_name=/dev/ttyS2` |
| MCU baud rate | ✅ DOĞRULANDI | **115200** | `mcu_baund=115200` |
| MCU poll hızı | ✅ DOĞRULANDI | **20ms (50Hz)** | `mcu_interval=20` |
| Lidar seri port | ✅ DOĞRULANDI | **/dev/ttyS1** | `lidar_dev_name=/dev/ttyS1` |
| Lidar transform Y | ✅ DOĞRULANDI | **80 mm** | `m7_transform_y=80` |
| Lidar theta offset | ✅ DOĞRULANDI | **36.0°** | `m7_transform_theta=36.0` |
| Tekerlek çapı (mm) | ⚠️ Tahmini | **~72 mm** | PPR ölçümü ile doğrulanmalı |
| Encoder PPR | ⚠️ Tahmini | **~2381 PPR** | 2π×36mm/0.095mm hesabı |
| Checksum tipi (XOR/SUM) | ❌ Bilinmiyor | — | `UnpackMcuData` analizi |
| Paket header sync byte | ❌ Bilinmiyor | — | `FindHeadFlag` analizi |

---

## 📅 Güncelleme Geçmişi

| Tarih | Güncelleme |
|---|---|
| 2026-04-27 | İlk oluşturma — reverse engineering'den türetildi |
| 2026-04-27 | `config.ini` bulundu, gerçek değerler eklendi (MilesPerLeft, wheelbase, baud rate vb.) |

---

## 🔗 Kaynak Dosyalar

- `/home/cagdas/robot_dump/clean_robotic.strings.demangled.txt`
- `/home/cagdas/robot_dump/midea_robot_oldsdk_decompiled_all.c`
- `/home/cagdas/robot_dump/reverse_notes.md`
