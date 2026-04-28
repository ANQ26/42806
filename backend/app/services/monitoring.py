import logging
import time
import functools
from typing import Any, Callable, Dict, Optional
from datetime import datetime
from threading import Lock
from collections import defaultdict

from flask import request, g
from flask_login import current_user

logger = logging.getLogger(__name__)

class MetricsCollector:
    def __init__(self):
        self._lock = Lock()
        self._request_counts = defaultdict(int)
        self._request_times = defaultdict(list)
        self._error_counts = defaultdict(int)
        self._recommendation_stats = {
            'total_requests': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'avg_response_time': 0.0
        }
        self._start_time = datetime.utcnow()

    def record_request(self, endpoint: str, method: str, response_time: float, status_code: int):
        with self._lock:
            key = f"{method}:{endpoint}"
            self._request_counts[key] += 1
            self._request_times[key].append(response_time)
            
            if status_code >= 400:
                self._error_counts[key] += 1

    def record_recommendation(self, cache_hit: bool, response_time: float):
        with self._lock:
            self._recommendation_stats['total_requests'] += 1
            if cache_hit:
                self._recommendation_stats['cache_hits'] += 1
            else:
                self._recommendation_stats['cache_misses'] += 1
            
            total = self._recommendation_stats['total_requests']
            current_avg = self._recommendation_stats['avg_response_time']
            self._recommendation_stats['avg_response_time'] = (
                (current_avg * (total - 1) + response_time) / total
            )

    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            total_requests = sum(self._request_counts.values())
            total_errors = sum(self._error_counts.values())
            
            avg_times = {}
            for key, times in self._request_times.items():
                if times:
                    avg_times[key] = sum(times) / len(times)
            
            uptime = (datetime.utcnow() - self._start_time).total_seconds()
            
            rec_stats = self._recommendation_stats.copy()
            if rec_stats['total_requests'] > 0:
                rec_stats['cache_hit_rate'] = (
                    rec_stats['cache_hits'] / rec_stats['total_requests'] * 100
                )
            
            return {
                'uptime_seconds': uptime,
                'uptime_formatted': format_uptime(uptime),
                'total_requests': total_requests,
                'total_errors': total_errors,
                'error_rate': (total_errors / total_requests * 100) if total_requests > 0 else 0,
                'request_counts': dict(self._request_counts),
                'avg_response_times': avg_times,
                'recommendation_stats': rec_stats
            }

    def reset(self):
        with self._lock:
            self._request_counts.clear()
            self._request_times.clear()
            self._error_counts.clear()
            self._recommendation_stats = {
                'total_requests': 0,
                'cache_hits': 0,
                'cache_misses': 0,
                'avg_response_time': 0.0
            }
            self._start_time = datetime.utcnow()
            logger.info("Metrics collector reset")


def format_uptime(seconds: float) -> str:
    days, remainder = divmod(int(seconds), 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, secs = divmod(remainder, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days}天")
    if hours > 0:
        parts.append(f"{hours}小时")
    if minutes > 0:
        parts.append(f"{minutes}分钟")
    if secs > 0 or not parts:
        parts.append(f"{secs}秒")
    
    return " ".join(parts)


metrics_collector = MetricsCollector()


def log_request(func: Callable) -> Callable:
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        endpoint = request.endpoint or 'unknown'
        method = request.method
        
        user_id = current_user.id if current_user.is_authenticated else 'anonymous'
        ip_address = request.remote_addr
        
        logger.info(
            f"REQUEST START: {method} {request.path} "
            f"(endpoint={endpoint}, user={user_id}, ip={ip_address})"
        )
        
        g.request_start_time = start_time
        
        try:
            response = func(*args, **kwargs)
            status_code = getattr(response, 'status_code', 200)
            
            response_time = time.time() - start_time
            
            metrics_collector.record_request(endpoint, method, response_time, status_code)
            
            logger.info(
                f"REQUEST END: {method} {request.path} "
                f"(status={status_code}, duration={response_time:.3f}s)"
            )
            
            return response
            
        except Exception as e:
            response_time = time.time() - start_time
            metrics_collector.record_request(endpoint, method, response_time, 500)
            
            logger.error(
                f"REQUEST ERROR: {method} {request.path} "
                f"(duration={response_time:.3f}s, error={str(e)})",
                exc_info=True
            )
            raise
    
    return wrapper


def log_recommendation(rec_type: str):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            user_id = current_user.id if current_user.is_authenticated else 'anonymous'
            
            logger.info(
                f"RECOMMENDATION START: type={rec_type}, user={user_id}"
            )
            
            try:
                result = func(*args, **kwargs)
                
                response_time = time.time() - start_time
                
                is_from_cache = getattr(g, 'from_cache', False)
                
                metrics_collector.record_recommendation(is_from_cache, response_time)
                
                result_count = 0
                if isinstance(result, tuple) and len(result) >= 2:
                    if isinstance(result[0], dict):
                        data = result[0]
                        if 'recommendations' in data:
                            result_count = len(data['recommendations'])
                        elif 'for_you' in data:
                            result_count = len(data['for_you'])
                        elif 'similar_animes' in data:
                            result_count = len(data['similar_animes'])
                
                logger.info(
                    f"RECOMMENDATION END: type={rec_type}, user={user_id}, "
                    f"count={result_count}, cache_hit={is_from_cache}, duration={response_time:.3f}s"
                )
                
                return result
                
            except Exception as e:
                response_time = time.time() - start_time
                metrics_collector.record_recommendation(False, response_time)
                
                logger.error(
                    f"RECOMMENDATION ERROR: type={rec_type}, user={user_id}, "
                    f"duration={response_time:.3f}s, error={str(e)}",
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator


def log_data_access(operation: str, data_type: str):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            logger.debug(
                f"DATA ACCESS START: operation={operation}, type={data_type}"
            )
            
            try:
                result = func(*args, **kwargs)
                
                response_time = time.time() - start_time
                
                result_count = 0
                if isinstance(result, list):
                    result_count = len(result)
                elif isinstance(result, dict):
                    result_count = len(result)
                elif isinstance(result, tuple) and len(result) >= 2:
                    if isinstance(result[0], list):
                        result_count = len(result[0])
                
                logger.debug(
                    f"DATA ACCESS END: operation={operation}, type={data_type}, "
                    f"count={result_count}, duration={response_time:.3f}s"
                )
                
                return result
                
            except Exception as e:
                response_time = time.time() - start_time
                
                logger.error(
                    f"DATA ACCESS ERROR: operation={operation}, type={data_type}, "
                    f"duration={response_time:.3f}s, error={str(e)}",
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator


def setup_logging(app):
    log_format = (
        '%(asctime)s - %(name)s - %(levelname)s - '
        '%(message)s'
    )
    
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.StreamHandler()
        ]
    )
    
    werkzeug_logger = logging.getLogger('werkzeug')
    werkzeug_logger.setLevel(logging.WARNING)
    
    sqlalchemy_logger = logging.getLogger('sqlalchemy.engine')
    sqlalchemy_logger.setLevel(logging.WARNING)
    
    app.logger.info("Logging system initialized")
