"""
检查taxi_zones_4326.parquet文件结构
"""
import pandas as pd
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    df = pd.read_parquet('../docs/taxi_zones/taxi_zones_4326.parquet')
    print("文件读取成功")
    print(f"总行数: {len(df)}")
    print(f"列名: {df.columns.tolist()}")
    print("\n前3行数据:")
    print(df.head(3))
    print("\n数据类型:")
    print(df.dtypes)
    
    # 检查geometry字段
    print("\n检查geometry字段:")
    row = df.iloc[0]
    print(f"LocationID: {row['LocationID']}")
    print(f"zone: {row['zone']}")
    print(f"borough: {row['borough']}")
    print(f"geometry类型: {type(row['geometry'])}")
    
    # 尝试解析geometry
    try:
        import shapely.wkb
        geom = shapely.wkb.loads(row['geometry'])
        print(f"几何类型: {geom.geom_type}")
        if hasattr(geom, 'exterior'):
            coords = list(geom.exterior.coords)
            print(f"多边形坐标点数: {len(coords)}")
            print(f"前5个坐标点: {coords[:5]}")
    except ImportError:
        print("需要安装shapely: pip install shapely")
    except Exception as e:
        print(f"解析geometry失败: {e}")
        # 尝试其他方法
        if isinstance(row['geometry'], bytes):
            print(f"geometry是bytes，长度: {len(row['geometry'])}")
        
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()

