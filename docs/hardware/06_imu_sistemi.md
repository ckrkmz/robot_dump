# Midea M7 Pro — IMU Sistemi

> IMU, MCU'nun **içinde** entegre — ayrı chip değil. Veri UART heartbeat paketiyle gelir.

---

## 📡 Veri Formatı (0x0A_0xA1 paketi)

```
m_detaleftwheelcount  : int  ← sol delta pulse
m_detarightwheelcount : int  ← sağ delta pulse
up_yawdegree          : int  ← IMU entegre yaw (ölçekli derece)
```

Log:
```
mcu odometry data heart beat,
  m_detaleftwheelcount: %d, m_detarightwheelcount: %d, up_yawdegree: %d

[%d]RotationNum, L=%d, R=%d, detaTheta=%lf, distance=%lf, m_nYaw=%d
```

---

## 🔢 up_yawdegree Dönüşümü

```python
# Tahmini ölçek (doğrulanmalı):
yaw_deg = up_yawdegree / 100.0   # ×100 veya ×1000 olabilir
yaw_rad = math.radians(yaw_deg)
```

---

## 📊 Stuck Detection IMU Verileri

```
imu_gyro_roll:[%.3f]    ← roll açısı
imu_gyro_pitch:[%.3f]   ← pitch açısı (eğim)
stuck_status_attiangle  ← açı tabanlı stuck durumu
```

---

## 🔄 Gyro Füzyon Katsayıları

```ini
# config.ini
dwa_ctr_k1 = 0.2    # yaw hata katsayısı
dwa_ctr_k2 = 0.1    # heading düzeltme
dwa_ctr_k3 = 0.5    # gyro ağırlığı
dwa_ctr_k4 = 2.0    # encoder ağırlığı
```

```
angle_vel_encoder:[%.3f]   ← encoder açısal hız
angle_vel_gyro:[%.3f]      ← gyro açısal hız
```

---

## ⏱️ Timing

- Güncelleme: **50 Hz** (mcu_interval=20ms)
- Timestamp toleransı: **≤ 40ms** (lidar'dan)
- Versiyon: `/userdata/logs/version/current_imu_version`

---

## 🔧 ROS2 sensor_msgs/Imu

```python
msg.orientation.z = math.sin(yaw_rad / 2.0)
msg.orientation.w = math.cos(yaw_rad / 2.0)

# Covariance
msg.orientation_covariance = [0.01,0,0, 0,0.01,0, 0,0,0.001]

msg.angular_velocity.x = imu_gyro_roll
msg.angular_velocity.y = imu_gyro_pitch

# Linear acc yok!
msg.linear_acceleration_covariance[0] = -1
```

---

## ✅ Özet Tablosu

| Parametre | Durum | Değer |
|---|---|---|
| Veri yolu | ✅ | UART `/dev/ttyS2`, 0x0A_0xA1 |
| Güncelleme hızı | ✅ | 50 Hz |
| up_yawdegree | ✅ | IMU entegre yaw |
| imu_gyro_roll/pitch | ✅ | Stuck detection'dan |
| Timestamp toleransı | ✅ | ≤ 40ms |
| Füzyon k katsayıları | ✅ | k1=0.2, k2=0.1, k3=0.5, k4=2.0 |
| IMU chip modeli | ❌ | MCU firmware gerekli |
| up_yawdegree ölçeği | ⚠️ | ×100 veya ×1000 (doğrulanmalı) |
| Linear acceleration | ❌ | Yok |

---

## 🔗 İlgili

- [03_odometri_matematigi.md](./03_odometri_matematigi.md)
- [02_mcu_haberlesme_protokolu.md](./02_mcu_haberlesme_protokolu.md)
