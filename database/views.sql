-- 数据库视图定义
-- 用于简化高频查询

USE taxi_demand;

-- 视图1：区域-时间段需求聚合视图
CREATE OR REPLACE VIEW region_slot_demand AS
SELECT
    r.region_id,
    r.region_name,
    r.center_lat,
    r.center_lon,
    ts.slot_id,
    ts.slot_type,
    ts.start_time,
    ts.end_time,
    COUNT(tr.trip_id) AS trip_count,
    AVG(tr.passenger_count) AS avg_passengers,
    AVG(tr.trip_distance) AS avg_distance,
    AVG(tr.fare_amount) AS avg_fare
FROM REGION r
LEFT JOIN TRIP_RECORD tr ON r.region_id = tr.pickup_region_id
LEFT JOIN TIME_SLOT ts ON tr.slot_id = ts.slot_id
GROUP BY r.region_id, r.region_name, r.center_lat, r.center_lon, ts.slot_id, ts.slot_type, ts.start_time, ts.end_time;

-- 视图2：小时级需求时间轴视图（用于24小时时间轴查询）
CREATE OR REPLACE VIEW hourly_demand_timeline AS
SELECT
    DATE_FORMAT(pickup_datetime, '%Y-%m-%d %H:00:00') AS hour_slot,
    DATE_FORMAT(pickup_datetime, '%Y-%m-%d') AS date_slot,
    HOUR(pickup_datetime) AS hour_of_day,
    COUNT(*) AS trip_count,
    COUNT(*) * 100.0 / (SELECT MAX(trip_count) FROM (
        SELECT COUNT(*) AS trip_count
        FROM TRIP_RECORD
        WHERE pickup_datetime >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
        GROUP BY DATE_FORMAT(pickup_datetime, '%Y-%m-%d %H:00:00')
    ) AS subquery) AS demand_index,
    AVG(passenger_count) AS avg_passengers,
    MIN(pickup_datetime) AS slot_start,
    MAX(pickup_datetime) AS slot_end
FROM TRIP_RECORD
WHERE pickup_datetime >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
GROUP BY hour_slot, date_slot, hour_of_day
ORDER BY hour_slot DESC;

-- 视图3：区域需求热力图视图（用于空间热力图查询）
CREATE OR REPLACE VIEW region_heatmap_data AS
SELECT
    r.region_id,
    r.region_name,
    r.center_lat AS lat,
    r.center_lon AS lon,
    r.lat_min,
    r.lat_max,
    r.lon_min,
    r.lon_max,
    COUNT(tr.trip_id) AS trip_count,
    COUNT(tr.trip_id) * 100.0 / (SELECT MAX(trip_count) FROM (
        SELECT COUNT(*) AS trip_count
        FROM TRIP_RECORD
        GROUP BY pickup_region_id
    ) AS subquery) AS demand_index,
    AVG(tr.passenger_count) AS avg_passengers
FROM REGION r
LEFT JOIN TRIP_RECORD tr ON r.region_id = tr.pickup_region_id
GROUP BY r.region_id, r.region_name, r.center_lat, r.center_lon, r.lat_min, r.lat_max, r.lon_min, r.lon_max;
