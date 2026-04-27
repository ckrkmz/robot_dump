# ROS2 Entegrasyon Rehberi — Encoder & Odometri

## 📌 Genel

Bu dosya, Midea M7 Pro'nun encoder verilerini ROS2 Nav2 stack'ine nasıl entegre edeceğini açıklar.

---

## 🏗️ ROS2 Mimari

```
ESP32-S3 (MCU)
    │ UART (binary protocol) /dev/ttyS2, 115200
    ▼
Raspberry Pi 4
    │
    ├── encoder_node
    │     ├── /odom (nav_msgs/Odometry)
    │     └── /tf   (odom → base_link)
    │
    ├── imu_node
    │     └── /imu (sensor_msgs/Imu)
    │
    ├── lidar_node (YDLIDAR)
    │     └── /scan (sensor_msgs/LaserScan)
    │
    └── Nav2 Stack
          ├── SLAM Toolbox → /map
          └── Nav2 → /cmd_vel → encoder_node → ESP32
```

---

## 📦 ROS2 Paket Yapısı

```
~/ros2_ws/src/
├── midea_m7_bringup/
│   ├── launch/
│   │   └── midea_m7_bringup.launch.py
│   ├── config/
│   │   └── nav2_params.yaml
│   └── urdf/
│       └── midea_m7_pro.urdf
│
└── midea_m7_hardware/
    ├── midea_m7_hardware/
    │   ├── encoder_node.py
    │   ├── mcu_protocol.py
    │   └── odometry.py
    ├── package.xml
    └── setup.py
```

---

## 🐍 encoder_node.py (Temel Yapı)

```python
#!/usr/bin/env python3
import rclpy, serial, math
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster

class EncoderNode(Node):
    def __init__(self):
        super().__init__('encoder_node')
        self.declare_parameter('serial_port',    '/dev/ttyS2')
        self.declare_parameter('baud_rate',      115200)
        self.declare_parameter('miles_per_left',  0.000095)  # m7_mcu_miles_per_left
        self.declare_parameter('miles_per_right', 0.000095)  # m7_mcu_miles_per_right
        self.declare_parameter('wheelbase',       0.2342)    # m7_wheel_distance

        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        self.x = self.y = self.theta = 0.0
        self.last_time = self.get_clock().now()

        port = self.get_parameter('serial_port').value
        baud = self.get_parameter('baud_rate').value
        self.ser = serial.Serial(port, baud, timeout=0.1)
        self.timer = self.create_timer(0.02, self.read_mcu)  # 50Hz

    def read_mcu(self):
        data = self.unpack_0x0A_0xA1()
        if data:
            left_count, right_count, _ = data
            self.update_odometry(left_count, right_count)

    def unpack_0x0A_0xA1(self):
        raw = self.ser.read(64)
        for i in range(len(raw) - 1):
            if raw[i] == 0x0A and raw[i+1] == 0xA1:
                offset = i + 2
                left  = int.from_bytes(raw[offset:offset+2],   'little', signed=True)
                right = int.from_bytes(raw[offset+2:offset+4], 'little', signed=True)
                yaw   = int.from_bytes(raw[offset+4:offset+6], 'little', signed=True)
                return left, right, yaw
        return None

    def update_odometry(self, left_count, right_count):
        mpl = self.get_parameter('miles_per_left').value
        mpr = self.get_parameter('miles_per_right').value
        wb  = self.get_parameter('wheelbase').value

        dl = left_count  * mpl
        dr = right_count * mpr
        dd = (dl + dr) / 2.0
        dt_theta = (dr - dl) / wb

        self.x     += dd * math.cos(self.theta + dt_theta / 2.0)
        self.y     += dd * math.sin(self.theta + dt_theta / 2.0)
        self.theta += dt_theta

        now = self.get_clock().now()
        dt  = (now - self.last_time).nanoseconds * 1e-9
        self.last_time = now
        v_lin = dd / dt if dt > 0 else 0.0
        v_ang = dt_theta / dt if dt > 0 else 0.0
        self.publish_odom(now, v_lin, v_ang)

    def publish_odom(self, stamp, v_lin, v_ang):
        from tf_transformations import quaternion_from_euler
        q = quaternion_from_euler(0, 0, self.theta)
        odom = Odometry()
        odom.header.stamp    = stamp.to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id  = 'base_link'
        odom.pose.pose.position.x  = self.x
        odom.pose.pose.position.y  = self.y
        odom.pose.pose.orientation.x = q[0]
        odom.pose.pose.orientation.y = q[1]
        odom.pose.pose.orientation.z = q[2]
        odom.pose.pose.orientation.w = q[3]
        odom.twist.twist.linear.x  = v_lin
        odom.twist.twist.angular.z = v_ang
        self.odom_pub.publish(odom)

        t = TransformStamped()
        t.header = odom.header
        t.child_frame_id = 'base_link'
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.rotation = odom.pose.pose.orientation
        self.tf_broadcaster.sendTransform(t)

def main():
    rclpy.init()
    rclpy.spin(EncoderNode())

if __name__ == '__main__':
    main()
```

---

## 🧪 Test Komutları

```bash
# SLAM modu:
ros2 launch midea_m7_bringup midea_m7_bringup.launch.py slam:=True

# Navigasyon modu:
ros2 launch midea_m7_bringup midea_m7_bringup.launch.py slam:=False map:=/path/to/map.yaml

# Odometri izle:
ros2 topic echo /odom | grep -A3 "position"

# 1m düz git, x ≈ 1.0 olmalı; 360° dön, theta ≈ 2π olmalı
```

---

## ⚠️ Bilinen Sorunlar

| Sorun | Belirti | Çözüm |
|---|---|---|
| Yanlış `miles_per_pulse` | Odometri kayıyor | Kalibrasyon testi yap |
| Yanlış `wheelbase` | Dönüş açısı yanlış | Fiziksel ölçüm yap |
| Timestamp gecikmesi | SLAM drift | Serial buffer temizle |
| Checksum hatası | Veri atlıyor | Baud rate kontrol et |

---

## 🔗 İlgili Dosyalar

- [../hardware/01_encoder_genel_bakis.md](../hardware/01_encoder_genel_bakis.md)
- [../hardware/02_mcu_haberlesme_protokolu.md](../hardware/02_mcu_haberlesme_protokolu.md)
- [./params/nav2_params.yaml](./params/nav2_params.yaml)
