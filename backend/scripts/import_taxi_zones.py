"""
导入NYC TLC Taxi Zones数据
从taxi_zones_4326.parquet文件读取区域多边形坐标并导入数据库
"""
import pandas as pd
import sys
import os
import json
import logging
import pymysql

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db_connection import Database

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def parse_geometry(geometry_bytes):
    """
    解析WKB格式的geometry，提取多边形坐标点
    :param geometry_bytes: bytes格式的geometry数据
    :return: 坐标点列表 [{lat, lon}, ...]
    """
    try:
        from shapely import wkb
        geom = wkb.loads(geometry_bytes)
        
        if geom.geom_type == 'Polygon':
            # 提取外边界坐标
            coords = list(geom.exterior.coords)
            # 转换为 [{lat, lon}, ...] 格式
            polygon_coords = [{'lat': float(lat), 'lon': float(lon)} for lon, lat in coords]
            return polygon_coords
        elif geom.geom_type == 'MultiPolygon':
            # 如果是MultiPolygon，取第一个多边形
            coords = list(geom.geoms[0].exterior.coords)
            polygon_coords = [{'lat': float(lat), 'lon': float(lon)} for lon, lat in coords]
            return polygon_coords
        else:
            logger.warning(f"未知的几何类型: {geom.geom_type}")
            return None
    except ImportError:
        logger.error("需要安装shapely: pip install shapely")
        return None
    except Exception as e:
        logger.error(f"解析geometry失败: {e}")
        return None

def calculate_bounds(polygon_coords):
    """
    计算多边形的边界框和中心点
    :param polygon_coords: 坐标点列表
    :return: (lat_min, lat_max, lon_min, lon_max, center_lat, center_lon)
    """
    if not polygon_coords:
        return None
    
    lats = [p['lat'] for p in polygon_coords]
    lons = [p['lon'] for p in polygon_coords]
    
    lat_min = min(lats)
    lat_max = max(lats)
    lon_min = min(lons)
    lon_max = max(lons)
    center_lat = (lat_min + lat_max) / 2
    center_lon = (lon_min + lon_max) / 2
    
    return lat_min, lat_max, lon_min, lon_max, center_lat, center_lon

def ensure_table_structure(db):
    """
    确保REGION表包含所有必需的列
    :param db: Database实例
    :return: True if successful, False otherwise
    """
    try:
        from config import DB_CONFIG
        conn = db.get_connection()
        database_name = DB_CONFIG['database']
        
        # 使用普通游标而不是字典游标，避免类型问题
        with conn.cursor(pymysql.cursors.Cursor) as cursor:
            # 检查列是否存在
            cursor.execute("""
                SELECT COLUMN_NAME 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = %s 
                AND TABLE_NAME = 'REGION'
            """, (database_name,))
            results = cursor.fetchall()
            
            # 提取列名（普通游标返回元组）
            existing_columns = {row[0] for row in results} if results else set()
            logger.info(f"当前REGION表已有的列: {sorted(existing_columns)}")
            
            # 需要添加的列
            columns_to_add = []
            
            if 'zone_name' not in existing_columns:
                columns_to_add.append(("zone_name", "VARCHAR(200) COMMENT 'NYC TLC区域名称'"))
            
            if 'borough' not in existing_columns:
                columns_to_add.append(("borough", "VARCHAR(50) COMMENT '行政区'"))
            
            if 'polygon_coords' not in existing_columns:
                columns_to_add.append(("polygon_coords", "JSON COMMENT '多边形坐标点（JSON数组，格式：[{lat, lon}, ...]）'"))
            
            # 添加缺失的列
            if columns_to_add:
                logger.info(f"检测到缺失的列，正在添加: {[col[0] for col in columns_to_add]}")
                for col_name, col_def in columns_to_add:
                    try:
                        alter_sql = f"ALTER TABLE REGION ADD COLUMN {col_name} {col_def}"
                        cursor.execute(alter_sql)
                        logger.info(f"已添加列: {col_name}")
                    except Exception as e:
                        logger.warning(f"添加列 {col_name} 时出错（可能已存在）: {e}")
                
                conn.commit()
                logger.info("表结构检查完成")
            else:
                logger.info("表结构已完整，无需添加列")
            
            return True
    except Exception as e:
        import traceback
        error_msg = str(e) if e else "未知错误"
        logger.error(f"检查表结构失败: {error_msg}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return False

def import_taxi_zones():
    """导入taxi zones数据"""
    db = Database()
    
    # 读取parquet文件
    zones_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                              'docs', 'taxi_zones', 'taxi_zones_4326.parquet')
    
    if not os.path.exists(zones_file):
        logger.error(f"文件不存在: {zones_file}")
        return 0
    
    logger.info(f"开始读取文件: {zones_file}")
    df = pd.read_parquet(zones_file)
    logger.info(f"文件读取成功，共 {len(df)} 个区域")
    
    # 确保表结构完整
    logger.info("检查REGION表结构...")
    if not ensure_table_structure(db):
        logger.error("表结构检查失败，无法继续导入")
        return 0
    
    # 清空REGION表
    logger.info("清空REGION表...")
    try:
        conn = db.get_connection()
        with conn.cursor() as cursor:
            # 临时禁用外键检查，以便TRUNCATE被外键引用的表
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            cursor.execute("TRUNCATE TABLE REGION")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()
        logger.info("REGION表已清空")
    except Exception as e:
        logger.error(f"清空REGION表失败: {e}")
        # 确保即使出错也恢复外键检查
        try:
            conn = db.get_connection()
            with conn.cursor() as cursor:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                conn.commit()
        except:
            pass
        return 0
    
    # 导入数据
    sql = """
        INSERT INTO REGION 
        (region_name, location_id, zone_name, borough,
         lat_min, lat_max, lon_min, lon_max, center_lat, center_lon,
         polygon_coords)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    inserted_count = 0
    
    for idx, row in df.iterrows():
        location_id = int(row['LocationID'])
        zone_name = str(row['zone']) if pd.notna(row['zone']) else f'Zone {location_id}'
        borough = str(row['borough']) if pd.notna(row['borough']) else 'Unknown'
        
        # 解析geometry
        geometry_bytes = row['geometry']
        polygon_coords = parse_geometry(geometry_bytes)
        
        if not polygon_coords:
            logger.warning(f"LocationID {location_id} 无法解析geometry，跳过")
            continue
        
        # 计算边界框和中心点
        bounds = calculate_bounds(polygon_coords)
        if not bounds:
            logger.warning(f"LocationID {location_id} 无法计算边界，跳过")
            continue
        
        lat_min, lat_max, lon_min, lon_max, center_lat, center_lon = bounds
        
        # 将多边形坐标转换为JSON
        polygon_json = json.dumps(polygon_coords)
        
        try:
            conn = db.get_connection()
            with conn.cursor() as cursor:
                cursor.execute(sql, (
                    zone_name,
                    location_id,
                    zone_name,
                    borough,
                    lat_min,
                    lat_max,
                    lon_min,
                    lon_max,
                    center_lat,
                    center_lon,
                    polygon_json
                ))
                conn.commit()
                inserted_count += 1
                
                if inserted_count % 50 == 0:
                    logger.info(f"已导入 {inserted_count} 个区域...")
        except Exception as e:
            logger.error(f"导入LocationID {location_id} 失败: {e}")
            continue
    
    logger.info(f"Taxi zones导入完成，共导入 {inserted_count} 个区域")
    return inserted_count

if __name__ == '__main__':
    import_taxi_zones()

