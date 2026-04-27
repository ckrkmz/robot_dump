# Midea M7 Pro → ROS2 Nav2 Parametre Eşleme Tablosu

> **Kaynak**: `/oem/product/config.ini` (robot dosya sistemi dump)  
> **Hedef**: ROS2 Nav2 config dosyaları

---

## ✅ Doğrulanmış Değerler (config.ini'den)

### 🔧 Donanım

| config.ini Parametresi | Değer | ROS2 Karşılığı | Dosya |
|---|---|---|---|
| `robot_type=1` | M7 Pro | — | `nav2_params.yaml` |
| `mcu_dev_name=/dev/ttyS2` | `/dev/ttyS2` | `encoder_node.mcu_port` | `nav2_params.yaml` |
| `mcu_baund=115200` | 115200 bps | `encoder_node.mcu_baud` | `nav2_params.yaml` |
| `mcu_interval=20` | 20 ms (50Hz) | `encoder_node.mcu_interval` | `nav2_params.yaml` |
| `lidar_dev_name=/dev/ttyS1` | `/dev/ttyS1` | `lidar_node.port` | `nav2_params.yaml` |
| `lidar_baund=115200` | 115200 bps | `lidar_node.baud_rate` | `nav2_params.yaml` |
| `lidar_period=150` | 150ms → 6.67Hz | `lidar_node.frequency` | `nav2_params.yaml` |
| `lidar_min_dist=300` | 300mm → 0.30m | `lidar_node.range_min` | `nav2_params.yaml` |
| `lidar_max_dist=6000` | 6000mm → 6.00m | `lidar_node.range_max` | `nav2_params.yaml` |

### 🚗 Kinematik

| config.ini Parametresi | Değer | ROS2 Karşılığı | Dosya |
|---|---|---|---|
| `m7_wheel_distance=0.2342` | 0.2342 m | `encoder_node.wheel_separation` | `nav2_params.yaml` |
| `m7_mcu_miles_per_left=0.095` | 0.095 mm/pulse → **0.000095 m/pulse** | `encoder_node.meters_per_pulse_left` | `nav2_params.yaml` |
| `m7_mcu_miles_per_right=0.095` | 0.095 mm/pulse → **0.000095 m/pulse** | `encoder_node.meters_per_pulse_right` | `nav2_params.yaml` |
| `motion_plan_radius=170` | 170mm → **0.170m** | `robot_radius` (tüm costmap'ler) | `nav2_params.yaml` |

### 📡 Lidar TF (Transform)

| config.ini Parametresi | Değer | ROS2 Karşılığı | Dosya |
|---|---|---|---|
| `m7_transform_x=0` | 0mm | `laser_joint.origin.x = 0.080` | `midea_m7_pro.urdf.xml` |
| `m7_transform_y=80` | 80mm ileri | `laser_joint.origin.x = 0.080` ¹ | `midea_m7_pro.urdf.xml` |
| `m7_transform_z=0` | 0mm | `laser_joint.origin.z = 0.075` ² | `midea_m7_pro.urdf.xml` |
| `m7_transform_theta=36.0` | 36.0° | `laser_joint.origin.yaw = 0.6283 rad` | `midea_m7_pro.urdf.xml` |
| `OffsetAngle=19.0` (laserconfig.ini) | 19.0° | Lidar driver offset | `nav2_params.yaml` |
| `OffsetAngle2=-38.717` (laserconfig.ini) | -38.717° | İkincil lidar offset | `nav2_params.yaml` |

> ¹ Orijinal sistemde Y = ileri, ROS2'de X = ileri (REP103 dönüşümü)  
> ² Z tahmini — lidar yüksekliği fiziksel ölçüm gerektirir

### 🗺️ Harita / SLAM

| config.ini Parametresi | Değer | ROS2 Karşılığı | Dosya |
|---|---|---|---|
| `motion_plan_gridmm=50` | 50mm → **0.05m/hücre** | `slam_toolbox.resolution`, `global_costmap.resolution` | `nav2_params.yaml` |
| `motion_plan_mapsize=20000` | 20000mm → **20m × 20m** | `global_costmap.width/height` | `nav2_params.yaml` |
| `location_max_laser_dist=8000` | 8000mm → **8.0m** | `amcl.laser_max_range`, SLAM tarama menzili | `nav2_params.yaml` |
| `areasize=4000` | 4000mm → 4m (referans alan) | harita başlangıç alanı | `nav2_params.yaml` |
| `mapValue_occupation=10` | 10/255 | Engel eşiği referansı | — |
| `mapValue_notprobe=128` | 128/255 → bilinmeyen | SLAM toolbox unknown eşiği | — |
| `mapValue_free=255` | 255/255 → serbest | SLAM toolbox free eşiği | — |

### ⚡ DWA Yerel Planlayıcı

| config.ini Parametresi | Değer | ROS2 DWB Karşılığı | Dosya |
|---|---|---|---|
| `dwa_max_line_speed_mms=300` | 300mm/s → **0.30 m/s** | `FollowPath.max_vel_x` | `nav2_params.yaml` |
| `dwa_min_line_speed_mms=100` | 100mm/s → **0.10 m/s** | `FollowPath.min_vel_x` (uygun) | `nav2_params.yaml` |
| `dwa_max_angle_speed_mrads=1000` | 1000mrad/s → **1.0 rad/s** | `FollowPath.max_vel_theta` | `nav2_params.yaml` |
| `dwa_min_angle_speed_mrads=-1000` | -1000mrad/s → **-1.0 rad/s** | `FollowPath.min_vel_theta` (implicit) | `nav2_params.yaml` |
| `dwa_line_acc_mmss=1000` | 1000mm/s² → **1.0 m/s²** | `FollowPath.acc_lim_x` | `nav2_params.yaml` |
| `dwa_angle_acc_mradss=12000` | 12000mrad/s² → **12.0 rad/s²** | `FollowPath.acc_lim_theta` | `nav2_params.yaml` |
| `dwa_predict_time_length=1.0` | 1.0 s | `FollowPath.sim_time` | `nav2_params.yaml` |
| `dwa_predict_intervel=0.05` | 0.05 s | `FollowPath.sim_granularity` | `nav2_params.yaml` |
| `dwa_window_length=0.05` | 0.05 s | `FollowPath.angular_sim_granularity` | `nav2_params.yaml` |
| `dwa_weight_goal_head=0.8` | 0.8 | `FollowPath.GoalAlign.scale` (ölçeklendi) | `nav2_params.yaml` |
| `dwa_weight_goal_dist=5.0` | 5.0 | `FollowPath.GoalDist.scale` (ölçeklendi) | `nav2_params.yaml` |
| `dwa_weight_obstacle_dist=0.8` | 0.8 | `FollowPath.BaseObstacle.scale` | `nav2_params.yaml` |
| `dwa_obstacle_score_radius=240` | 240mm → **0.24m** | `inflation_layer.inflation_radius` ≈ 0.30m | `nav2_params.yaml` |
| `dwa_collision_checking_bias=30` | 30mm → 0.03m | ek güvenlik marjı | — |
| `path_plan_type=0` | 0 → **A\*** | `GridBased.use_astar: true` | `nav2_params.yaml` |
| `use_dwa=1` | DWA aktif | `FollowPath.plugin: dwb_core::DWBLocalPlanner` | `nav2_params.yaml` |

### 🗺️ Yerel Harita (LocalPlanMap)

| config.ini Parametresi | Değer | ROS2 Karşılığı | Dosya |
|---|---|---|---|
| `local_plan_map_height=101` | 101 hücre | `local_costmap.height = 101 × 0.02 = 2.02m` | `nav2_params.yaml` |
| `local_plan_map_width=101` | 101 hücre | `local_costmap.width = 101 × 0.02 = 2.02m` | `nav2_params.yaml` |
| `local_plan_map_resolution=20` | 20mm → **0.02m/hücre** | `local_costmap.resolution` | `nav2_params.yaml` |
| `local_plan_map_robot_radius=170` | 170mm → 0.170m | `local_costmap.robot_radius` | `nav2_params.yaml` |

### 🎯 Navigasyon Toleransları

| config.ini Parametresi | Değer | ROS2 Karşılığı | Dosya |
|---|---|---|---|
| `nav_fail_pose_target_dist_threshold=3` | 3 cm | `general_goal_checker.xy_goal_tolerance` ≈ 0.05m | `nav2_params.yaml` |
| `nav_fail_pose_src_dist_threshold=20` | 20 cm | kurtarma mesafesi referansı | — |
| `location_search_dist=2000` | 2000mm → 2.0m | AMCL yeniden konumlandırma arama mesafesi | `nav2_params.yaml` |
| `location_min_score=110` | 110/255 | AMCL min eşik | `nav2_params.yaml` |
| `avoid_normal_dock_radius=360` | 360mm → 0.36m | şarj ünitesi kaçınma yarıçapı | — |

---

## ⚠️ Tahmini / Doğrulanmamış Değerler

| Parametre | Tahmini Değer | Yöntem |
|---|---|---|
| `wheel_radius` | ~0.036m (72mm çap) | Fiziksel ölçüm + PPR log analizi |
| `encoder_ppr` | ~2381 PPR | 2π×36mm / 0.095mm ≈ 2381 |
| `lidar_z_height` | ~0.075m | Fiziksel ölçüm |
| Checksum tipi | XOR veya SUM | `UnpackMcuData` binary analizi |
| Header sync byte | bilinmiyor | `FindHeadFlag` binary analizi |

---

## 📂 Oluşturulan Dosyalar

| Dosya | Açıklama | Nereye Kopyalanır |
|---|---|---|
| `nav2_params.yaml` | Tam Nav2 parametre seti | `midea_m7_bringup/config/` |
| `midea_m7_pro.urdf.xml` | Robot URDF modeli | `midea_m7_bringup/urdf/midea_m7_pro.urdf` |
| `midea_m7_bringup.launch.py` | Bringup launch dosyası | `midea_m7_bringup/launch/` |
| `midea_m7_params.yaml` | Ham parametre özeti | referans |

---

## 🚀 Kullanım

```bash
# SLAM (haritalama) modu:
ros2 launch midea_m7_bringup midea_m7_bringup.launch.py slam:=True

# Navigasyon (varolan harita) modu:
ros2 launch midea_m7_bringup midea_m7_bringup.launch.py \
  slam:=False \
  map:=/path/to/map.yaml
```
