import logging
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy.orm import joinedload, selectinload

from app import db
from app.models import Anime, Category, Rating, Comment, Favorite, User
from app.services.data_query_service import (
    data_query_service,
    validate_page_params,
    validate_positive_integer
)
from app.services.cache_manager import cache_manager
from app.services.security import (
    rate_limit_for_search,
    rate_limit_for_user_actions,
    validate_rating
)
from app.services.monitoring import log_data_access

anime_bp = Blueprint('anime', __name__)
logger = logging.getLogger(__name__)

VALID_STATUSES = ['ongoing', 'completed', 'upcoming']
VALID_SORT_FIELDS = ['rating_avg', 'view_count', 'release_date', 'title', 'created_at', 'episodes']
VALID_SORT_ORDERS = ['asc', 'desc']

TITLE_MAX_LENGTH = 200
ORIGINAL_TITLE_MAX_LENGTH = 200
SYNOPSIS_MAX_LENGTH = 5000
COVER_IMAGE_MAX_LENGTH = 500
STUDIO_MAX_LENGTH = 100
COMMENT_MAX_LENGTH = 2000


def _invalidate_anime_cache(anime_id: int):
    cache_manager.invalidate_anime_cache(anime_id)
    logger.debug(f"Invalidated anime cache for anime {anime_id}")


@anime_bp.route('/categories', methods=['GET'])
@log_data_access('get', 'categories')
def get_categories():
    try:
        categories = Category.query.all()
        return jsonify({
            'categories': [cat.to_dict() for cat in categories]
        })
    except Exception as e:
        logger.error(f"Failed to get categories: {str(e)}")
        return jsonify({'error': '获取分类失败'}), 500


@anime_bp.route('/categories', methods=['POST'])
@login_required
def create_category():
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({'error': '缺少分类名称'}), 400
    
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': '分类名称不能为空'}), 400
    
    if len(name) > 50:
        return jsonify({'error': '分类名称不能超过50个字符'}), 400
    
    if Category.query.filter_by(name=name).first():
        return jsonify({'error': '分类已存在'}), 400
    
    description = data.get('description', '').strip()
    if len(description) > 500:
        return jsonify({'error': '分类描述不能超过500个字符'}), 400
    
    category = Category(
        name=name,
        description=description if description else None
    )
    
    try:
        db.session.add(category)
        db.session.commit()
        
        logger.info(f"Category created: {name} by user {current_user.id}")
        
        return jsonify({
            'message': '分类创建成功',
            'category': category.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create category: {str(e)}")
        return jsonify({'error': '创建失败'}), 500


@anime_bp.route('', methods=['GET'])
@rate_limit_for_search
@log_data_access('get', 'anime_list')
def get_anime_list():
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    sort_by = request.args.get('sort_by', 'rating_avg')
    sort_order = request.args.get('sort_order', 'desc')
    category_id = request.args.get('category_id')
    status = request.args.get('status')
    keyword = request.args.get('keyword', '').strip()
    min_rating = request.args.get('min_rating')
    
    page, per_page = validate_page_params(page, per_page)
    
    if sort_by not in VALID_SORT_FIELDS:
        sort_by = 'rating_avg'
    
    if sort_order not in VALID_SORT_ORDERS:
        sort_order = 'desc'
    
    if status and status not in VALID_STATUSES:
        return jsonify({'error': f'无效的状态值，有效值为: {VALID_STATUSES}'}), 400
    
    category_id_int = None
    if category_id:
        try:
            category_id_int = int(category_id)
            if category_id_int <= 0:
                return jsonify({'error': '分类ID必须是正整数'}), 400
        except (TypeError, ValueError):
            return jsonify({'error': '无效的分类ID'}), 400
    
    min_rating_float = None
    if min_rating is not None:
        try:
            min_rating_float = float(min_rating)
            if min_rating_float < 0 or min_rating_float > 10:
                return jsonify({'error': '最低评分必须在0-10之间'}), 400
        except (TypeError, ValueError):
            return jsonify({'error': '无效的最低评分值'}), 400
    
    if keyword and len(keyword) > 100:
        return jsonify({'error': '搜索关键词不能超过100个字符'}), 400
    
    try:
        user_id = current_user.id if current_user.is_authenticated else None
        
        animes, total = data_query_service.search_animes(
            keyword=keyword if keyword else None,
            category_id=category_id_int,
            status=status,
            min_rating=min_rating_float,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            per_page=per_page,
            user_id=user_id
        )
        
        return jsonify({
            'animes': animes,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if total > 0 else 0
        })
    except Exception as e:
        logger.error(f"Failed to get anime list: {str(e)}", exc_info=True)
        return jsonify({'error': '获取动漫列表失败'}), 500


@anime_bp.route('/<int:anime_id>', methods=['GET'])
@rate_limit_for_search
@log_data_access('get', 'anime_detail')
def get_anime(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    try:
        query = Anime.query.options(
            selectinload(Anime.categories)
        )
        anime = query.get_or_404(anime_id)
        
        anime_dict = anime.to_dict()
        
        if current_user.is_authenticated:
            user_id = current_user.id
            favorite = Favorite.query.filter_by(user_id=user_id, anime_id=anime.id).first()
            rating = Rating.query.filter_by(user_id=user_id, anime_id=anime.id).first()
            anime_dict['is_favorited'] = favorite is not None
            anime_dict['user_rating'] = rating.score if rating else None
            if favorite:
                anime_dict['is_following'] = favorite.is_following
                anime_dict['current_episode'] = favorite.current_episode
        
        return jsonify({'anime': anime_dict})
    except Exception as e:
        logger.error(f"Failed to get anime {anime_id}: {str(e)}")
        return jsonify({'error': '获取动漫详情失败'}), 500


@anime_bp.route('', methods=['POST'])
@login_required
def create_anime():
    data = request.get_json()
    
    if not data or not data.get('title'):
        return jsonify({'error': '缺少必要字段'}), 400
    
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': '标题不能为空'}), 400
    if len(title) > TITLE_MAX_LENGTH:
        return jsonify({'error': f'标题不能超过{TITLE_MAX_LENGTH}个字符'}), 400
    
    original_title = data.get('original_title', '').strip()
    if original_title and len(original_title) > ORIGINAL_TITLE_MAX_LENGTH:
        return jsonify({'error': f'原名不能超过{ORIGINAL_TITLE_MAX_LENGTH}个字符'}), 400
    
    synopsis = data.get('synopsis', '').strip()
    if synopsis and len(synopsis) > SYNOPSIS_MAX_LENGTH:
        return jsonify({'error': f'简介不能超过{SYNOPSIS_MAX_LENGTH}个字符'}), 400
    
    cover_image = data.get('cover_image', '').strip()
    if cover_image and len(cover_image) > COVER_IMAGE_MAX_LENGTH:
        return jsonify({'error': f'封面URL不能超过{COVER_IMAGE_MAX_LENGTH}个字符'}), 400
    
    status = data.get('status', 'ongoing')
    if status not in VALID_STATUSES:
        return jsonify({'error': f'无效的状态值，有效值为: {VALID_STATUSES}'}), 400
    
    episodes = 0
    if 'episodes' in data:
        try:
            episodes = int(data['episodes'])
            if episodes < 0:
                return jsonify({'error': '集数不能为负数'}), 400
        except (TypeError, ValueError):
            return jsonify({'error': '无效的集数值'}), 400
    
    studio = data.get('studio', '').strip()
    if studio and len(studio) > STUDIO_MAX_LENGTH:
        return jsonify({'error': f'制作公司名称不能超过{STUDIO_MAX_LENGTH}个字符'}), 400
    
    anime = Anime(
        title=title,
        original_title=original_title if original_title else None,
        synopsis=synopsis if synopsis else None,
        cover_image=cover_image if cover_image else None,
        status=status,
        episodes=episodes,
        studio=studio if studio else None
    )
    
    if data.get('release_date'):
        try:
            anime.release_date = datetime.strptime(data['release_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': '无效的日期格式，应为 YYYY-MM-DD'}), 400
    
    if data.get('category_ids'):
        try:
            category_ids = [int(cid) for cid in data['category_ids']]
            categories = Category.query.filter(Category.id.in_(category_ids)).all()
            anime.categories = categories
        except (TypeError, ValueError):
            return jsonify({'error': '无效的分类ID列表'}), 400
    
    try:
        db.session.add(anime)
        db.session.commit()
        
        logger.info(f"Anime created: {title} (ID: {anime.id}) by user {current_user.id}")
        
        return jsonify({
            'message': '动漫创建成功',
            'anime': anime.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create anime: {str(e)}")
        return jsonify({'error': '创建失败'}), 500


@anime_bp.route('/<int:anime_id>', methods=['PUT'])
@login_required
def update_anime(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    anime = Anime.query.get_or_404(anime_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'error': '无效的请求数据'}), 400
    
    if data.get('title'):
        title = data.get('title', '').strip()
        if not title:
            return jsonify({'error': '标题不能为空'}), 400
        if len(title) > TITLE_MAX_LENGTH:
            return jsonify({'error': f'标题不能超过{TITLE_MAX_LENGTH}个字符'}), 400
        anime.title = title
    
    if 'original_title' in data:
        original_title = data.get('original_title', '').strip()
        if original_title and len(original_title) > ORIGINAL_TITLE_MAX_LENGTH:
            return jsonify({'error': f'原名不能超过{ORIGINAL_TITLE_MAX_LENGTH}个字符'}), 400
        anime.original_title = original_title if original_title else None
    
    if 'synopsis' in data:
        synopsis = data.get('synopsis', '').strip()
        if synopsis and len(synopsis) > SYNOPSIS_MAX_LENGTH:
            return jsonify({'error': f'简介不能超过{SYNOPSIS_MAX_LENGTH}个字符'}), 400
        anime.synopsis = synopsis if synopsis else None
    
    if 'cover_image' in data:
        cover_image = data.get('cover_image', '').strip()
        if cover_image and len(cover_image) > COVER_IMAGE_MAX_LENGTH:
            return jsonify({'error': f'封面URL不能超过{COVER_IMAGE_MAX_LENGTH}个字符'}), 400
        anime.cover_image = cover_image if cover_image else None
    
    if 'status' in data:
        status = data.get('status')
        if status not in VALID_STATUSES:
            return jsonify({'error': f'无效的状态值，有效值为: {VALID_STATUSES}'}), 400
        anime.status = status
    
    if 'episodes' in data:
        try:
            episodes = int(data['episodes'])
            if episodes < 0:
                return jsonify({'error': '集数不能为负数'}), 400
            anime.episodes = episodes
        except (TypeError, ValueError):
            return jsonify({'error': '无效的集数值'}), 400
    
    if 'studio' in data:
        studio = data.get('studio', '').strip()
        if studio and len(studio) > STUDIO_MAX_LENGTH:
            return jsonify({'error': f'制作公司名称不能超过{STUDIO_MAX_LENGTH}个字符'}), 400
        anime.studio = studio if studio else None
    
    if data.get('release_date'):
        try:
            anime.release_date = datetime.strptime(data['release_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': '无效的日期格式，应为 YYYY-MM-DD'}), 400
    
    if 'category_ids' in data:
        try:
            if data['category_ids']:
                category_ids = [int(cid) for cid in data['category_ids']]
                categories = Category.query.filter(Category.id.in_(category_ids)).all()
                anime.categories = categories
            else:
                anime.categories = []
        except (TypeError, ValueError):
            return jsonify({'error': '无效的分类ID列表'}), 400
    
    try:
        db.session.commit()
        
        _invalidate_anime_cache(anime_id)
        
        logger.info(f"Anime updated: {anime.title} (ID: {anime_id}) by user {current_user.id}")
        
        return jsonify({
            'message': '更新成功',
            'anime': anime.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to update anime {anime_id}: {str(e)}")
        return jsonify({'error': '更新失败'}), 500


@anime_bp.route('/<int:anime_id>', methods=['DELETE'])
@login_required
def delete_anime(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    anime = Anime.query.get_or_404(anime_id)
    anime_title = anime.title
    
    try:
        db.session.delete(anime)
        db.session.commit()
        
        _invalidate_anime_cache(anime_id)
        
        logger.info(f"Anime deleted: {anime_title} (ID: {anime_id}) by user {current_user.id}")
        
        return jsonify({'message': '动漫已删除'})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to delete anime {anime_id}: {str(e)}")
        return jsonify({'error': '删除失败'}), 500


@anime_bp.route('/<int:anime_id>/comments', methods=['GET'])
@rate_limit_for_search
def get_comments(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    
    page, per_page = validate_page_params(page, per_page)
    
    try:
        query = Comment.query.options(
            joinedload(Comment.user),
            joinedload(Comment.replies).joinedload(Comment.user)
        ).filter_by(
            anime_id=anime_id,
            parent_id=None,
            is_approved=True
        ).order_by(Comment.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        comments = []
        for comment in pagination.items:
            comment_dict = comment.to_dict(include_user=True)
            replies = [reply.to_dict(include_user=True) for reply in comment.replies if reply.is_approved]
            comment_dict['replies'] = sorted(replies, key=lambda x: x['created_at'] if x.get('created_at') else '')
            comments.append(comment_dict)
        
        return jsonify({
            'comments': comments,
            'total': pagination.total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Failed to get comments for anime {anime_id}: {str(e)}")
        return jsonify({'error': '获取评论失败'}), 500


@anime_bp.route('/<int:anime_id>/comments', methods=['POST'])
@login_required
@rate_limit_for_user_actions
def add_comment(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    anime = Anime.query.get_or_404(anime_id)
    data = request.get_json()
    
    if not data or not data.get('content'):
        return jsonify({'error': '评论内容不能为空'}), 400
    
    content = data.get('content', '').strip()
    if not content:
        return jsonify({'error': '评论内容不能为空'}), 400
    if len(content) > COMMENT_MAX_LENGTH:
        return jsonify({'error': f'评论不能超过{COMMENT_MAX_LENGTH}个字符'}), 400
    
    parent_id = data.get('parent_id')
    if parent_id:
        try:
            parent_id = int(parent_id)
            parent = Comment.query.get(parent_id)
            if not parent or parent.anime_id != anime_id:
                return jsonify({'error': '无效的父评论'}), 400
        except (TypeError, ValueError):
            return jsonify({'error': '无效的父评论ID'}), 400
    
    comment = Comment(
        user_id=current_user.id,
        anime_id=anime_id,
        content=content,
        parent_id=parent_id
    )
    
    try:
        db.session.add(comment)
        db.session.commit()
        
        logger.info(f"Comment added by user {current_user.id} for anime {anime_id}")
        
        return jsonify({
            'message': '评论发布成功',
            'comment': comment.to_dict(include_user=True)
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to add comment: {str(e)}")
        return jsonify({'error': '评论失败'}), 500


@anime_bp.route('/<int:anime_id>/ratings', methods=['GET'])
@rate_limit_for_search
def get_anime_ratings(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    
    page, per_page = validate_page_params(page, per_page)
    
    try:
        query = Rating.query.options(
            joinedload(Rating.user)
        ).filter_by(
            anime_id=anime_id
        ).order_by(Rating.updated_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        ratings = []
        for rating in pagination.items:
            rating_dict = rating.to_dict()
            if rating.user:
                rating_dict['user'] = {
                    'id': rating.user.id,
                    'username': rating.user.username,
                    'nickname': rating.user.nickname,
                    'avatar': rating.user.avatar
                }
            ratings.append(rating_dict)
        
        return jsonify({
            'ratings': ratings,
            'total': pagination.total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Failed to get ratings for anime {anime_id}: {str(e)}")
        return jsonify({'error': '获取评分失败'}), 500


@anime_bp.route('/popular', methods=['GET'])
@rate_limit_for_search
@log_data_access('get', 'popular_anime')
def get_popular():
    limit = request.args.get('limit', 10)
    limit = validate_positive_integer(limit, 1, 50, 10)
    
    try:
        query = Anime.query.options(
            selectinload(Anime.categories)
        ).order_by(Anime.view_count.desc().nullslast()).limit(limit)
        
        animes = query.all()
        user_id = current_user.id if current_user.is_authenticated else None
        
        result = []
        for anime in animes:
            anime_dict = anime.to_dict()
            if user_id:
                favorite = Favorite.query.filter_by(user_id=user_id, anime_id=anime.id).first()
                anime_dict['is_favorited'] = favorite is not None
            result.append(anime_dict)
        
        return jsonify({'animes': result})
    except Exception as e:
        logger.error(f"Failed to get popular animes: {str(e)}")
        return jsonify({'error': '获取热门动漫失败'}), 500


@anime_bp.route('/top-rated', methods=['GET'])
@rate_limit_for_search
@log_data_access('get', 'top_rated_anime')
def get_top_rated():
    limit = request.args.get('limit', 10)
    limit = validate_positive_integer(limit, 1, 50, 10)
    
    try:
        query = Anime.query.options(
            selectinload(Anime.categories)
        ).filter(
            Anime.rating_count >= 5
        ).order_by(Anime.rating_avg.desc().nullslast()).limit(limit)
        
        animes = query.all()
        user_id = current_user.id if current_user.is_authenticated else None
        
        result = []
        for anime in animes:
            anime_dict = anime.to_dict()
            if user_id:
                favorite = Favorite.query.filter_by(user_id=user_id, anime_id=anime.id).first()
                anime_dict['is_favorited'] = favorite is not None
            result.append(anime_dict)
        
        return jsonify({'animes': result})
    except Exception as e:
        logger.error(f"Failed to get top rated animes: {str(e)}")
        return jsonify({'error': '获取高分动漫失败'}), 500
