"""
配置文件
"""
import os
from dotenv import load_dotenv

load_dotenv()

# 数据库配置
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'cannotDescr1be'),
    'database': os.getenv('DB_NAME', 'taxi_demand'),
    'charset': 'utf8mb4'
}

# 百度地图API配置
BAIDU_MAP_CONFIG = {
    'ak': os.getenv('BAIDU_MAP_AK', '3Dj8vxmtOBbxAdBYMqu75uMCp9QpIEik'),  # 需要替换为实际的API Key
    'base_url': 'https://api.map.baidu.com',
    'coordinate_convert_url': 'https://api.map.baidu.com/geoconv/v1/'
}

# 数据导入配置
DATA_IMPORT_CONFIG = {
    'data_dir': os.getenv('DATA_DIR', '../data'),
    'batch_size': int(os.getenv('IMPORT_BATCH_SIZE', 10000))
}

# Flask配置
FLASK_CONFIG = {
    'host': os.getenv('FLASK_HOST', '0.0.0.0'),
    'port': int(os.getenv('FLASK_PORT', 8000)),
    'debug': os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
}

