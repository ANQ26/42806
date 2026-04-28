import logging
import hashlib
import time
from typing import Any, Dict, Optional
from collections import OrderedDict
from cachetools import TTLCache, LRUCache

logger = logging.getLogger(__name__)

DEFAULT_TTL = 300
MAX_CACHE_SIZE = 10000

RECOMMENDATION_TTL = 180
SEARCH_TTL = 60
USER_DATA_TTL = 30

CACHE_KEY_PREFIXES = {
    'recommendation': 'rec',
    'search': 'search',
    'user': 'user',
    'anime': 'anime',
    'similar': 'similar'
}

class CacheManager:
    def __init__(self):
        self._caches: Dict[str, TTLCache] = {}
        self._stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0
        }
        self._initialize_caches()

    def _initialize_caches(self):
        self._caches['recommendation'] = TTLCache(maxsize=5000, ttl=RECOMMENDATION_TTL)
        self._caches['search'] = TTLCache(maxsize=2000, ttl=SEARCH_TTL)
        self._caches['user'] = TTLCache(maxsize=5000, ttl=USER_DATA_TTL)
        self._caches['anime'] = TTLCache(maxsize=3000, ttl=600)
        self._caches['similar'] = TTLCache(maxsize=3000, ttl=300)
        self._caches['global'] = TTLCache(maxsize=1000, ttl=600)
        
        logger.info("Cache manager initialized with caches: %s", list(self._caches.keys()))

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        key_parts = [prefix]
        key_parts.extend(str(arg) for arg in args)
        
        if kwargs:
            sorted_kwargs = sorted(kwargs.items())
            key_parts.extend(f"{k}:{v}" for k, v in sorted_kwargs)
        
        key_string = "|".join(key_parts)
        hash_key = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"{prefix}:{hash_key}"

    def get(self, cache_type: str, key: str) -> Optional[Any]:
        cache = self._caches.get(cache_type, self._caches['global'])
        
        if key in cache:
            self._stats['hits'] += 1
            logger.debug(f"Cache HIT: {cache_type}:{key}")
            return cache[key]
        
        self._stats['misses'] += 1
        logger.debug(f"Cache MISS: {cache_type}:{key}")
        return None

    def set(self, cache_type: str, key: str, value: Any, ttl: Optional[int] = None) -> None:
        cache = self._caches.get(cache_type, self._caches['global'])
        
        cache[key] = value
        self._stats['sets'] += 1
        logger.debug(f"Cache SET: {cache_type}:{key} (ttl={ttl if ttl else 'default'})")

    def delete(self, cache_type: str, key: str) -> bool:
        cache = self._caches.get(cache_type, self._caches['global'])
        
        if key in cache:
            del cache[key]
            self._stats['deletes'] += 1
            logger.debug(f"Cache DELETE: {cache_type}:{key}")
            return True
        
        return False

    def clear(self, cache_type: Optional[str] = None) -> int:
        if cache_type and cache_type in self._caches:
            cache = self._caches[cache_type]
            count = len(cache)
            cache.clear()
            logger.info(f"Cache CLEARED: {cache_type} ({count} items)")
            return count
        
        total = 0
        for cache_name, cache in self._caches.items():
            count = len(cache)
            cache.clear()
            total += count
            logger.info(f"Cache CLEARED: {cache_name} ({count} items)")
        
        return total

    def get_stats(self) -> Dict[str, Any]:
        hit_rate = 0
        total = self._stats['hits'] + self._stats['misses']
        if total > 0:
            hit_rate = self._stats['hits'] / total
        
        cache_sizes = {name: len(cache) for name, cache in self._caches.items()}
        
        return {
            'stats': self._stats.copy(),
            'hit_rate': round(hit_rate * 100, 2),
            'cache_sizes': cache_sizes
        }

    def get_user_recommendations(self, user_id: int, rec_type: str = 'combined') -> Optional[Any]:
        key = self._generate_key('recommendation', str(user_id), rec_type)
        return self.get('recommendation', key)

    def set_user_recommendations(
        self, 
        user_id: int, 
        rec_type: str, 
        recommendations: Any,
        deduplicate: bool = True
    ) -> None:
        if deduplicate and isinstance(recommendations, list):
            recommendations = self._deduplicate_recommendations(recommendations)
        
        key = self._generate_key('recommendation', str(user_id), rec_type)
        self.set('recommendation', key, recommendations)

    def get_similar_animes(self, anime_id: int) -> Optional[Any]:
        key = self._generate_key('similar', str(anime_id))
        return self.get('similar', key)

    def set_similar_animes(self, anime_id: int, similar_animes: Any) -> None:
        if isinstance(similar_animes, list):
            similar_animes = self._deduplicate_by_id(similar_animes)
        
        key = self._generate_key('similar', str(anime_id))
        self.set('similar', key, similar_animes)

    def get_search_results(
        self, 
        keyword: Optional[str] = None,
        category_id: Optional[int] = None,
        status: Optional[str] = None,
        min_rating: Optional[float] = None,
        sort_by: str = 'rating_avg',
        sort_order: str = 'desc',
        page: int = 1,
        per_page: int = 20
    ) -> Optional[Any]:
        params = {
            'keyword': keyword,
            'category_id': category_id,
            'status': status,
            'min_rating': min_rating,
            'sort_by': sort_by,
            'sort_order': sort_order,
            'page': page,
            'per_page': per_page
        }
        key = self._generate_key('search', **params)
        return self.get('search', key)

    def set_search_results(
        self, 
        results: Any,
        keyword: Optional[str] = None,
        category_id: Optional[int] = None,
        status: Optional[str] = None,
        min_rating: Optional[float] = None,
        sort_by: str = 'rating_avg',
        sort_order: str = 'desc',
        page: int = 1,
        per_page: int = 20
    ) -> None:
        params = {
            'keyword': keyword,
            'category_id': category_id,
            'status': status,
            'min_rating': min_rating,
            'sort_by': sort_by,
            'sort_order': sort_order,
            'page': page,
            'per_page': per_page
        }
        key = self._generate_key('search', **params)
        self.set('search', key, results)

    def invalidate_user_cache(self, user_id: int) -> int:
        count = 0
        for rec_type in ['combined', 'user_based', 'item_based', 'category']:
            key = self._generate_key('recommendation', str(user_id), rec_type)
            if self.delete('recommendation', key):
                count += 1
        
        logger.info(f"Invalidated {count} cache entries for user {user_id}")
        return count

    def invalidate_anime_cache(self, anime_id: int) -> int:
        count = 0
        
        key = self._generate_key('similar', str(anime_id))
        if self.delete('similar', key):
            count += 1
        
        logger.info(f"Invalidated {count} cache entries for anime {anime_id}")
        return count

    def _deduplicate_recommendations(self, recommendations: list) -> list:
        if not recommendations:
            return []
        
        seen_ids = set()
        unique_recs = []
        
        for rec in recommendations:
            if isinstance(rec, tuple) and len(rec) >= 1:
                anime_id = rec[0]
            elif isinstance(rec, dict):
                anime_id = rec.get('id')
            else:
                continue
            
            if anime_id is None:
                continue
            
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                unique_recs.append(rec)
        
        if len(unique_recs) < len(recommendations):
            logger.debug(f"Deduplicated recommendations: {len(recommendations)} -> {len(unique_recs)}")
        
        return unique_recs

    def _deduplicate_by_id(self, items: list) -> list:
        if not items:
            return []
        
        seen_ids = set()
        unique_items = []
        
        for item in items:
            item_id = None
            if isinstance(item, tuple) and len(item) >= 1:
                item_id = item[0]
            elif isinstance(item, dict):
                item_id = item.get('id')
            
            if item_id is None or item_id not in seen_ids:
                if item_id is not None:
                    seen_ids.add(item_id)
                unique_items.append(item)
        
        return unique_items


cache_manager = CacheManager()
