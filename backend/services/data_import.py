"""
数据导入服务
从Parquet格式的NYC TLC数据文件导入出租车行程数据
根据系统时间（2026年）读取对应的去年数据（2025年）

注意：NYC TLC数据使用LocationID而不是经纬度坐标
需要根据LocationID映射到区域
"""
import pandas as pd
import pyarrow.parquet as pq
from datetime import datetime
import os
import logging
from db_connection import Database
from services.peak_identification import PeakIdentificationService

logger = logging.getLogger(__name__)

class DataImportService:
    """数据导入服务"""
    
    def __init__(self):
        self.db = Database()
        self.peak_service = PeakIdentificationService()
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data')
        # 加载LocationID到region_id的映射（如果存在）
        self._load_location_mapping()
    
    def _load_location_mapping(self):
        """加载LocationID到region_id的映射"""
        # 从数据库加载所有区域及其location_id
        sql = """
            SELECT region_id, location_id, center_lat, center_lon
            FROM REGION
            WHERE location_id IS NOT NULL
        """
        self.location_to_region = {}
        self.location_to_coords = {}
        try:
            results = self.db.execute_query(sql)
            for row in results:
                if row['location_id']:
                    self.location_to_region[row['location_id']] = row['region_id']
                    self.location_to_coords[row['location_id']] = {
                        'lat': float(row['center_lat']),
                        'lon': float(row['center_lon'])
                    }
            logger.info(f"加载了 {len(self.location_to_region)} 个LocationID映射")
        except Exception as e:
            logger.warning(f"加载LocationID映射失败: {e}")
            self.location_to_region = {}
            self.location_to_coords = {}
    
    def get_region_by_location_id(self, location_id):
        """
        根据LocationID查找对应的区域
        :param location_id: NYC TLC LocationID
        :return: 区域ID或None
        """
        if pd.isna(location_id) or location_id is None:
            return None
        location_id = int(location_id)
        return self.location_to_region.get(location_id)
    
    def get_coords_by_location_id(self, location_id):
        """
        根据LocationID获取坐标
        :param location_id: NYC TLC LocationID
        :return: (lat, lon) 元组或None
        """
        if pd.isna(location_id) or location_id is None:
            return None, None
        location_id = int(location_id)
        coords = self.location_to_coords.get(location_id)
        if coords:
            return coords['lat'], coords['lon']
        return None, None
    
    def get_region_by_location(self, lat, lon):
        """
        根据经纬度查找对应的区域（备用方法）
        :param lat: 纬度
        :param lon: 经度
        :return: 区域ID或None
        """
        if pd.isna(lat) or pd.isna(lon):
            return None
        
        sql = """
            SELECT region_id FROM REGION
            WHERE lat_min <= %s AND lat_max >= %s
              AND lon_min <= %s AND lon_max >= %s
            LIMIT 1
        """
        result = self.db.execute_query(sql, (lat, lat, lon, lon))
        return result[0]['region_id'] if result else None
    
    def get_slot_by_datetime(self, dt):
        """
        根据datetime获取对应的时间段
        :param dt: datetime对象
        :return: 时间段ID或None
        """
        if pd.isna(dt):
            return None
        slot = self.peak_service.get_slot_by_time(dt)
        return slot['slot_id'] if slot else None
    
    def process_trip_record(self, row, taxi_type):
        """
        处理单条行程记录
        根据PDF文档，NYC TLC数据使用LocationID而不是经纬度
        :param row: pandas Series，行程记录
        :param taxi_type: 出租车类型（'green'或'yellow'）
        :return: 处理后的记录字典
        """
        # 根据出租车类型选择不同的字段名
        if taxi_type == 'green':
            pickup_dt_col = 'lpep_pickup_datetime'
            dropoff_dt_col = 'lpep_dropoff_datetime'
            pickup_location_col = 'PULocationID'
            dropoff_location_col = 'DOLocationID'
        else:  # yellow
            pickup_dt_col = 'tpep_pickup_datetime'
            dropoff_dt_col = 'tpep_dropoff_datetime'
            pickup_location_col = 'PULocationID'
            dropoff_location_col = 'DOLocationID'
        
        # 提取时间字段
        pickup_datetime = None
        dropoff_datetime = None
        if pickup_dt_col in row.index and not pd.isna(row[pickup_dt_col]):
            pickup_datetime = pd.to_datetime(row[pickup_dt_col])
        if dropoff_dt_col in row.index and not pd.isna(row[dropoff_dt_col]):
            dropoff_datetime = pd.to_datetime(row[dropoff_dt_col])
        
        if pickup_datetime is None:
            return None
        
        # 提取LocationID（NYC TLC数据使用LocationID而不是经纬度）
        pickup_location_id = None
        dropoff_location_id = None
        
        if pickup_location_col in row.index and not pd.isna(row[pickup_location_col]):
            try:
                pickup_location_id = int(row[pickup_location_col])
            except (ValueError, TypeError):
                pickup_location_id = None
        
        if dropoff_location_col in row.index and not pd.isna(row[dropoff_location_col]):
            try:
                dropoff_location_id = int(row[dropoff_location_col])
            except (ValueError, TypeError):
                dropoff_location_id = None
        
        # 过滤无效的LocationID（通常1-265是有效区域，但允许更大的范围以防数据更新）
        # 注意：即使LocationID无效，也保留记录，只是region_id为NULL
        if pickup_location_id and (pickup_location_id < 1 or pickup_location_id > 300):
            pickup_location_id = None
        if dropoff_location_id and (dropoff_location_id < 1 or dropoff_location_id > 300):
            dropoff_location_id = None
        
        # 根据LocationID映射区域（重要：必须映射成功才能导入）
        pickup_region_id = self.get_region_by_location_id(pickup_location_id) if pickup_location_id else None
        dropoff_region_id = self.get_region_by_location_id(dropoff_location_id) if dropoff_location_id else None
        
        # 如果pickup_region_id为NULL，记录仍然保留（用于时间轴查询）
        # 但热力图查询需要region_id，所以这些记录不会出现在热力图中
        
        # 根据LocationID获取坐标（用于热力图显示）
        pickup_lat, pickup_lon = self.get_coords_by_location_id(pickup_location_id) if pickup_location_id else (None, None)
        dropoff_lat, dropoff_lon = self.get_coords_by_location_id(dropoff_location_id) if dropoff_location_id else (None, None)
        
        # 如果LocationID映射失败，尝试使用经纬度字段（如果存在）
        if not pickup_lat and 'pickup_latitude' in row.index and not pd.isna(row.get('pickup_latitude')):
            pickup_lat = float(row['pickup_latitude'])
            pickup_lon = float(row['pickup_longitude']) if 'pickup_longitude' in row.index else None
            if pickup_lat and pickup_lon:
                # 数据清洗：过滤无效坐标
                if 40.5 <= pickup_lat <= 40.9 and -74.3 <= pickup_lon <= -73.7:
                    if not pickup_region_id:
                        pickup_region_id = self.get_region_by_location(pickup_lat, pickup_lon)
                else:
                    pickup_lat = None
                    pickup_lon = None
        
        if not dropoff_lat and 'dropoff_latitude' in row.index and not pd.isna(row.get('dropoff_latitude')):
            dropoff_lat = float(row['dropoff_latitude'])
            dropoff_lon = float(row['dropoff_longitude']) if 'dropoff_longitude' in row.index else None
            if dropoff_lat and dropoff_lon:
                # 数据清洗：过滤无效坐标
                if 40.5 <= dropoff_lat <= 40.9 and -74.3 <= dropoff_lon <= -73.7:
                    if not dropoff_region_id:
                        dropoff_region_id = self.get_region_by_location(dropoff_lat, dropoff_lon)
                else:
                    dropoff_lat = None
                    dropoff_lon = None
        
        # 映射时间段
        slot_id = self.get_slot_by_datetime(pickup_datetime)
        
        # 提取其他字段
        passenger_count = int(row.get('passenger_count', 1)) if 'passenger_count' in row.index and not pd.isna(row.get('passenger_count')) else 1
        trip_distance = float(row.get('trip_distance', 0)) if 'trip_distance' in row.index and not pd.isna(row.get('trip_distance')) else 0
        fare_amount = float(row.get('fare_amount', 0)) if 'fare_amount' in row.index and not pd.isna(row.get('fare_amount')) else 0
        total_amount = float(row.get('total_amount', 0)) if 'total_amount' in row.index and not pd.isna(row.get('total_amount')) else 0
        payment_type = int(row.get('payment_type', 0)) if 'payment_type' in row.index and not pd.isna(row.get('payment_type')) else 0
        
        return {
            'pickup_datetime': pickup_datetime,
            'dropoff_datetime': dropoff_datetime,
            'pickup_region_id': pickup_region_id,
            'dropoff_region_id': dropoff_region_id,
            'slot_id': slot_id,
            'pickup_lat': pickup_lat,
            'pickup_lon': pickup_lon,
            'dropoff_lat': dropoff_lat,
            'dropoff_lon': dropoff_lon,
            'passenger_count': passenger_count,
            'trip_distance': trip_distance,
            'fare_amount': fare_amount,
            'total_amount': total_amount,
            'taxi_type': taxi_type,
            'payment_type': payment_type
        }
    
    def import_parquet_file(self, file_path, taxi_type, batch_size=10000):
        """
        导入单个Parquet文件
        :param file_path: Parquet文件路径
        :param taxi_type: 出租车类型（'green'或'yellow'）
        :param batch_size: 批量插入大小
        :return: 成功导入的记录数
        """
        logger.info(f"开始导入文件: {file_path}")
        
        try:
            # 读取Parquet文件（根据working_parquet_format.pdf的指导）
            df = pd.read_parquet(file_path, engine='pyarrow')
            logger.info(f"文件读取成功，共 {len(df)} 条记录")
            
            # 显示列名（用于调试）
            logger.info(f"文件列名: {df.columns.tolist()}")
            
            # 显示前几条记录的时间范围（用于调试）
            if len(df) > 0:
                pickup_col = 'lpep_pickup_datetime' if taxi_type == 'green' else 'tpep_pickup_datetime'
                if pickup_col in df.columns:
                    min_time = pd.to_datetime(df[pickup_col]).min()
                    max_time = pd.to_datetime(df[pickup_col]).max()
                    logger.info(f"时间范围: {min_time} 到 {max_time}")
            
            # 处理并插入数据
            sql = """
                INSERT INTO TRIP_RECORD 
                (pickup_datetime, dropoff_datetime, pickup_region_id, dropoff_region_id, 
                 slot_id, pickup_lat, pickup_lon, dropoff_lat, dropoff_lon,
                 passenger_count, trip_distance, fare_amount, total_amount, 
                 taxi_type, payment_type)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            inserted_count = 0
            skipped_count = 0
            batch = []
            
            for idx, row in df.iterrows():
                record = self.process_trip_record(row, taxi_type)
                if record:
                    batch.append((
                        record['pickup_datetime'],
                        record['dropoff_datetime'],
                        record['pickup_region_id'],
                        record['dropoff_region_id'],
                        record['slot_id'],
                        record['pickup_lat'],
                        record['pickup_lon'],
                        record['dropoff_lat'],
                        record['dropoff_lon'],
                        record['passenger_count'],
                        record['trip_distance'],
                        record['fare_amount'],
                        record['total_amount'],
                        record['taxi_type'],
                        record['payment_type']
                    ))
                    
                    if len(batch) >= batch_size:
                        # 批量插入
                        conn = self.db.get_connection()
                        try:
                            with conn.cursor() as cursor:
                                cursor.executemany(sql, batch)
                                conn.commit()
                                inserted_count += len(batch)
                                logger.info(f"已插入 {inserted_count} 条记录...")
                        except Exception as e:
                            logger.error(f"批量插入失败: {e}")
                            conn.rollback()
                        batch = []
                else:
                    skipped_count += 1
            
            # 插入剩余记录
            if batch:
                conn = self.db.get_connection()
                try:
                    with conn.cursor() as cursor:
                        cursor.executemany(sql, batch)
                        conn.commit()
                        inserted_count += len(batch)
                except Exception as e:
                    logger.error(f"批量插入失败: {e}")
                    conn.rollback()
            
            logger.info(f"文件导入完成，共插入 {inserted_count} 条记录，跳过 {skipped_count} 条无效记录")
            return inserted_count
            
        except Exception as e:
            logger.error(f"导入文件失败 {file_path}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return 0
    
    def import_all_files(self):
        """
        导入data目录下的所有Parquet文件
        只导入2025年的数据（对应系统时间2026年）
        :return: 总导入记录数
        """
        if not os.path.exists(self.data_dir):
            logger.error(f"数据目录不存在: {self.data_dir}")
            return 0
        
        total_count = 0
        
        # 扫描所有parquet文件
        for filename in sorted(os.listdir(self.data_dir)):
            if filename.endswith('.parquet'):
                file_path = os.path.join(self.data_dir, filename)
                
                # 判断出租车类型
                if 'green' in filename.lower():
                    taxi_type = 'green'
                elif 'yellow' in filename.lower():
                    taxi_type = 'yellow'
                else:
                    logger.warning(f"无法识别出租车类型: {filename}")
                    continue
                
                # 只导入2025年的数据（系统时间是2026年）
                if '2025' in filename:
                    count = self.import_parquet_file(file_path, taxi_type)
                    total_count += count
                else:
                    logger.info(f"跳过文件（非2025年数据）: {filename}")
        
        logger.info(f"所有文件导入完成，共导入 {total_count} 条记录")
        return total_count
