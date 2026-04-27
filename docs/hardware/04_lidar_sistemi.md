# Midea M7 Pro — Döner Lidar (360° LDS) Dokümantasyonu

> ✅ **Donanım Notu**: Bu robotta **yalnızca döner (rotary) 360° LDS** bulunmaktadır.

---

## 📌 Genel Bakış

| Parametre | Değer |
|---|---|
| Seri port | `/dev/ttyS1` |
| Baud rate | 115200 |
| Min / Maks menzil | 0.30 m – 6.00 m |
| Tarama frekansı | 5.976 Hz (`cur_seq`) |
| LDS tipi | `lds_type = 1` (YDLIDAR/EAI) |
| Spin PWM period | 800.000 ns |
| Spin PWM duty | 300.000 ns (%37.5) |
| TF — ileri ofset | x = 0.080 m |
| TF — yaw | 36.0° = 0.6283 rad |
| Açısal ofset 1 | +19.000° |
| Açısal ofset 2 | -38.717° |

---

## 📡 config.ini Değerleri

```ini
lidar_dev_name = /dev/ttyS1
lidar_baund    = 115200
lidar_period   = 150          # ms → 6.67 Hz
lidar_min_dist = 300          # mm → 0.30 m
lidar_max_dist = 6000         # mm → 6.00 m
```

## 🔬 laserconfig.ini Değerleri

```ini
OffsetAngle  = 19.000000
OffsetAngle2 = -38.717026
cur_seq      = 5.976096      # kalibasyon spin frekansı (Hz)
lds_type     = 1.000000
```

## ⚙️ Spin Motor PWM (CPwmctrl — binary analizi)

```bash
echo 1      > /sys/class/midea/lds_power
echo 800000 > /sys/class/pwm/pwmchip1/pwm0/period
echo 300000 > /sys/class/pwm/pwmchip1/pwm0/duty_cycle
echo normal > /sys/class/pwm/pwmchip1/pwm0/polarity
echo 1      > /sys/class/pwm/pwmchip1/pwm0/enable
```

## 📐 TF (config.ini M7 Pro)

```ini
m7_transform_y     = 80     # mm → ROS2 x = 0.080 m (ileri)
m7_transform_theta = 36.0   # derece → ROS2 yaw = 0.6283 rad
```

```xml
<joint name="laser_joint" type="fixed">
  <origin xyz="0.080 0 0.075" rpy="0 0 0.6283"/>
</joint>
```

## 🗂️ Tarama Bölgeleri (M7)

```ini
m7_buffer_front_left_start  = 0°    m7_buffer_front_left_end    = 30°
m7_buffer_front_right_start = 330°  m7_buffer_front_right_end   = 360°
m7_buffer_left_start        = 30°   m7_buffer_left_end          = 50°
m7_buffer_right_start       = 305°  m7_buffer_right_end         = 330°
```

## 🔗 İlgili Dosyalar

- `../ros2_config/params/nav2_params.yaml`
- `../ros2_config/urdf/midea_m7_pro.urdf`
- `/home/cagdas/robot_dump/oem/laserconfig.ini`
