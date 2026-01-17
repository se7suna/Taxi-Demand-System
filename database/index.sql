-- 数据库索引优化
-- 用于提高查询性能

USE taxi_demand;

-- TRIP_RECORD表的索引（已在schema中创建，这里列出作为参考）
-- CREATE INDEX idx_pickup_time ON TRIP_RECORD(pickup_datetime);
-- CREATE INDEX idx_pickup_region ON TRIP_RECORD(pickup_region_id);
-- CREATE INDEX idx_dropoff_region ON TRIP_RECORD(dropoff_region_id);
-- CREATE INDEX idx_slot_id ON TRIP_RECORD(slot_id);
-- CREATE INDEX idx_taxi_type ON TRIP_RECORD(taxi_type);
-- CREATE INDEX idx_pickup_datetime_region ON TRIP_RECORD(pickup_datetime, pickup_region_id);

-- 复合索引：用于时间范围查询 + 区域查询
CREATE INDEX idx_trip_pickup_time_region ON TRIP_RECORD(pickup_datetime, pickup_region_id);

-- 复合索引：用于时间段 + 区域聚合查询
CREATE INDEX idx_trip_slot_region ON TRIP_RECORD(slot_id, pickup_region_id);

-- 时间范围查询优化索引（用于24小时时间轴查询）
CREATE INDEX idx_trip_pickup_date_hour ON TRIP_RECORD(DATE(pickup_datetime), HOUR(pickup_datetime));

-- REGION表的空间查询索引
CREATE INDEX idx_region_coords ON REGION(lat_min, lat_max, lon_min, lon_max);
