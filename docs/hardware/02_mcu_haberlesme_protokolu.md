# MCU ↔ Navigation CPU Haberleşme Protokolü

## 📌 Genel

MCU (motor kontrolcüsü) ile Navigation CPU (Raspberry Pi) arasındaki haberleşme **UART Seri Port** üzerinden özel bir binary protokol ile yapılır.

Seri port sınıfı: `CSerialPort`  
Açılış formatı: `CSerialPort::Init DevName:%s BaudRate:%d`

---

## 🗂️ Paket Yapısı

```
+--------+-------+-------+-------+-------+-----------+----------+
| SYNC   | CMD1  | CMD2  | LEN_L | LEN_H | PAYLOAD   | CHECKSUM |
| 1 byte | 1byte | 1byte | 1byte | 1byte | N bytes   | 1 byte   |
+--------+-------+-------+-------+-------+-----------+----------+
```

- **SYNC**: Paket başlangıç baytı (`FindHeadFlag` ile aranır)
- **CMD1 + CMD2**: Komut çifti — hangi veri türü olduğunu belirtir
- **LEN**: Payload uzunluğu (little-endian 16-bit)
- **PAYLOAD**: Komuta özel veri
- **CHECKSUM**: Toplam / XOR bazlı CRC

---

## 📋 Bilinen Komut Çiftleri

| CMD1 | CMD2 | Fonksiyon | Açıklama |
|------|------|-----------|----------|
| `0x0A` | `0xA1` | `Process0x0A_0xA1` | **Odometri Heartbeat** — encoder + yaw verileri |
| `0x0A` | `0xA3` | `Process0x0A_0xA3` | MCU durum verisi |
| `0x04` | `0x4E` | `Process0x04_0x4E` | MCU sensör paketi |
| `0x04` | `0x4F` | `Process0x04_0x4F` | MCU sensör paketi 2 |
| `0x04` | `0x55` | `Process0x04_0x55` | Ek MCU verisi |
| `0x03` | `0x37_0x01` | `Process0x03_0x37_0x01` | Motor kontrol |
| `0x03` | `0x37_0x02` | `Process0x03_0x37_0x02` | Motor kontrol 2 |
| `0x03` | `0x37_0x03–0x06` | `Process0x03_0x37_0x03–06` | Ek kontrol komutları |
| `0x03` | `0x39_0x01` | `Process0x03_0x39_0x01` | MCU log segmenti |
| `0x09` | `0x09` | `ProcessBYTE09_0x09` | Byte9 sensör verisi |
| `0x09` | `0x64` | `ProcessBYTE09_0x64` | Byte9_0x64 verisi |

---

## 🔍 Odometri Paketi Detayı (0x0A_0xA1)

Bu paket robotun hareket verilerini taşır.

### Log çıktısı:
```
mcu odometry data heart beat,
  m_detaleftwheelcount: %d,
  m_detarightwheelcount: %d,
  up_yawdegree: %d
```

### Payload yorumu (tahmini struct):
```c
struct OdomHeartbeat {
    int16_t  m_detaleftwheelcount;   // Sol tekerlek delta pulse
    int16_t  m_detarightwheelcount;  // Sağ tekerlek delta pulse
    int16_t  up_yawdegree;           // MCU entegre yaw açısı (0.1° birim?)
    uint64_t timestamp;              // Zaman damgası (ms)
};
```

> ⚠️ **Not**: Struct padding ve byte sırası (endianness) tam olarak doğrulanmamıştır. `UnpackMcuData` → `DealWithWheelCount` zinciri analiz edilmelidir.

---

## 📤 Navigation CPU → MCU Komutları (Gönderilen)

| Fonksiyon | Açıklama |
|-----------|----------|
| `SendSpeedTask` | Hız komutu gönder (linear + angular) |
| `SendRobotSpeedTask` | Robot hız görevi |
| `sendTurn` | Dönüş komutu |
| `SendHeartBeat` | Heartbeat sinyali |
| `SendEnableCollectingDust` | Toz emme aç |
| `SendNormalFanMode` | Fan normal mod |
| `SendEnableControlLight` | Işık kontrolü |
| `SendNavVersionInfo` | Nav versiyon bilgisi |
| `SendTaskIDBufData` | Görev ID gönder |

---

## ⏱️ Zamanlama ve Senkronizasyon

### Timestamp Kontrolleri

```
mcudata::%s - lasertime:%lu, mcutime:%lu, diff time:%d, curtime:%lu
mcudata::%s - odom data time stamp is less 40ms than laser
```

- Laser scan ile MCU odometri verisi arasında **40ms'den az fark** olmalıdır
- `timestamp0` ve `timestamp1` geçerlilik kontrolü yapılır
- Geçersiz timestamp → veri atılır

### Thread Yapısı

```
CMcuSensorsData::SaveMcuData_Run()    ← MCU verisi kayıt thread'i
CMcuOperator::RecvRun()               ← Seri alım thread'i
CMcuOperator::SendRun()               ← Seri gönderim thread'i
```

---

## 🔒 CheckSum Doğrulaması

```c
// Pseudo code
uint8_t checksum = 0;
for (int i = 0; i < payload_len; i++) {
    checksum += payload[i];   // veya XOR: checksum ^= payload[i];
}
if (checksum != received_checksum) {
    log("CheckSum Error sum=%d");
    // paketi at
}
```

Log: `%s - CheckSum Error sum=%d`

---

## 🔄 Veri Akış Şeması

```
MCU Hardware
     │
     │ UART (binary protocol)
     ▼
CSerialPort::RecvRun()
     │
     ▼
UnpackMcuData()
     │ CheckSum doğrula
     │ CMD çiftine göre yönlendir
     ▼
┌─────────────────────────────────┐
│  Process0x0A_0xA1              │  ← Odometri
│  Process0x0A_0xA3              │  ← MCU durumu
│  ProcessBYTE09_0x09            │  ← Sensörler
│  ...                           │
└─────────────────────────────────┘
     │
     ▼
CMcuSensorsData (global buffer)
     │
     ├──► SLAM (laser_slam_allen)
     ├──► StuckIdentityPlugin
     └──► CleanModelCtrl
```
