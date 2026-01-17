-- 城市出租车需求高峰识别与可视化查询系统
-- 数据库Schema设计（满足3NF）

-- 创建数据库
CREATE DATABASE IF NOT EXISTS taxi_demand CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE taxi_demand;

-- 1. REGION表：城市区域信息（纽约市区域划分）
CREATE TABLE IF NOT EXISTS REGION (
    region_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '区域ID',
    region_name VARCHAR(100) NOT NULL COMMENT '区域名称',
    location_id INT COMMENT 'NYC TLC LocationID（1-263）',
    zone_name VARCHAR(200) COMMENT 'NYC TLC区域名称',
    borough VARCHAR(50) COMMENT '行政区',
    lat_min DECIMAL(10, 6) NOT NULL COMMENT '最小纬度',
    lat_max DECIMAL(10, 6) NOT NULL COMMENT '最大纬度',
    lon_min DECIMAL(10, 6) NOT NULL COMMENT '最小经度',
    lon_max DECIMAL(10, 6) NOT NULL COMMENT '最大经度',
    center_lat DECIMAL(10, 6) NOT NULL COMMENT '中心点纬度',
    center_lon DECIMAL(10, 6) NOT NULL COMMENT '中心点经度',
    polygon_coords JSON COMMENT '多边形坐标点（JSON数组，格式：[{"lat": 40.xxx, "lon": -73.xxx}, ...]）',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_region_name (region_name),
    INDEX idx_location_id (location_id),
    INDEX idx_borough (borough)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='城市区域表';

-- 2. TIME_SLOT表：时间段信息
CREATE TABLE IF NOT EXISTS TIME_SLOT (
    slot_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '时间段ID',
    start_time TIME NOT NULL COMMENT '开始时间',
    end_time TIME NOT NULL COMMENT '结束时间',
    slot_type VARCHAR(50) NOT NULL COMMENT '时间段类型（morning_rush/evening_rush/normal等）',
    description VARCHAR(200) COMMENT '时间段描述',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_slot_type (slot_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='时间段表';

-- 3. TRIP_RECORD表：出租车行程记录表
CREATE TABLE IF NOT EXISTS TRIP_RECORD (
    trip_id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '行程ID',
    pickup_datetime DATETIME NOT NULL COMMENT '上车时间',
    dropoff_datetime DATETIME COMMENT '下车时间',
    pickup_region_id INT COMMENT '上车区域ID',
    dropoff_region_id INT COMMENT '下车区域ID',
    slot_id INT COMMENT '时间段ID（基于pickup_datetime计算）',
    pickup_lat DECIMAL(10, 6) COMMENT '上车纬度',
    pickup_lon DECIMAL(10, 6) COMMENT '上车经度',
    dropoff_lat DECIMAL(10, 6) COMMENT '下车纬度',
    dropoff_lon DECIMAL(10, 6) COMMENT '下车经度',
    passenger_count INT DEFAULT 1 COMMENT '乘客数量',
    trip_distance DECIMAL(8, 2) COMMENT '行程距离（英里）',
    fare_amount DECIMAL(8, 2) COMMENT '费用（美元）',
    total_amount DECIMAL(8, 2) COMMENT '总费用（美元）',
    taxi_type VARCHAR(20) NOT NULL COMMENT '出租车类型（green/yellow）',
    payment_type INT COMMENT '支付类型',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (pickup_region_id) REFERENCES REGION(region_id) ON DELETE SET NULL ON UPDATE CASCADE,
    FOREIGN KEY (dropoff_region_id) REFERENCES REGION(region_id) ON DELETE SET NULL ON UPDATE CASCADE,
    FOREIGN KEY (slot_id) REFERENCES TIME_SLOT(slot_id) ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX idx_pickup_time (pickup_datetime),
    INDEX idx_pickup_region (pickup_region_id),
    INDEX idx_dropoff_region (dropoff_region_id),
    INDEX idx_slot_id (slot_id),
    INDEX idx_taxi_type (taxi_type),
    INDEX idx_pickup_datetime_region (pickup_datetime, pickup_region_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='出租车行程记录表';

-- 注意：REGION表的数据将从taxi_zones_4326.parquet文件导入
-- 使用 backend/scripts/import_taxi_zones.py 脚本导入
-- 这里不再插入初始网格数据

-- 插入初始数据：纽约市主要区域（基于网格划分）
-- 注意：此部分已废弃，区域数据将从taxi_zones文件导入
-- INSERT INTO REGION (region_name, lat_min, lat_max, lon_min, lon_max, center_lat, center_lon) VALUES
-- 第一行（最北）
('Grid-1-1', 40.8500, 40.9000, -74.3000, -74.2000, 40.8750, -74.2500),
('Grid-1-2', 40.8500, 40.9000, -74.2000, -74.1000, 40.8750, -74.1500),
('Grid-1-3', 40.8500, 40.9000, -74.1000, -74.0000, 40.8750, -74.0500),
('Grid-1-4', 40.8500, 40.9000, -74.0000, -73.9000, 40.8750, -73.9500),
('Grid-1-5', 40.8500, 40.9000, -73.9000, -73.8000, 40.8750, -73.8500),
('Grid-1-6', 40.8500, 40.9000, -73.8000, -73.7000, 40.8750, -73.7500),
-- 第二行
('Grid-2-1', 40.8000, 40.8500, -74.3000, -74.2000, 40.8250, -74.2500),
('Grid-2-2', 40.8000, 40.8500, -74.2000, -74.1000, 40.8250, -74.1500),
('Grid-2-3', 40.8000, 40.8500, -74.1000, -74.0000, 40.8250, -74.0500),
('Grid-2-4', 40.8000, 40.8500, -74.0000, -73.9000, 40.8250, -73.9500),
('Grid-2-5', 40.8000, 40.8500, -73.9000, -73.8000, 40.8250, -73.8500),
('Grid-2-6', 40.8000, 40.8500, -73.8000, -73.7000, 40.8250, -73.7500),
-- 第三行（Manhattan Uptown区域）
('Grid-3-1', 40.7500, 40.8000, -74.3000, -74.2000, 40.7750, -74.2500),
('Grid-3-2', 40.7500, 40.8000, -74.2000, -74.1000, 40.7750, -74.1500),
('Grid-3-3', 40.7500, 40.8000, -74.1000, -74.0000, 40.7750, -74.0500),
('Grid-3-4', 40.7500, 40.8000, -74.0000, -73.9000, 40.7750, -73.9500),
('Grid-3-5', 40.7500, 40.8000, -73.9000, -73.8000, 40.7750, -73.8500),
('Grid-3-6', 40.7500, 40.8000, -73.8000, -73.7000, 40.7750, -73.7500),
-- 第四行（Manhattan Midtown区域）
('Grid-4-1', 40.7000, 40.7500, -74.3000, -74.2000, 40.7250, -74.2500),
('Grid-4-2', 40.7000, 40.7500, -74.2000, -74.1000, 40.7250, -74.1500),
('Grid-4-3', 40.7000, 40.7500, -74.1000, -74.0000, 40.7250, -74.0500),
('Grid-4-4', 40.7000, 40.7500, -74.0000, -73.9000, 40.7250, -73.9500),
('Grid-4-5', 40.7000, 40.7500, -73.9000, -73.8000, 40.7250, -73.8500),
('Grid-4-6', 40.7000, 40.7500, -73.8000, -73.7000, 40.7250, -73.7500),
-- 第五行（Manhattan Downtown / Brooklyn区域）
('Grid-5-1', 40.6500, 40.7000, -74.3000, -74.2000, 40.6750, -74.2500),
('Grid-5-2', 40.6500, 40.7000, -74.2000, -74.1000, 40.6750, -74.1500),
('Grid-5-3', 40.6500, 40.7000, -74.1000, -74.0000, 40.6750, -74.0500),
('Grid-5-4', 40.6500, 40.7000, -74.0000, -73.9000, 40.6750, -73.9500),
('Grid-5-5', 40.6500, 40.7000, -73.9000, -73.8000, 40.6750, -73.8500),
('Grid-5-6', 40.6500, 40.7000, -73.8000, -73.7000, 40.6750, -73.7500),
-- 第六行（Brooklyn / Queens区域）
('Grid-6-1', 40.6000, 40.6500, -74.3000, -74.2000, 40.6250, -74.2500),
('Grid-6-2', 40.6000, 40.6500, -74.2000, -74.1000, 40.6250, -74.1500),
('Grid-6-3', 40.6000, 40.6500, -74.1000, -74.0000, 40.6250, -74.0500),
('Grid-6-4', 40.6000, 40.6500, -74.0000, -73.9000, 40.6250, -73.9500),
('Grid-6-5', 40.6000, 40.6500, -73.9000, -73.8000, 40.6250, -73.8500),
('Grid-6-6', 40.6000, 40.6500, -73.8000, -73.7000, 40.6250, -73.7500),
-- 第七行（最南）
('Grid-7-1', 40.5500, 40.6000, -74.3000, -74.2000, 40.5750, -74.2500),
('Grid-7-2', 40.5500, 40.6000, -74.2000, -74.1000, 40.5750, -74.1500),
('Grid-7-3', 40.5500, 40.6000, -74.1000, -74.0000, 40.5750, -74.0500),
('Grid-7-4', 40.5500, 40.6000, -74.0000, -73.9000, 40.5750, -73.9500),
('Grid-7-5', 40.5500, 40.6000, -73.9000, -73.8000, 40.5750, -73.8500),
('Grid-7-6', 40.5500, 40.6000, -73.8000, -73.7000, 40.5750, -73.7500),
-- 第八行（最南）
('Grid-8-1', 40.5000, 40.5500, -74.3000, -74.2000, 40.5250, -74.2500),
('Grid-8-2', 40.5000, 40.5500, -74.2000, -74.1000, 40.5250, -74.1500),
('Grid-8-3', 40.5000, 40.5500, -74.1000, -74.0000, 40.5250, -74.0500),
('Grid-8-4', 40.5000, 40.5500, -74.0000, -73.9000, 40.5250, -73.9500),
('Grid-8-5', 40.5000, 40.5500, -73.9000, -73.8000, 40.5250, -73.8500),
('Grid-8-6', 40.5000, 40.5500, -73.8000, -73.7000, 40.5250, -73.7500);

-- 插入时间段数据：早高峰、晚高峰等
INSERT INTO TIME_SLOT (start_time, end_time, slot_type, description) VALUES
('07:00:00', '09:00:00', 'morning_rush', '早高峰'),
('17:00:00', '19:00:00', 'evening_rush', '晚高峰'),
('09:00:00', '17:00:00', 'normal', '正常时段'),
('19:00:00', '23:00:00', 'night', '夜间时段'),
('23:00:00', '07:00:00', 'late_night', '深夜时段');
