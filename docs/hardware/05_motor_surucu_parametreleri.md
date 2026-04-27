# Midea M7 Pro — Motor Sürme & Hız Parametreleri

> **Kaynak**: `/oem/product/config.ini` — DWA planlayıcı bölümü + binary analizi

---

## ⚡ Hız Limitleri

```ini
dwa_min_line_speed_mms    = 100    # 0.10 m/s
dwa_max_line_speed_mms    = 300    # 0.30 m/s
dwa_line_speed_resolution = 20     # 0.02 m/s adım
dwa_min_angle_speed_mrads = -1000  # -1.0 rad/s
dwa_max_angle_speed_mrads =  1000  # +1.0 rad/s
dwa_angle_speed_resolution = 100   # 0.1 rad/s adım
dwa_line_acc_mmss          = 1000  # 1.0 m/s²
dwa_angle_acc_mradss       = 12000 # 12.0 rad/s²
```

### ROS2 Karşılığı

| Değer | ROS2 Parametresi |
|---|---|
| 0.30 m/s | `max_vel_x` |
| 0.10 m/s | `min_vel_x` referansı |
| 1.0 rad/s | `max_vel_theta` |
| 1.0 m/s² | `acc_lim_x` |
| 12.0 rad/s² | `acc_lim_theta` |

---

## 🎛️ MCU Komut Fonksiyonları

```
SendSpeedTask        → lineer + açısal hız gönder (mm/s)
SendRobotSpeedTask   → robot hız görevi
sendTurn             → dönüş açısı gönder (derece)
```

Log:
```
%s - SendSpeedTask new ID: %d
%s - first set speed, v_left_wheel=%.3f, v_right_wheel=%.3f
%s - degree = %f in CMcuOperator::sendTurn(), transport %d
```

---

## 📊 MCU Heartbeat Telemetri

```
McuADv=%d          ← ADC voltaj
McuADa=%d          ← ADC akım (motor akımı)
wheelL=%d          ← sol encoder sayacı
wheelR=%d          ← sağ encoder sayacı
bldcMotorUnderload ← BLDC aşırı yük
```

## 🔋 Motor Akım Paketi

```
lWheel: %u    ← sol motor akımı
rWheel: %u    ← sağ motor akımı
mainBrush: %u ← ana fırça akımı
BLDCMotor: %u ← BLDC genel akım
```

## 🔄 Stuck Detection — PWM İzleme

```
ad_left / ad_right      ← motor ADC güç seviyesi
l_pwm_diff / r_pwm_diff ← PID düzeltme miktarı (0=düzgün, büyük=kayma)
```

---

## 🎯 Hareket Tipleri

```
ENavigationFoward  → Nokta-nokta (DWA)
ECoverageFoward    → Alan temizleme
EForwardWall       → Duvar takibi
ETurnLeft/Right    → Encoder tabanlı dönüş (angel=%d°)
EArroundBarrier    → Engel çevirme
EGotoCharge        → Şarj istasyonu
```

---

## 📐 ROS2 Motor Config Özeti

```yaml
motor_control:
  max_linear_speed:   0.30    # m/s
  min_linear_speed:   0.10    # m/s
  max_angular_speed:  1.0     # rad/s
  linear_accel:       1.0     # m/s²
  angular_accel:      12.0    # rad/s²
  wheel_separation:   0.2342  # m
  meters_per_pulse:   0.000095
```

> ⚠️ Motor PWM, MCU'nun dahili PID kontrolcüsü tarafından yönetilir.
> Navigation yazılımı yalnızca hedef hızı (mm/s) gönderir.
