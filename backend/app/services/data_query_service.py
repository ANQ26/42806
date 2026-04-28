import logging
from datetime import datetime, timedelta
from functools import wraps
from typing import List, Dict, Optional, Tuple

from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy import and_, or_, select

from app import db
from app.models import User, Anime, Category, Rating, Favorite, WatchHistory, anime_categories

logger = logging.getLogger(__name__)

MIN_RECOMMENDATIONS = 1
MAX_RECOMMENDATIONS = 100
DEFAULT_RECOMMENDATIONS = 10

MIN_RATING = 1
MAX_RATING = 10

MIN_PAGE = 1
MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20


def validate_positive_integer(value, min_val, max_val, default):
    try:
        num = int(value)
        if num < min_val:
            return min_val
        if num > max_val:
            return max_val
        return num
    except (TypeError, ValueError):
        return default


def validate_recommendation_count(n):
    return validate_positive_integer(n, MIN_RECOMMENDATIONS, MAX_RECOMMENDATIONS, DEFAULT_RECOMMENDATIONS)


def validate_rating(score):
    try:
        num = float(score)
        return MIN_RATING <= num <= MAX_RATING
    except (TypeError, ValueError):
        return False


def validate_page_params(page, per_page):
    page = validate_positive_integer(page, MIN_PAGE, 999999, MIN_PAGE)
    per_page = validate_positive_integer(per_page, 1, MAX_PAGE_SIZE, DEFAULT_PAGE_SIZE)
    return page, per_page


class DataQueryService:
    @staticmethod
    def get_animes_with_user_info(user_id: Optional[int], anime_ids: List[int]) -> Dict[int, Dict]:
        if not anime_ids:
            return {}

        query = (
            db.session.query(Anime)
            .options(selectinload(Anime.categories))
            .filter(Anime.id.in_(anime_ids))
        )
        animes = query.all()

        result = {}
        for anime in animes:
            result[anime.id] = anime.to_dict()

        if user_id:
            favorites = (
                db.session.query(Favorite)
                .filter(Favorite.user_id == user_id, Favorite.anime_id.in_(anime_ids))
                .all()
            )
            for fav in favorites:
                if fav.anime_id in result:
                    result[fav.anime_id]['is_favorited'] = True
                    result[fav.anime_id]['is_following'] = fav.is_following
                    result[fav.anime_id]['current_episode'] = fav.current_episode
                else:
                    result[fav.anime_id] = {
                        'is_favorited': True,
                        'is_following': fav.is_following,
                        'current_episode': fav.current_episode
                    }

            ratings = (
                db.session.query(Rating)
                .filter(Rating.user_id == user_id, Rating.anime_id.in_(anime_ids))
                .all()
            )
            for rating in ratings:
                if rating.anime_id in result:
                    result[rating.anime_id]['user_rating'] = rating.score
                else:
                    result[rating.anime_id] = {'user_rating': rating.score}

        return result

    @staticmethod
    def get_user_favorites_with_animes(user_id: int, page: int = 1, per_page: int = 20) -> Tuple[List[Dict], int]:
        page, per_page = validate_page_params(page, per_page)

        count_query = (
            db.session.query(db.func.count(Favorite.id))
            .filter(Favorite.user_id == user_id)
        )
        total = count_query.scalar()

        query = (
            db.session.query(Favorite)
            .options(joinedload(Favorite.anime).selectinload(Anime.categories))
            .filter(Favorite.user_id == user_id)
            .order_by(Favorite.updated_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        favorites = query.all()

        result = []
        for fav in favorites:
            fav_dict = fav.to_dict()
            if fav.anime:
                fav_dict['anime'] = fav.anime.to_dict()
            result.append(fav_dict)

        return result, total

    @staticmethod
    def get_user_history_with_animes(user_id: int, page: int = 1, per_page: int = 20) -> Tuple[List[Dict], int]:
        page, per_page = validate_page_params(page, per_page)

        count_query = (
            db.session.query(db.func.count(WatchHistory.id))
            .filter(WatchHistory.user_id == user_id)
        )
        total = count_query.scalar()

        query = (
            db.session.query(WatchHistory)
            .options(joinedload(WatchHistory.anime).selectinload(Anime.categories))
            .filter(WatchHistory.user_id == user_id)
            .order_by(WatchHistory.updated_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        history_list = query.all()

        result = []
        for hist in history_list:
            hist_dict = hist.to_dict()
            if hist.anime:
                hist_dict['anime'] = hist.anime.to_dict()
            result.append(hist_dict)

        return result, total

    @staticmethod
    def get_user_ratings_with_animes(user_id: int, page: int = 1, per_page: int = 20) -> Tuple[List[Dict], int]:
        page, per_page = validate_page_params(page, per_page)

        count_query = (
            db.session.query(db.func.count(Rating.id))
            .filter(Rating.user_id == user_id)
        )
        total = count_query.scalar()

        query = (
            db.session.query(Rating)
            .options(joinedload(Rating.anime).selectinload(Anime.categories))
            .filter(Rating.user_id == user_id)
            .order_by(Rating.updated_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        ratings = query.all()

        result = []
        for rating in ratings:
            rating_dict = rating.to_dict()
            if rating.anime:
                rating_dict['anime'] = rating.anime.to_dict()
            result.append(rating_dict)

        return result, total

    @staticmethod
    def search_animes(
        keyword: Optional[str] = None,
        category_id: Optional[int] = None,
        status: Optional[str] = None,
        min_rating: Optional[float] = None,
        sort_by: str = 'rating_avg',
        sort_order: str = 'desc',
        page: int = 1,
        per_page: int = 20,
        user_id: Optional[int] = None
    ) -> Tuple[List[Dict], int]:
        page, per_page = validate_page_params(page, per_page)

        query = db.session.query(Anime)

        if category_id:
            query = query.filter(Anime.categories.any(id=category_id))

        if status:
            query = query.filter_by(status=status)

        if keyword:
            query = query.filter(
                or_(
                    Anime.title.contains(keyword),
                    Anime.original_title.contains(keyword),
                    Anime.synopsis.contains(keyword),
                    Anime.studio.contains(keyword)
                )
            )

        if min_rating is not None and min_rating > 0:
            query = query.filter(Anime.rating_avg >= min_rating)

        sort_columns = {
            'rating_avg': Anime.rating_avg,
            'view_count': Anime.view_count,
            'release_date': Anime.release_date,
            'title': Anime.title,
            'created_at': Anime.created_at,
            'episodes': Anime.episodes
        }
        sort_column = sort_columns.get(sort_by, Anime.rating_avg)

        if sort_order == 'desc':
            query = query.order_by(sort_column.desc().nullslast())
        else:
            query = query.order_by(sort_column.asc().nullsfirst())

        count_query = query.with_entities(db.func.count(Anime.id))
        total = count_query.scalar()

        query = (
            query
            .options(selectinload(Anime.categories))
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        animes = query.all()

        anime_ids = [a.id for a in animes]

        user_info = {}
        if user_id and anime_ids:
            user_info = DataQueryService.get_animes_with_user_info(user_id, anime_ids)

        result = []
        for anime in animes:
            anime_dict = anime.to_dict()
            if anime.id in user_info:
                anime_dict.update(user_info[anime.id])
            result.append(anime_dict)

        return result, total

    @staticmethod
    def get_user_rated_anime_ids(user_id: int) -> List[int]:
        query = (
            db.session.query(Rating.anime_id)
            .filter(Rating.user_id == user_id)
        )
        return [row[0] for row in query.all()]

    @staticmethod
    def get_user_interacted_anime_ids(user_id: int) -> List[int]:
        rated = set(DataQueryService.get_user_rated_anime_ids(user_id))
        
        favorites = (
            db.session.query(Favorite.anime_id)
            .filter(Favorite.user_id == user_id)
            .all()
        )
        favorite_ids = set(row[0] for row in favorites)
        
        history = (
            db.session.query(WatchHistory.anime_id)
            .filter(WatchHistory.user_id == user_id)
            .all()
        )
        history_ids = set(row[0] for row in history)
        
        return list(rated | favorite_ids | history_ids)

    @staticmethod
    def get_user_category_preferences(user_id: int) -> Dict[int, float]:
        category_scores = {}
        
        favorites = (
            db.session.query(Favorite)
            .options(joinedload(Favorite.anime).selectinload(Anime.categories))
            .filter(Favorite.user_id == user_id)
            .all()
        )
        for fav in favorites:
            if fav.anime:
                for cat in fav.anime.categories:
                    category_scores[cat.id] = category_scores.get(cat.id, 0) + 2.0

        history = (
            db.session.query(WatchHistory)
            .options(joinedload(WatchHistory.anime).selectinload(Anime.categories))
            .filter(WatchHistory.user_id == user_id)
            .all()
        )
        for hist in history:
            if hist.anime:
                for cat in hist.anime.categories:
                    category_scores[cat.id] = category_scores.get(cat.id, 0) + 1.0

        ratings = (
            db.session.query(Rating)
            .options(joinedload(Rating.anime).selectinload(Anime.categories))
            .filter(Rating.user_id == user_id, Rating.score >= 7)
            .all()
        )
        for rating in ratings:
            if rating.anime:
                for cat in rating.anime.categories:
                    category_scores[cat.id] = category_scores.get(cat.id, 0) + (rating.score - 5)

        return category_scores

    @staticmethod
    def get_animes_by_categories(
        category_ids: List[int],
        exclude_anime_ids: List[int],
        limit: int = 20
    ) -> List[Anime]:
        if not category_ids:
            return []

        query = (
            db.session.query(Anime)
            .options(selectinload(Anime.categories))
            .filter(
                Anime.categories.any(Category.id.in_(category_ids)),
                Anime.id.notin_(exclude_anime_ids) if exclude_anime_ids else True
            )
            .order_by(Anime.rating_avg.desc().nullslast())
            .limit(limit)
        )
        return query.all()

    @staticmethod
    def bulk_get_animes(anime_ids: List[int]) -> Dict[int, Anime]:
        if not anime_ids:
            return {}
        
        query = (
            db.session.query(Anime)
            .options(selectinload(Anime.categories))
            .filter(Anime.id.in_(anime_ids))
        )
        animes = query.all()
        
        return {anime.id: anime for anime in animes}

    @staticmethod
    def get_all_ratings_matrix_data() -> Tuple[List[int], List[int], Dict[int, int], Dict[int, int], List[Tuple[int, int, float]]]:
        ratings = Rating.query.all()
        
        if not ratings:
            return [], [], {}, {}, []
        
        user_ids = sorted(list(set(r.user_id for r in ratings)))
        anime_ids = sorted(list(set(r.anime_id for r in ratings)))
        
        user_id_to_idx = {uid: idx for idx, uid in enumerate(user_ids)}
        anime_id_to_idx = {aid: idx for idx, aid in enumerate(anime_ids)}
        
        ratings_data = [(r.user_id, r.anime_id, r.score) for r in ratings]
        
        return user_ids, anime_ids, user_id_to_idx, anime_id_to_idx, ratings_data


data_query_service = DataQueryService()
