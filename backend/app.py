"""
Flask应用入口
"""
from flask_cors import CORS
from api.routes import create_app
from config import FLASK_CONFIG
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """主函数"""
    app = create_app()
    
    # 启用CORS（跨域支持）
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # 启动Flask应用
    host = FLASK_CONFIG['host']
    port = FLASK_CONFIG['port']
    debug = FLASK_CONFIG['debug']
    
    logger.info(f"Flask应用启动在 http://{host}:{port}")
    
    try:
        app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        logger.info("应用正在关闭...")

if __name__ == '__main__':
    main()

