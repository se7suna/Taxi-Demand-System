from datetime import datetime, time, timedelta
from db_connection import Database
import logging

logger = logging.getLogger(__name__)

class PeakIdentificationService:
    def __init__(self):
        self.db = Database()
    
    def get_slot_by_type(self, slot_type):
        sql = """
            SELECT slot_id, start_time, end_time, slot_type, description
            FROM TIME_SLOT
            WHERE slot_type = %s
            LIMIT 1
        """
        result = self.db.execute_query(sql, (slot_type,))
        return result[0] if result else None
    
    def get_slot_by_time(self, target_time):
        time_only = target_time.time()
        sql = """
            SELECT slot_id, start_time, end_time, slot_type, description
            FROM TIME_SLOT
        """
        results = self.db.execute_query(sql)
        
        for slot in results:
            start = slot['start_time']
            end = slot['end_time']
            
            if isinstance(start, str):
                start = datetime.strptime(start, '%H:%M:%S').time()
            elif hasattr(start, 'total_seconds'):
                total_seconds = int(start.total_seconds())
                hours = (total_seconds // 3600) % 24
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                start = time(hours, minutes, seconds)
            elif not isinstance(start, time):
                try:
                    if hasattr(start, 'hours'):
                        start = time(start.hours, start.minutes, start.seconds)
                    else:
                        start = datetime.strptime(str(start), '%H:%M:%S').time()
                except:
                    logger.warning(f"无法解析start_time: {start}, 类型: {type(start)}")
                    continue
            
            if isinstance(end, str):
                end = datetime.strptime(end, '%H:%M:%S').time()
            elif hasattr(end, 'total_seconds'):
                total_seconds = int(end.total_seconds())
                hours = (total_seconds // 3600) % 24
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                end = time(hours, minutes, seconds)
            elif not isinstance(end, time):
                try:
                    if hasattr(end, 'hours'):
                        end = time(end.hours, end.minutes, end.seconds)
                    else:
                        end = datetime.strptime(str(end), '%H:%M:%S').time()
                except:
                    logger.warning(f"无法解析end_time: {end}, 类型: {type(end)}")
                    continue
            
            if start <= end:
                if start <= time_only < end:
                    return slot
            else:
                if time_only >= start or time_only < end:
                    return slot
        return None
    
    def get_time_range_by_slot_type(self, slot_type):
        slot = self.get_slot_by_type(slot_type)
        if not slot:
            return None, None
        
        now = datetime.now()
        current_year = now.year
        current_month = now.month
        current_day = now.day
        current_hour = now.hour
        current_minute = now.minute
        last_year = current_year - 1
        
        start_time_obj = slot['start_time']
        end_time_obj = slot['end_time']
        
        if isinstance(start_time_obj, timedelta):
            total_seconds = int(start_time_obj.total_seconds())
            hours = (total_seconds // 3600) % 24
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            start_time_obj = time(hours, minutes, seconds)
        elif isinstance(start_time_obj, str):
            start_time_obj = datetime.strptime(start_time_obj, '%H:%M:%S').time()
        elif not isinstance(start_time_obj, time):
            try:
                start_time_obj = datetime.strptime(str(start_time_obj).split('.')[0], '%H:%M:%S').time()
            except:
                logger.error(f"无法解析start_time: {start_time_obj}")
                return None, None
        
        if isinstance(end_time_obj, timedelta):
            total_seconds = int(end_time_obj.total_seconds())
            hours = (total_seconds // 3600) % 24
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            end_time_obj = time(hours, minutes, seconds)
        elif isinstance(end_time_obj, str):
            end_time_obj = datetime.strptime(end_time_obj, '%H:%M:%S').time()
        elif not isinstance(end_time_obj, time):
            try:
                end_time_obj = datetime.strptime(str(end_time_obj).split('.')[0], '%H:%M:%S').time()
            except:
                logger.error(f"无法解析end_time: {end_time_obj}")
                return None, None
        
        current_time_minutes = current_hour * 60 + current_minute
        start_time_minutes = start_time_obj.hour * 60 + start_time_obj.minute
        
        if current_time_minutes >= start_time_minutes:
            target_date = datetime(last_year, current_month, current_day)
        else:
            target_date = datetime(last_year, current_month, current_day) - timedelta(days=1)
        
        start_time = datetime.combine(target_date.date(), start_time_obj)
        end_time = datetime.combine(target_date.date(), end_time_obj)
        
        if start_time_obj > end_time_obj:
            end_time = end_time + timedelta(days=1)
        
        return start_time, end_time
    
    def get_all_slot_types(self):
        sql = """
            SELECT DISTINCT slot_type, description
            FROM TIME_SLOT
            ORDER BY start_time
        """
        return self.db.execute_query(sql)
