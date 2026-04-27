# Odometri Hesaplama Matematiği

## 📌 Genel

Midea M7 Pro, encoder pulse sayısını gerçek dünya konumuna çevirmek için standart **diferansiyel sürüş kinematik** modelini kullanır.

---

## 🔢 Temel Sabitler (M7 Platform)

```
MilesPerLeft   = 0.095 mm/pulse  →  0.000095 m/pulse   ✅ DOĞRULANDI
MilesPerRight  = 0.095 mm/pulse  →  0.000095 m/pulse   ✅ DOĞRULANDI
```

> 📂 **Kaynak**: `/oem/product/config.ini` satır 149-150
> ```ini
> m7_mcu_miles_per_left=0.095    # M7Pro için
> m7_mcu_miles_per_right=0.095
> ```
> ⚠️ **Birim Notu**: Yazılımda "miles" adıyla geçmesine rağmen gerçek birim **mm/pulse**'dur.
> ROS2'de m/pulse'a çevirmek için 1000'e böl: `0.095 / 1000 = 0.000095 m/pulse`

Bu sabitler `CMcuOperator.cpp` içinde robot tipine göre yüklenir:

```
M7 Type:
  MilesPerLeft:   0.095 mm/pulse
  MilesPerRight:  0.095 mm/pulse
  trans_x=0, trans_y=80mm, trans_z=0, trans_theta=36.0°  ← lidar offset'leri
```

> 💡 **Doğrulama yöntemi**: Robotu tam 1 metre düz sürdür. Log'daki
> `RotationNum, L=%d, R=%d, detaTheta=%lf, distance=%lf` satırından
> beklenen: L+R ≈ 1000mm / 0.095mm ≈ **10526 toplam pulse**

---

## 📐 Kinematik Denklemler

### Adım 1: Delta Mesafe

```math
ΔL = m_detaleftwheelcount  × MilesPerLeft
ΔR = m_detarightwheelcount × MilesPerRight
```

### Adım 2: Orta Nokta Mesafesi ve Dönüş Açısı

```math
Δd     = (ΔL + ΔR) / 2
Δθ_enc = (ΔR - ΔL) / L_wheelbase
```

`L_wheelbase` = sol ve sağ tekerlek merkezi arası mesafe (m)

> 📂 **Kaynak**: `/oem/product/config.ini` satır 143
> ```ini
> m7_wheel_distance=0.2342   #适配M7Pro机器 (M7 Pro için)
> ```
> → **L_wheelbase = 0.2342 m** (234.2 mm)

### Adım 3: Global Pose Güncelleme (Euler veya Runge-Kutta)

```math
x_new     = x   + Δd · cos(θ + Δθ/2)
y_new     = y   + Δd · sin(θ + Δθ/2)
θ_new     = θ   + Δθ_enc
```

---

## 🔄 Gyro Füzyonu

```
angle_vel_encoder:[%.3f]   ← sadece encoderdan açısal hız
angle_vel_gyro:[%.3f]      ← sadece gyrodan açısal hız (up_yawdegree türevi)
```

Sistemin iki açısal hız kaynağı vardır. Bunlar karşılaştırılarak:

- **Kayma tespiti** yapılır (encoder vs gyro tutarsızlığı)
- **Stuck detection** beslenir

> ⚠️ **Füzyon Stratejisi**: Binary analizi tamamlanana kadar füzyon ağırlığı belirsiz.
> Şüpheli strateji: Düz gidişte encoder ağır, dönüşlerde gyro ağır.

---

## 🧮 ROS2'deki Karşılığı

| Orijinal Değer | ROS2 Nav Karşılığı |
|---|---|
| `m_detaleftwheelcount` | Sol tekerlek encoder tick'i |
| `m_detarightwheelcount` | Sağ tekerlek encoder tick'i |
| `MilesPerLeft` | `encoder_resolution` / `wheel_circumference` |
| `up_yawdegree` | IMU yaw (radyan'a çevrilecek) |
| `InterfaceDataOdomPoseStruct` | `nav_msgs/Odometry` mesajı |

### ROS2 Odometry Mesajı Dönüşümü

```python
# Python pseudo code
# Kaynak değerler: /oem/product/config.ini

MILES_PER_LEFT  = 0.000095   # m/pulse (config: m7_mcu_miles_per_left=0.095 mm/pulse)
MILES_PER_RIGHT = 0.000095   # m/pulse (config: m7_mcu_miles_per_right=0.095 mm/pulse)
WHEELBASE       = 0.2342     # m       (config: m7_wheel_distance=0.2342 m)

delta_left  = left_count  * MILES_PER_LEFT
delta_right = right_count * MILES_PER_RIGHT

delta_d     = (delta_left + delta_right) / 2.0
delta_theta = (delta_right - delta_left) / WHEELBASE

x     += delta_d * math.cos(theta + delta_theta / 2.0)
y     += delta_d * math.sin(theta + delta_theta / 2.0)
theta += delta_theta

# ROS2 mesajı
odom_msg.pose.pose.position.x    = x
odom_msg.pose.pose.position.y    = y
odom_msg.pose.pose.orientation   = euler_to_quaternion(0, 0, theta)
odom_msg.twist.twist.linear.x    = delta_d / dt
odom_msg.twist.twist.angular.z   = delta_theta / dt
```

---

## 📊 Hız Hesaplama

Log'dan görülen:

```
line_vel_encoder:[%.3f]    ← doğrusal hız (m/s)
angle_vel_encoder:[%.3f]   ← açısal hız (rad/s)
```

```math
v_linear  = Δd / Δt       (m/s)
v_angular = Δθ / Δt       (rad/s)
```

`Δt`: İki heartbeat paketi arasındaki süre (beklenen ≈ 20-50ms)

---

## 🔬 Dikkat Edilmesi Gereken Durumlar

| Durum | Etki | Çözüm |
|---|---|---|
| Tekerlek kayması | Encoder artıyor ama konum değişmiyor | SLAM düzeltmesi |
| Zemin kayması | Konum değişiyor ama encoder artmıyor | Stuck tespiti |
| Timestamp gecikmesi | `odom data time stamp is less 40ms than laser` | Veri atla |
| Checksum hatası | `CheckSum Error sum=%d` | Paketi at, tekrar bekle |
| Timestamp geçersiz | `The timestamp0/1 of mcu is error` | Paketi at |

---

## 📏 Ölçülmesi Gereken Fiziksel Değerler

Aşağıdaki değerler kumpas ile ölçülerek doldurulmalıdır:

```yaml
# midea_m7_params.yaml (ROS2)
# Kaynak: /oem/product/config.ini
wheel_radius:          0.036   # m — tahmini (doğrulanmalı, PPR ölçümüyle hesaplanabilir)
wheel_separation:      0.2342  # m — m7_wheel_distance=0.2342 ✅ DOĞRULANDI
encoder_resolution:    2381    # pulse/devir — TAHMİNİ (2π×36mm / 0.095mm ≈ 2381)
meters_per_pulse:
  left:   0.000095             # m/pulse — m7_mcu_miles_per_left=0.095 mm/pulse ✅ DOĞRULANDI
  right:  0.000095             # m/pulse — m7_mcu_miles_per_right=0.095 mm/pulse ✅ DOĞRULANDI
```

### Ölçüm Yöntemi

1. **Çap**: Kumpas ile sol/sağ tekerlek çapını ölç
2. **Wheelbase**: İki tekerlek merkezi arası mesafeyi ölç
3. **PPR**: Tekerleği elle döndürürken seri log'dan pulse sayısını oku
4. **Doğrulama**: 1m düz, 360° dönüş testi yap

---

## 🔗 İlgili Dosyalar

- [01_encoder_genel_bakis.md](./01_encoder_genel_bakis.md)
- [02_mcu_haberlesme_protokolu.md](./02_mcu_haberlesme_protokolu.md)
- [04_ros2_entegrasyonu.md](./04_ros2_entegrasyonu.md)
