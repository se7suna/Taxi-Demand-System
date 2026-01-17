-- 清空数据库数据（用于重新导入）
-- 注意：此操作会删除所有数据，请谨慎使用

USE taxi_demand;

-- 禁用外键检查（临时）
SET FOREIGN_KEY_CHECKS = 0;

-- 清空所有表
TRUNCATE TABLE TRIP_RECORD;
TRUNCATE TABLE REGION;
-- TIME_SLOT表保留（时间段定义不需要清空）

-- 重新启用外键检查
SET FOREIGN_KEY_CHECKS = 1;

-- 显示清空结果
SELECT 'TRIP_RECORD' AS table_name, COUNT(*) AS count FROM TRIP_RECORD
UNION ALL
SELECT 'REGION', COUNT(*) FROM REGION
UNION ALL
SELECT 'TIME_SLOT', COUNT(*) FROM TIME_SLOT;

