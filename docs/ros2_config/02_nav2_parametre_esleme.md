# Midea M7 Pro → ROS2 Nav2 Parametre Eşleme Tablosu

> **Kaynak**: `/oem/product/config.ini` | **Hedef**: ROS2 Nav2 config dosyaları

---

## ✅ Doğrulanmış Değerler

### 🔧 Donanım

| config.ini | Değer | ROS2 Karşılığı |
|---|---|---|
| `mcu_dev_name=/dev/ttyS2` | `/dev/ttyS2` | `encoder_node.mcu_port` |
| `mcu_baund=115200` | 115200 | `encoder_node.mcu_baud` |
| `mcu_interval=20` | 20ms (50Hz) | `encoder_node.mcu_interval` |
| `lidar_dev_name=/dev/ttyS1` | `/dev/ttyS1` | `lidar_node.port` |
| `lidar_baund=115200` | 115200 | `lidar_node.baud_rate` |
| `lidar_period=150` | 150ms → 6.67Hz | `lidar_node.frequency` |
| `lidar_min_dist=300` | 0.30m | `lidar_node.range_min` |
| `lidar_max_dist=6000` | 6.00m | `lidar_node.range_max` |

### 🚗 Kinematik

| config.ini | Değer | ROS2 Karşılığı |
|---|---|---|
| `m7_wheel_distance=0.2342` | 0.2342 m | `wheel_separation` |
| `m7_mcu_miles_per_left=0.095` | **0.000095 m/pulse** | `meters_per_pulse_left` |
| `m7_mcu_miles_per_right=0.095` | **0.000095 m/pulse** | `meters_per_pulse_right` |
| `motion_plan_radius=170` | 0.170m | `robot_radius` |

### 📡 Lidar TF

| config.ini | Değer | ROS2 (URDF) |
|---|---|---|
| `m7_transform_y=80` | 80mm → **x=0.080m** | `laser_joint.origin.x` |
| `m7_transform_theta=36.0` | 36.0° | `yaw = 0.6283 rad` |
| `OffsetAngle=19.0` | 19.0° | Lidar driver offset |
| `OffsetAngle2=-38.717` | -38.717° | İkincil lidar offset |

### 🗺️ Harita / SLAM

| config.ini | Değer | ROS2 Karşılığı |
|---|---|---|
| `motion_plan_gridmm=50` | 0.05m/hücre | `slam_toolbox.resolution` |
| `motion_plan_mapsize=20000` | 20m × 20m | `global_costmap.width/height` |
| `location_max_laser_dist=8000` | 8.0m | `amcl.laser_max_range` |
| `mapValue_free=255` | serbest | SLAM free eşiği |
| `mapValue_notprobe=128` | bilinmiyor | SLAM unknown eşiği |
| `mapValue_occupation=10` | engel | SLAM engel eşiği |

### ⚡ DWA Yerel Planlayıcı

| config.ini | Değer | Nav2 DWB |
|---|---|---|
| `dwa_max_line_speed_mms=300` | **0.30 m/s** | `FollowPath.max_vel_x` |
| `dwa_min_line_speed_mms=100` | **0.10 m/s** | `FollowPath.min_vel_x` |
| `dwa_max_angle_speed_mrads=1000` | **1.0 rad/s** | `FollowPath.max_vel_theta` |
| `dwa_line_acc_mmss=1000` | **1.0 m/s²** | `FollowPath.acc_lim_x` |
| `dwa_angle_acc_mradss=12000` | **12.0 rad/s²** | `FollowPath.acc_lim_theta` |
| `dwa_predict_time_length=1.0` | 1.0 s | `FollowPath.sim_time` |
| `dwa_weight_goal_head=0.8` | 0.8 | `GoalAlign.scale` |
| `dwa_weight_goal_dist=5.0` | 5.0 | `GoalDist.scale` |
| `dwa_weight_obstacle_dist=0.8` | 0.8 | `BaseObstacle.scale` |
| `dwa_obstacle_score_radius=240` | 0.24m | `inflation_radius` ≈ 0.30m |
| `path_plan_type=0` | A* | `use_astar: true` |

### 🗺️ Yerel Costmap

| config.ini | Değer | ROS2 |
|---|---|---|
| `local_plan_map_height=101` | 101 hücre | `local_costmap.height` |
| `local_plan_map_width=101` | 101 hücre | `local_costmap.width` |
| `local_plan_map_resolution=20` | 0.02m/hücre | `local_costmap.resolution` |

### 🎯 Navigasyon Toleransları

| config.ini | Değer | ROS2 |
|---|---|---|
| `nav_fail_pose_target_dist_threshold=3` | 3cm | `xy_goal_tolerance` ≈ 0.05m |
| `location_search_dist=2000` | 2.0m | AMCL arama mesafesi |
| `avoid_normal_dock_radius=360` | 0.36m | şarj kaçınma yarıçapı |

---

## ⚠️ Tahmini / Doğrulanmamış

| Parametre | Tahmini | Yöntem |
|---|---|---|
| `wheel_radius` | ~0.036m | Fiziksel ölçüm |
| `encoder_ppr` | ~2381 | 2π×36mm / 0.095mm |
| `lidar_z_height` | ~0.075m | Fiziksel ölçüm |
| Checksum tipi | XOR veya SUM | Binary analizi |
| `up_yawdegree` ölçeği | ×100 veya ×1000 | MCU log ile doğrula |

---

## 🔗 İlgili Dosyalar

- [./params/nav2_params.yaml](./params/nav2_params.yaml)
- [./urdf/midea_m7_pro.urdf](./urdf/midea_m7_pro.urdf)
- [./launch/midea_m7_bringup.launch.py](./launch/midea_m7_bringup.launch.py)
