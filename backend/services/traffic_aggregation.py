"""
交通数据聚合服务
按时间和区域聚合路况数据
"""
from datetime import datetime, timedelta
from db_connection import Database
import logging

logger = logging.getLogger(__name__)

class TrafficAggregationService:
    """交通数据聚合服务"""
    
    def __init__(self):
        self.db = Database()
    
    def aggregate_by_hour(self, hours=24):
        """
        按小时聚合过去N小时的路况数据
        :param hours: 聚合的小时数，默认24小时
        :return: 聚合结果列表
        """
        sql = """
            SELECT
                DATE_FORMAT(record_time, '%%Y-%%m-%%d %%H:00:00') AS hour_slot,
                DATE_FORMAT(record_time, '%%Y-%%m-%%d') AS date_slot,
                HOUR(record_time) AS hour_of_day,
                AVG(congestion_index) AS avg_congestion,
                AVG(avg_speed) AS avg_speed,
                COUNT(*) AS record_count,
                MIN(record_time) AS slot_start,
                MAX(record_time) AS slot_end
            FROM TRAFFIC_RECORD
            WHERE record_time >= DATE_SUB(NOW(), INTERVAL %s HOUR)
            GROUP BY hour_slot, date_slot, hour_of_day
            ORDER BY hour_slot ASC
        """
        
        try:
            results = self.db.execute_query(sql, (hours,))
            return results
        except Exception as e:
            logger.error(f"按小时聚合失败: {e}")
            return []
    
    def aggregate_by_region_and_time(self, start_time, end_time):
        """
        按区域和时间范围聚合路况数据
        :param start_time: 开始时间（datetime）
        :param end_time: 结束时间（datetime）
        :return: 聚合结果列表
        """
        sql = """
            SELECT
                r.region_id,
                r.region_name,
                r.center_lat AS lat,
                r.center_lon AS lon,
                AVG(tr.congestion_index) AS congestion_index,
                AVG(tr.avg_speed) AS avg_speed,
                COUNT(tr.record_id) AS record_count
            FROM REGION r
            LEFT JOIN TRAFFIC_RECORD tr ON r.region_id = tr.region_id
                AND tr.record_time BETWEEN %s AND %s
            GROUP BY r.region_id, r.region_name, r.center_lat, r.center_lon
            ORDER BY r.region_id
        """
        
        try:
            results = self.db.execute_query(sql, (start_time, end_time))
            return results
        except Exception as e:
            logger.error(f"按区域和时间聚合失败: {e}")
            return []
    
    def aggregate_by_region_and_slot_type(self, slot_type):
        """
        按区域和时间段类型聚合路况数据
        :param slot_type: 时间段类型（如morning_rush）
        :return: 聚合结果列表
        """
        sql = """
            SELECT
                r.region_id,
                r.region_name,
                r.center_lat AS lat,
                r.center_lon AS lon,
                AVG(tr.congestion_index) AS congestion_index,
                AVG(tr.avg_speed) AS avg_speed,
                COUNT(tr.record_id) AS record_count
            FROM REGION r
            LEFT JOIN TRAFFIC_RECORD tr ON r.region_id = tr.region_id
            LEFT JOIN TIME_SLOT ts ON tr.slot_id = ts.slot_id
            WHERE ts.slot_type = %s
            GROUP BY r.region_id, r.region_name, r.center_lat, r.center_lon
            ORDER BY r.region_id
        """
        
        try:
            results = self.db.execute_query(sql, (slot_type,))
            return results
        except Exception as e:
            logger.error(f"按区域和时间段类型聚合失败: {e}")
            return []

