"""
数据导入脚本
用于一次性导入所有Parquet数据文件
"""
import logging
from services.data_import import DataImportService

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """主函数"""
    logger.info("开始导入NYC TLC出租车数据...")
    
    import_service = DataImportService()
    total_count = import_service.import_all_files()
    
    logger.info(f"数据导入完成！共导入 {total_count} 条行程记录")
    print(f"\n数据导入完成！共导入 {total_count} 条行程记录")

if __name__ == '__main__':
    main()

