from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
bcrypt = Bcrypt()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    CORS(app, supports_credentials=True)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录'
    
    from app.models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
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
        return {'status': 'ok', 'message': '动漫推荐系统API运行正常'}
    
    return app
