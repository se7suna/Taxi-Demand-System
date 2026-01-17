-- 导入NYC TLC Taxi Zones数据
-- 基于taxi_zones_4326.parquet文件

USE taxi_demand;

-- 更新REGION表，添加多边形坐标字段
ALTER TABLE REGION 
ADD COLUMN IF NOT EXISTS polygon_coords JSON COMMENT '多边形坐标点（JSON数组，格式：[{lat, lon}, ...]）',
ADD COLUMN IF NOT EXISTS zone_name VARCHAR(200) COMMENT 'NYC TLC区域名称',
ADD COLUMN IF NOT EXISTS borough VARCHAR(50) COMMENT '行政区';

-- 如果REGION表已有数据，先清空（因为要重新导入taxi zones数据）
-- TRUNCATE TABLE REGION;

-- 注意：taxi_zones数据将通过Python脚本导入，这里只定义表结构

