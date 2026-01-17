from flask import Flask, jsonify, request
from services.query_service import QueryService
import logging

logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    query_service = QueryService()
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'ok',
            'message': '服务运行正常'
        })
    
    @app.route('/api/timeline', methods=['GET'])
    def get_timeline():
        try:
            start_time_str = request.args.get('start_time', None)
            end_time_str = request.args.get('end_time', None)
            
            if not start_time_str or not end_time_str:
                return jsonify({
                    'status': 'error',
                    'message': '缺少必需参数: start_time 和 end_time'
                }), 400
            
            from datetime import datetime
            try:
                start_time = datetime.strptime(start_time_str, '%Y-%m-%d %H:%M:%S')
                end_time = datetime.strptime(end_time_str, '%Y-%m-%d %H:%M:%S')
            except ValueError as e:
                return jsonify({
                    'status': 'error',
                    'message': f'时间格式错误: {e}'
                }), 400
            
            timeline_data = query_service.get_demand_timeline(start_time, end_time)
            
            return jsonify({
                'status': 'success',
                'data': timeline_data,
                'count': len(timeline_data)
            })
        except Exception as e:
            logger.error(f"获取时间轴数据失败: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    @app.route('/api/heatmap', methods=['GET'])
    def get_heatmap():
        try:
            slot_type = request.args.get('slot_type', None)
            start_time_str = request.args.get('start_time', None)
            end_time_str = request.args.get('end_time', None)
            
            time_range = None
            if start_time_str and end_time_str:
                from datetime import datetime
                try:
                    start_time = datetime.strptime(start_time_str, '%Y-%m-%d %H:%M:%S')
                    end_time = datetime.strptime(end_time_str, '%Y-%m-%d %H:%M:%S')
                    time_range = (start_time, end_time)
                except ValueError as e:
                    return jsonify({
                        'status': 'error',
                        'message': f'时间格式错误: {e}'
                    }), 400
            
            heatmap_data = query_service.get_demand_heatmap(
                time_range=time_range,
                slot_type=slot_type
            )
            
            return jsonify({
                'status': 'success',
                'data': heatmap_data,
                'count': len(heatmap_data)
            })
        except Exception as e:
            logger.error(f"获取热力图数据失败: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    @app.route('/api/slot-types', methods=['GET'])
    def get_slot_types():
        try:
            slot_types = query_service.get_available_slot_types()
            return jsonify({
                'status': 'success',
                'data': slot_types
            })
        except Exception as e:
            logger.error(f"获取时间段类型失败: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    return app
