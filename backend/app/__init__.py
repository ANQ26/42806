import logging
from flask import Flask, request, g, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
bcrypt = Bcrypt()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)
    CORS(app, supports_credentials=True)
    
    from app.services.monitoring import setup_logging
    setup_logging(app)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录'
    
    from app.models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    @app.before_request
    def before_request():
        g.request_start_time = __import__('time').time()
        g.from_cache = False
    
    @app.after_request
    def after_request(response):
        if hasattr(g, 'request_start_time'):
            import time
            duration = time.time() - g.request_start_time
            app.logger.debug(
                f"Request: {request.method} {request.path} - "
                f"Status: {response.status_code} - Duration: {duration:.3f}s"
            )
        return response
    
    @app.errorhandler(429)
    def ratelimit_handler(e):
        app.logger.warning(
            f"Rate limit exceeded: {request.method} {request.path} "
            f"from {request.remote_addr}"
        )
        return jsonify({
            'error': '请求过于频繁，请稍后再试',
            'retry_after': e.description
        }), 429
    
    @app.errorhandler(404)
    def not_found_handler(e):
        return jsonify({'error': '资源不存在'}), 404
    
    @app.errorhandler(500)
    def internal_error_handler(e):
        app.logger.error(f"Internal server error: {str(e)}", exc_info=True)
        return jsonify({'error': '服务器内部错误'}), 500
    
    from app.routes.auth import auth_bp
    from app.routes.anime import anime_bp
    from app.routes.user import user_bp
    from app.routes.recommendation import recommendation_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(anime_bp, url_prefix='/api/anime')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    app.register_blueprint(recommendation_bp, url_prefix='/api/recommendation')
    
    @app.route('/api/health')
    def health_check():
        from app.services.monitoring import metrics_collector
        metrics = metrics_collector.get_metrics()
        return {
            'status': 'ok',
            'message': '动漫推荐系统API运行正常',
            'uptime': metrics['uptime_formatted'],
            'total_requests': metrics['total_requests']
        }
    
    @app.route('/api/metrics')
    def get_metrics():
        from app.models import User
        from flask_login import current_user
        
        if not current_user.is_authenticated or not current_user.is_admin:
            return jsonify({'error': '需要管理员权限'}), 403
        
        from app.services.monitoring import metrics_collector
        from app.services.cache_manager import cache_manager
        
        metrics = metrics_collector.get_metrics()
        cache_stats = cache_manager.get_stats()
        
        return jsonify({
            'metrics': metrics,
            'cache': cache_stats
        })
    
    return app
