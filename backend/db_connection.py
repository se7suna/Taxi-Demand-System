"""
数据库连接管理
"""
import pymysql
from config import DB_CONFIG
import logging

logger = logging.getLogger(__name__)

class Database:
    """数据库连接单例"""
    _instance = None
    _connection = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
        return cls._instance
    
    def get_connection(self):
        """获取数据库连接"""
        if self._connection is None or not self._connection.open:
            try:
                self._connection = pymysql.connect(
                    host=DB_CONFIG['host'],
                    port=DB_CONFIG['port'],
                    user=DB_CONFIG['user'],
                    password=DB_CONFIG['password'],
                    database=DB_CONFIG['database'],
                    charset=DB_CONFIG['charset'],
                    cursorclass=pymysql.cursors.DictCursor,
                    autocommit=True
                )
                logger.info("数据库连接成功")
            except Exception as e:
                logger.error(f"数据库连接失败: {e}")
                raise
        return self._connection
    
    def close(self):
        """关闭数据库连接"""
        if self._connection and self._connection.open:
            self._connection.close()
            self._connection = None
            logger.info("数据库连接已关闭")
    
    def execute_query(self, sql, params=None):
        """执行查询SQL"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"查询执行失败: {e}, SQL: {sql}")
            raise
    
    def execute_update(self, sql, params=None):
        """执行更新SQL"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                affected_rows = cursor.execute(sql, params)
                conn.commit()
                return affected_rows
        except Exception as e:
            logger.error(f"更新执行失败: {e}, SQL: {sql}")
            conn.rollback()
            raise

