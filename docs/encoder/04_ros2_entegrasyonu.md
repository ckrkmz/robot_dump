# ROS2 Entegrasyon Rehberi — Encoder & Odometri

## 📌 Genel

Bu dosya, Midea M7 Pro'nun encoder verilerini ROS2 Nav2 stack'ine nasıl entegre edeceğini açıklar. ESP32-S3 MCU'dan gelen ham seri veriyi `nav_msgs/Odometry` mesajına dönüştürme sürecini kapsar.

---

## 🏗️ ROS2 Mimari

```
ESP32-S3 (MCU)
    │ UART (binary protocol)
    ▼
Raspberry Pi 4
    │
    ├── encoder_node (Python/C++)
    │     ├── Seri portu oku
    │     ├── DealWithWheelCount() → odometri hesapla
    │     └── Publish: /odom (nav_msgs/Odometry)
    │                  /tf   (odom → base_link)
    │
    ├── imu_node
    │     └── Publish: /imu (sensor_msgs/Imu)
    │
    └── Nav2 Stack
          ├── SLAM Toolbox → /map
          └── Nav2 → /cmd_vel → encoder_node → ESP32
```

---

## 📦 ROS2 Paket Yapısı (Önerilen)

```
~/ros2_ws/src/
├── midea_m7_bringup/
│   ├── launch/
│   │   └── encoder.launch.py
│   └── config/
│       └── midea_m7_params.yaml
│
└── midea_m7_hardware/
    ├── midea_m7_hardware/
    │   ├── __init__.py
    │   ├── encoder_node.py       ← Ana encoder node
    │   ├── mcu_protocol.py       ← UnpackMcuData karşılığı
    │   └── odometry.py           ← Kinematik hesaplama
    ├── package.xml
    └── setup.py
```

---

## 🐍 encoder_node.py (Temel Yapı)

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import serial
import math
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster

class EncoderNode(Node):
    def __init__(self):
        super().__init__('encoder_node')
        
        # Parametreler
        self.declare_parameter('serial_port', '/dev/ttyUSB0')
        self.declare_parameter('baud_rate', 115200)
        self.declare_parameter('miles_per_left',  0.000210)  # m/pulse — ölçülecek
        self.declare_parameter('miles_per_right', 0.000210)  # m/pulse — ölçülecek
        self.declare_parameter('wheelbase', 0.200)           # m — ölçülecek
        
        # Publisher'lar
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Durum değişkenleri
        self.x, self.y, self.theta = 0.0, 0.0, 0.0
        self.last_time = self.get_clock().now()
        
        # Seri port
        port = self.get_parameter('serial_port').value
        baud = self.get_parameter('baud_rate').value
        self.ser = serial.Serial(port, baud, timeout=0.1)
        
        # Timer — 50Hz'de oku
        self.timer = self.create_timer(0.02, self.read_mcu)
    
    def read_mcu(self):
        """MCU'dan seri veri oku ve odometri hesapla"""
        data = self.unpack_mcu_data()
        if data is None:
            return
        
        left_count, right_count, yaw_degree = data
        self.update_odometry(left_count, right_count)
    
    def unpack_mcu_data(self):
        """
        MCU binary protokolünü parse et (0x0A_0xA1 odometri paketi)
        DealWithWheelCount karşılığı
        """
        # TODO: Gerçek protokol yapısı doğrulanmalı
        # Bu şablon — tam implementasyon gerekiyor
        try:
            raw = self.ser.read(64)
            if len(raw) < 8:
                return None
            
            # FindHeadFlag
            head_idx = -1
            for i in range(len(raw) - 1):
                if raw[i] == 0x0A and raw[i+1] == 0xA1:
                    head_idx = i
                    break
            
            if head_idx == -1:
                return None
            
            # CheckSum doğrula
            # ... implementasyon gerekiyor
            
            # Payload parse
            offset = head_idx + 2
            left_count  = int.from_bytes(raw[offset:offset+2],   'little', signed=True)
            right_count = int.from_bytes(raw[offset+2:offset+4], 'little', signed=True)
            yaw_degree  = int.from_bytes(raw[offset+4:offset+6], 'little', signed=True)
            
            return left_count, right_count, yaw_degree
        except Exception as e:
            self.get_logger().warn(f'MCU parse error: {e}')
            return None
    
    def update_odometry(self, left_count, right_count):
        """DealWithWheelCount + kinematik model"""
        mpl = self.get_parameter('miles_per_left').value
        mpr = self.get_parameter('miles_per_right').value
        wb  = self.get_parameter('wheelbase').value
        
        # Delta mesafe (03_odometri_matematigi.md)
        delta_left  = left_count  * mpl
        delta_right = right_count * mpr
        
        delta_d     = (delta_left + delta_right) / 2.0
        delta_theta = (delta_right - delta_left) / wb
        
        # Pose güncelle
        self.x     += delta_d * math.cos(self.theta + delta_theta / 2.0)
        self.y     += delta_d * math.sin(self.theta + delta_theta / 2.0)
        self.theta += delta_theta
        
        # Zaman
        now = self.get_clock().now()
        dt  = (now - self.last_time).nanoseconds * 1e-9
        self.last_time = now
        
        # Hız
        v_linear  = delta_d     / dt if dt > 0 else 0.0
        v_angular = delta_theta / dt if dt > 0 else 0.0
        
        self.publish_odom(now, v_linear, v_angular)
    
    def publish_odom(self, stamp, v_lin, v_ang):
        """nav_msgs/Odometry ve TF yayınla"""
        import tf_transformations
        quat = tf_transformations.quaternion_from_euler(0, 0, self.theta)
        
        # Odometry mesajı
        odom = Odometry()
        odom.header.stamp    = stamp.to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id  = 'base_link'
        
        odom.pose.pose.position.x  = self.x
        odom.pose.pose.position.y  = self.y
        odom.pose.pose.orientation.x = quat[0]
        odom.pose.pose.orientation.y = quat[1]
        odom.pose.pose.orientation.z = quat[2]
        odom.pose.pose.orientation.w = quat[3]
        
        odom.twist.twist.linear.x  = v_lin
        odom.twist.twist.angular.z = v_ang
        
        self.odom_pub.publish(odom)
        
        # TF
        t = TransformStamped()
        t.header         = odom.header
        t.child_frame_id = 'base_link'
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.rotation      = odom.pose.pose.orientation
        self.tf_broadcaster.sendTransform(t)


def main():
    rclpy.init()
    node = EncoderNode()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
```

---

## ⚙️ Parametre Dosyası

```yaml
# config/midea_m7_params.yaml
encoder_node:
  ros__parameters:
    serial_port:       '/dev/ttyUSB0'   # veya /dev/ttyACM0
    baud_rate:         115200
    
    # Fiziksel parametreler — ölçülmesi gerekiyor!
    miles_per_left:    0.000210         # m/pulse
    miles_per_right:   0.000210         # m/pulse
    wheelbase:         0.200            # m (iki tekerlek merkezi arası)
    
    # TF frame'leri
    odom_frame:        'odom'
    base_frame:        'base_link'
    
    # Publish rate
    publish_rate:      50.0             # Hz
```

---

## 🚀 Launch Dosyası

```python
# launch/encoder.launch.py
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='midea_m7_hardware',
            executable='encoder_node',
            name='encoder_node',
            parameters=['config/midea_m7_params.yaml'],
            output='screen',
            remappings=[
                ('/odom', '/odom'),
            ]
        ),
    ])
```

---

## 🧪 Test ve Doğrulama

### Encoder Kalibrasyon Testi

```bash
# 1. encoder_node başlat
ros2 run midea_m7_hardware encoder_node

# 2. Odometri değerlerini izle
ros2 topic echo /odom | grep -A3 "position"

# 3. Robotu tam 1m düz sürdür — x ≈ 1.0 olmalı
# 4. Robotu tam 360° döndür — theta ≈ 2π olmalı (± 5%)
```

### RViz2 ile Görsel Doğrulama

```bash
ros2 run rviz2 rviz2 -d config/odom_check.rviz
# /odom topic'i, TF ağacı ve robot modeli kontrol et
```

### Log İzleme

```bash
# Encoder ham değerlerini gör
ros2 run rqt_console rqt_console

# Stuck detection logları
ros2 topic echo /diagnostics
```

---

## ⚠️ Bilinen Sorunlar ve Çözümler

| Sorun | Belirti | Çözüm |
|---|---|---|
| Yanlış `miles_per_pulse` | Odometri kayıyor | Kalibrasyon testi yap |
| Yanlış `wheelbase` | Dönüş açısı yanlış | Fiziksel ölçüm yap |
| Timestamp gecikmesi | SLAM drift | Serial buffer temizle |
| Checksum hatası | Veri atlıyor | Baud rate kontrol et |
| Encoder sayıcı overflow | Ani sıçramalar | `int16_t` sınırını kontrol et |

---

## 🔗 İlgili Dosyalar

- [01_encoder_genel_bakis.md](./01_encoder_genel_bakis.md)
- [02_mcu_haberlesme_protokolu.md](./02_mcu_haberlesme_protokolu.md)
- [03_odometri_matematigi.md](./03_odometri_matematigi.md)
