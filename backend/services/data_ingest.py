"""
数据采集服务
定时调用百度地图实时路况API，解析并存储数据
"""
import requests
import time
from datetime import datetime
from config import BAIDU_MAP_CONFIG, DATA_COLLECTION_CONFIG
from db_connection import Database
from services.peak_identification import PeakIdentificationService
import logging

logger = logging.getLogger(__name__)

class DataIngestService:
    """数据采集服务"""
    
    def __init__(self):
        self.db = Database()
        self.peak_service = PeakIdentificationService()
        self.api_key = BAIDU_MAP_CONFIG['ak']
        self.traffic_url = BAIDU_MAP_CONFIG['traffic_url']
    
    def get_traffic_data_from_baidu(self, center_lat, center_lon, radius=2000):
        """
        从百度地图API获取实时路况数据
        :param center_lat: 中心点纬度
        :param center_lon: 中心点经度
        :param radius: 查询半径（米），默认2000米
        :return: 路况数据字典
        """
        try:
            # 百度地图实时路况API调用
            # 注意：实际API可能需要根据百度地图文档调整参数
            params = {
                'ak': self.api_key,
                'center': f"{center_lat},{center_lon}",
                'radius': radius,
                'coord_type': 'bd09ll'  # 百度坐标
            }
            
            response = requests.get(self.traffic_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') == 0:  # 百度API成功状态码为0
                return data
            else:
                logger.warning(f"百度API返回错误: {data.get('message', '未知错误')}")
                return None
                
        except Exception as e:
            logger.error(f"调用百度地图API失败: {e}")
            return None
    
    def parse_traffic_data(self, api_data, region_id):
        """
        解析API返回的路况数据
        :param api_data: API返回的原始数据
        :param region_id: 区域ID
        :return: 解析后的路况记录列表
        """
        records = []
        current_time = datetime.now()
        
        # 获取对应的时间段
        slot = self.peak_service.get_slot_by_time(current_time)
        slot_id = slot['slot_id'] if slot else None
        
        # 解析API数据（根据实际API返回格式调整）
        # 这里使用模拟数据，实际需要根据百度地图API返回格式解析
        if api_data and 'roads' in api_data:
            for road in api_data.get('roads', []):
                # 根据实际API字段调整
                congestion_index = self._calculate_congestion_index(road)
                avg_speed = road.get('speed', 0)
                road_status = self._get_road_status(congestion_index)
                
                record = {
                    'record_time': current_time,
                    'region_id': region_id,
                    'slot_id': slot_id,
                    'congestion_index': congestion_index,
                    'avg_speed': avg_speed,
                    'road_status': road_status
                }
                records.append(record)
        else:
            # 如果没有路况数据，生成一条默认记录
            # 实际应用中可能需要从其他API获取或使用默认值
            record = {
                'record_time': current_time,
                'region_id': region_id,
                'slot_id': slot_id,
                'congestion_index': 5.0,  # 默认中等拥堵
                'avg_speed': 30.0,
                'road_status': 'normal'
            }
            records.append(record)
        
        return records
    
    def _calculate_congestion_index(self, road_data):
        """
        根据路况数据计算拥堵指数（0-10）
        :param road_data: 道路数据
        :return: 拥堵指数
        """
        # 根据实际API返回的字段计算
        # 这里使用模拟逻辑
        status = road_data.get('status', 'normal')
        speed = road_data.get('speed', 50)
        
        if status == 'congested' or speed < 20:
            return 8.0
        elif status == 'slow' or speed < 40:
            return 5.0
        else:
            return 2.0
    
    def _get_road_status(self, congestion_index):
        """
        根据拥堵指数获取道路状态
        :param congestion_index: 拥堵指数
        :return: 道路状态字符串
        """
        if congestion_index >= 7:
            return 'congested'
        elif congestion_index >= 4:
            return 'slow'
        else:
            return 'smooth'
    
    def save_traffic_records(self, records):
        """
        保存路况记录到数据库
        :param records: 路况记录列表
        :return: 成功保存的记录数
        """
        if not records:
            return 0
        
        sql = """
            INSERT INTO TRAFFIC_RECORD 
            (record_time, region_id, slot_id, congestion_index, avg_speed, road_status)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        saved_count = 0
        for record in records:
            try:
                params = (
                    record['record_time'],
                    record['region_id'],
                    record['slot_id'],
                    record['congestion_index'],
                    record['avg_speed'],
                    record['road_status']
                )
                self.db.execute_update(sql, params)
                saved_count += 1
            except Exception as e:
                logger.error(f"保存路况记录失败: {e}, 记录: {record}")
        
        return saved_count
    
    def collect_all_regions(self):
        """
        采集所有区域的路况数据
        :return: 成功采集的区域数
        """
        # 获取所有区域
        sql = "SELECT region_id, center_lat, center_lon FROM REGION"
        regions = self.db.execute_query(sql)
        
        success_count = 0
        for region in regions:
            try:
                # 获取路况数据
                api_data = self.get_traffic_data_from_baidu(
                    region['center_lat'],
                    region['center_lon']
                )
                
                # 解析数据
                records = self.parse_traffic_data(api_data, region['region_id'])
                
                # 保存数据
                saved = self.save_traffic_records(records)
                if saved > 0:
                    success_count += 1
                    logger.info(f"区域 {region['region_id']} 数据采集成功，保存 {saved} 条记录")
                
                # 避免API调用过快
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"区域 {region['region_id']} 数据采集失败: {e}")
        
        return success_count
    
    def start_scheduled_collection(self, scheduler):
        """
        启动定时采集任务
        :param scheduler: APScheduler调度器实例
        """
        interval_minutes = DATA_COLLECTION_CONFIG['interval_minutes']
        scheduler.add_job(
            func=self.collect_all_regions,
            trigger='interval',
            minutes=interval_minutes,
            id='traffic_data_collection',
            name='交通路况数据采集',
            replace_existing=True
        )
        logger.info(f"定时采集任务已启动，间隔: {interval_minutes} 分钟")

