from functools import wraps
from flask import jsonify, g
from flask_login import current_user
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from app import app

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

HIGH_FREQUENCY_LIMIT = "10 per minute"
MEDIUM_FREQUENCY_LIMIT = "30 per minute"
LOW_FREQUENCY_LIMIT = "100 per minute"


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': '请先登录'}), 401
        
        if not current_user.is_admin:
            return jsonify({'error': '需要管理员权限'}), 403
        
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit_for_auth(f):
    @wraps(f)
    @limiter.limit(HIGH_FREQUENCY_LIMIT)
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit_for_recommendation(f):
    @wraps(f)
    @limiter.limit(MEDIUM_FREQUENCY_LIMIT)
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit_for_search(f):
    @wraps(f)
    @limiter.limit(MEDIUM_FREQUENCY_LIMIT)
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit_for_user_actions(f):
    @wraps(f)
    @limiter.limit("20 per minute")
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    
    return decorated_function


def validate_params(validators):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            errors = []
            
            for param_name, validator in validators.items():
                value = None
                
                from flask import request
                if request.is_json:
                    value = request.json.get(param_name)
                if value is None:
                    value = request.args.get(param_name)
                if value is None and param_name in kwargs:
                    value = kwargs[param_name]
                
                if value is not None:
                    is_valid, error_msg = validator(value)
                    if not is_valid:
                        errors.append(f"{param_name}: {error_msg}")
            
            if errors:
                from flask import jsonify
                return jsonify({'error': '参数校验失败', 'details': errors}), 400
            
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator


def validate_positive_int(min_val=1, max_val=None):
    def validator(value):
        try:
            num = int(value)
            if num < min_val:
                return False, f"必须大于等于 {min_val}"
            if max_val is not None and num > max_val:
                return False, f"必须小于等于 {max_val}"
            return True, None
        except (TypeError, ValueError):
            return False, "必须是有效整数"
    return validator


def validate_rating(value):
    try:
        num = float(value)
        if 1 <= num <= 10:
            return True, None
        return False, "评分必须在1-10之间"
    except (TypeError, ValueError):
        return False, "必须是有效数字"


def validate_string(min_length=0, max_length=None):
    def validator(value):
        if not isinstance(value, str):
            return False, "必须是字符串"
        if len(value) < min_length:
            return False, f"长度不能小于 {min_length}"
        if max_length is not None and len(value) > max_length:
            return False, f"长度不能大于 {max_length}"
        return True, None
    return validator


def validate_email(value):
    import re
    email_pattern = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
    if re.match(email_pattern, value):
        return True, None
    return False, "邮箱格式不正确"
