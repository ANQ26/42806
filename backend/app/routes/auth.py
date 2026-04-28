import logging
import re
from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user

from app import db
from app.models import User
from app.services.security import rate_limit_for_auth
from app.services.monitoring import log_request

auth_bp = Blueprint('auth', __name__)
logger = logging.getLogger(__name__)

USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 20
PASSWORD_MIN_LENGTH = 6
PASSWORD_MAX_LENGTH = 128
EMAIL_MAX_LENGTH = 120
NICKNAME_MAX_LENGTH = 80

EMAIL_REGEX = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
USERNAME_REGEX = re.compile(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$')


def validate_username(username: str) -> tuple:
    if not username:
        return False, '用户名不能为空'
    
    if len(username) < USERNAME_MIN_LENGTH:
        return False, f'用户名长度不能少于{USERNAME_MIN_LENGTH}个字符'
    
    if len(username) > USERNAME_MAX_LENGTH:
        return False, f'用户名长度不能超过{USERNAME_MAX_LENGTH}个字符'
    
    if not USERNAME_REGEX.match(username):
        return False, '用户名只能包含字母、数字、下划线和中文字符'
    
    return True, None


def validate_email(email: str) -> tuple:
    if not email:
        return False, '邮箱不能为空'
    
    if len(email) > EMAIL_MAX_LENGTH:
        return False, f'邮箱长度不能超过{EMAIL_MAX_LENGTH}个字符'
    
    if not EMAIL_REGEX.match(email):
        return False, '请输入有效的邮箱地址'
    
    return True, None


def validate_password(password: str) -> tuple:
    if not password:
        return False, '密码不能为空'
    
    if len(password) < PASSWORD_MIN_LENGTH:
        return False, f'密码长度不能少于{PASSWORD_MIN_LENGTH}个字符'
    
    if len(password) > PASSWORD_MAX_LENGTH:
        return False, f'密码长度不能超过{PASSWORD_MAX_LENGTH}个字符'
    
    return True, None


@auth_bp.route('/register', methods=['POST'])
@rate_limit_for_auth
def register():
    data = request.get_json()
    
    if not data:
        return jsonify({'error': '无效的请求数据'}), 400
    
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    nickname = data.get('nickname', '').strip()
    
    is_valid, error_msg = validate_username(username)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    is_valid, error_msg = validate_email(email)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    is_valid, error_msg = validate_password(password)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    if nickname and len(nickname) > NICKNAME_MAX_LENGTH:
        return jsonify({'error': f'昵称长度不能超过{NICKNAME_MAX_LENGTH}个字符'}), 400
    
    if User.query.filter_by(username=username).first():
        logger.warning(f"Registration attempt with existing username: {username} from {request.remote_addr}")
        return jsonify({'error': '用户名已存在'}), 400
    
    if User.query.filter_by(email=email).first():
        logger.warning(f"Registration attempt with existing email: {email} from {request.remote_addr}")
        return jsonify({'error': '邮箱已被注册'}), 400
    
    user = User(
        username=username,
        email=email,
        nickname=nickname if nickname else username
    )
    user.set_password(password)
    
    try:
        db.session.add(user)
        db.session.commit()
        
        logger.info(f"User registered successfully: {username} (ID: {user.id}) from {request.remote_addr}")
        
        return jsonify({
            'message': '注册成功',
            'user': user.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Registration failed for user {username}: {str(e)}", exc_info=True)
        return jsonify({'error': '注册失败，请稍后重试'}), 500


@auth_bp.route('/login', methods=['POST'])
@rate_limit_for_auth
def login():
    data = request.get_json()
    
    if not data:
        return jsonify({'error': '无效的请求数据'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'error': '缺少必要字段'}), 400
    
    user = User.query.filter(
        (User.username == username) | (User.email == username)
    ).first()
    
    if not user or not user.check_password(password):
        logger.warning(f"Failed login attempt for username: {username} from {request.remote_addr}")
        return jsonify({'error': '用户名或密码错误'}), 401
    
    if not user.is_active:
        logger.warning(f"Login attempt for disabled user: {username} from {request.remote_addr}")
        return jsonify({'error': '账户已被禁用'}), 403
    
    remember = data.get('remember', False)
    if not isinstance(remember, bool):
        remember = False
    
    login_user(user, remember=remember)
    
    logger.info(f"User logged in: {username} (ID: {user.id}) from {request.remote_addr}")
    
    return jsonify({
        'message': '登录成功',
        'user': user.to_dict()
    })


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    user_id = current_user.id
    username = current_user.username
    
    logout_user()
    
    logger.info(f"User logged out: {username} (ID: {user_id}) from {request.remote_addr}")
    
    return jsonify({'message': '已登出'})


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    return jsonify({
        'user': current_user.to_dict()
    })


@auth_bp.route('/check-username', methods=['GET'])
@rate_limit_for_auth
def check_username():
    username = request.args.get('username', '').strip()
    
    if not username:
        return jsonify({'error': '缺少用户名参数'}), 400
    
    is_valid, error_msg = validate_username(username)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    exists = User.query.filter_by(username=username).first() is not None
    
    if exists:
        logger.debug(f"Username check: {username} already exists")
    
    return jsonify({'available': not exists})


@auth_bp.route('/check-email', methods=['GET'])
@rate_limit_for_auth
def check_email():
    email = request.args.get('email', '').strip()
    
    if not email:
        return jsonify({'error': '缺少邮箱参数'}), 400
    
    is_valid, error_msg = validate_email(email)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    exists = User.query.filter_by(email=email).first() is not None
    
    if exists:
        logger.debug(f"Email check: {email} already exists")
    
    return jsonify({'available': not exists})
