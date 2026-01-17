from datetime import datetime, timedelta
from db_connection import Database
import logging

logger = logging.getLogger(__name__)

class DemandAggregationService:
    def __init__(self):
        self.db = Database()
    
    def aggregate_by_hour(self, start_time, end_time):
        sql = """
            SELECT
                DATE_FORMAT(pickup_datetime, '%%Y-%%m-%%d %%H:00:00') AS hour_slot,
                DATE_FORMAT(pickup_datetime, '%%Y-%%m-%%d') AS date_slot,
                HOUR(pickup_datetime) AS hour_of_day,
                COUNT(*) AS trip_count,
                AVG(passenger_count) AS avg_passengers,
                AVG(trip_distance) AS avg_distance,
                MIN(pickup_datetime) AS slot_start,
                MAX(pickup_datetime) AS slot_end
            FROM TRIP_RECORD
            WHERE pickup_datetime >= %s AND pickup_datetime <= %s
            GROUP BY hour_slot, date_slot, hour_of_day
            ORDER BY hour_slot ASC
        """
        
        try:
            results = self.db.execute_query(sql, (start_time, end_time))
            if results:
                max_count = max(row['trip_count'] for row in results)
                for row in results:
                    row['demand_index'] = (row['trip_count'] / max_count * 100) if max_count > 0 else 0
            return results
        except Exception as e:
            logger.error(f"按小时聚合失败: {e}")
            return []
    
    def aggregate_by_region_and_time(self, start_time, end_time):
        sql = """
            SELECT
                r.region_id,
                r.region_name,
                r.location_id,
                r.center_lat AS lat,
                r.center_lon AS lon,
                r.polygon_coords,
                COUNT(tr.trip_id) AS trip_count,
                AVG(tr.passenger_count) AS avg_passengers,
                AVG(tr.trip_distance) AS avg_distance
            FROM REGION r
            LEFT JOIN TRIP_RECORD tr ON r.region_id = tr.pickup_region_id
                AND tr.pickup_datetime BETWEEN %s AND %s
            GROUP BY r.region_id, r.region_name, r.location_id, r.center_lat, r.center_lon, r.polygon_coords
            HAVING trip_count > 0
            ORDER BY trip_count DESC
        """
        
        try:
            results = self.db.execute_query(sql, (start_time, end_time))
            if results:
                max_count = max(row['trip_count'] for row in results if row['trip_count'])
                for row in results:
                    if row['trip_count']:
                        row['demand_index'] = (row['trip_count'] / max_count * 100) if max_count > 0 else 0
                    else:
                        row['demand_index'] = 0
            return results
        except Exception as e:
            logger.error(f"按区域和时间聚合失败: {e}")
            return []
    
    def aggregate_by_region_and_slot_type(self, slot_type):
        sql = """
            SELECT
                r.region_id,
                r.region_name,
                r.center_lat AS lat,
                r.center_lon AS lon,
                COUNT(tr.trip_id) AS trip_count,
                AVG(tr.passenger_count) AS avg_passengers,
                AVG(tr.trip_distance) AS avg_distance
            FROM REGION r
            LEFT JOIN TRIP_RECORD tr ON r.region_id = tr.pickup_region_id
            LEFT JOIN TIME_SLOT ts ON tr.slot_id = ts.slot_id
            WHERE ts.slot_type = %s
            GROUP BY r.region_id, r.region_name, r.center_lat, r.center_lon
            HAVING trip_count > 0
            ORDER BY trip_count DESC
        """
        
        try:
            results = self.db.execute_query(sql, (slot_type,))
            if results:
                max_count = max(row['trip_count'] for row in results if row['trip_count'])
                for row in results:
                    if row['trip_count']:
                        row['demand_index'] = (row['trip_count'] / max_count * 100) if max_count > 0 else 0
                    else:
                        row['demand_index'] = 0
            return results
        except Exception as e:
            logger.error(f"按区域和时间段类型聚合失败: {e}")
            return []
