from datetime import datetime, timedelta
from services.demand_aggregation import DemandAggregationService
from services.peak_identification import PeakIdentificationService
from services.coordinate_convert import wgs84_to_bd09
import logging

logger = logging.getLogger(__name__)

class QueryService:
    def __init__(self):
        self.aggregation_service = DemandAggregationService()
        self.peak_service = PeakIdentificationService()
    
    def get_demand_timeline(self, start_time, end_time):
        results = self.aggregation_service.aggregate_by_hour(start_time, end_time)
        timeline_data = []
        for row in results:
            timeline_data.append({
                'slot_start': row['slot_start'].strftime('%Y-%m-%d %H:00:00') if row['slot_start'] else None,
                'slot_end': row['slot_end'].strftime('%Y-%m-%d %H:00:00') if row['slot_end'] else None,
                'hour_slot': row['hour_slot'],
                'hour_of_day': row['hour_of_day'],
                'demand_index': float(row.get('demand_index', 0)),
                'trip_count': row['trip_count'],
                'avg_passengers': float(row['avg_passengers']) if row['avg_passengers'] else 0.0,
                'avg_distance': float(row['avg_distance']) if row['avg_distance'] else 0.0
            })
        return timeline_data
    
    def get_demand_heatmap(self, time_range=None, slot_type=None):
        if slot_type:
            start_time, end_time = self.peak_service.get_time_range_by_slot_type(slot_type)
            if not start_time or not end_time:
                logger.warning(f"未找到时间段类型: {slot_type}")
                return []
        elif time_range:
            start_time, end_time = time_range
        else:
            now = datetime.now()
            last_year = now.year - 1
            end_time = datetime(last_year, now.month, now.day, now.hour, now.minute, 0)
            start_time = end_time - timedelta(hours=1)
        
        results = self.aggregation_service.aggregate_by_region_and_time(start_time, end_time)
        heatmap_data = []
        for row in results:
            polygon_coords = None
            if row.get('polygon_coords'):
                import json
                try:
                    if isinstance(row['polygon_coords'], str):
                        polygon_coords = json.loads(row['polygon_coords'])
                    else:
                        polygon_coords = row['polygon_coords']
                except:
                    polygon_coords = None
            
            polygon_bd09 = None
            if polygon_coords:
                polygon_bd09 = []
                for coord in polygon_coords:
                    wgs_lat = coord.get('lat') or coord.get('latitude')
                    wgs_lon = coord.get('lon') or coord.get('longitude')
                    if wgs_lat and wgs_lon:
                        bd_lng, bd_lat = wgs84_to_bd09(wgs_lon, wgs_lat)
                        polygon_bd09.append({'lat': bd_lat, 'lng': bd_lng})
            
            center_lat = float(row['lat']) if row['lat'] else None
            center_lon = float(row['lon']) if row['lon'] else None
            center_bd09 = None
            if center_lat and center_lon:
                bd_lng, bd_lat = wgs84_to_bd09(center_lon, center_lat)
                center_bd09 = {'lat': bd_lat, 'lng': bd_lng}
            
            heatmap_data.append({
                'region_id': row['region_id'],
                'region_name': row['region_name'],
                'location_id': row.get('location_id'),
                'center': center_bd09,
                'polygon': polygon_bd09,
                'demand_index': float(row.get('demand_index', 0)),
                'trip_count': row['trip_count'],
                'avg_passengers': float(row['avg_passengers']) if row['avg_passengers'] else 0.0,
                'avg_distance': float(row['avg_distance']) if row['avg_distance'] else 0.0
            })
        
        return heatmap_data
    
    def get_available_slot_types(self):
        return self.peak_service.get_all_slot_types()
