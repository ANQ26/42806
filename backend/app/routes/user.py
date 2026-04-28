import logging
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from app import db
from app.models import User, Favorite, WatchHistory, Rating, Comment, Anime
from app.services.data_query_service import (
    data_query_service,
    validate_page_params,
    validate_rating
)
from app.services.cache_manager import cache_manager
from app.services.security import (
    rate_limit_for_user_actions,
    rate_limit_for_search
)
from app.services.monitoring import log_data_access

user_bp = Blueprint('user', __name__)
logger = logging.getLogger(__name__)


def _invalidate_user_recommendations(user_id: int):
    cache_manager.invalidate_user_cache(user_id)
    logger.debug(f"Invalidated recommendation cache for user {user_id}")


def _invalidate_anime_cache(anime_id: int):
    cache_manager.invalidate_anime_cache(anime_id)
    logger.debug(f"Invalidated similar anime cache for anime {anime_id}")


@user_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    return jsonify({
        'user': current_user.to_dict()
    })


@user_bp.route('/profile', methods=['PUT'])
@login_required
@rate_limit_for_user_actions
def update_profile():
    data = request.get_json()
    
    if data is None:
        return jsonify({'error': '无效的请求数据'}), 400
    
    if data.get('nickname'):
        if len(data['nickname']) > 80:
            return jsonify({'error': '昵称长度不能超过80个字符'}), 400
        current_user.nickname = data['nickname']
    
    if 'bio' in data:
        if data.get('bio') and len(data['bio']) > 1000:
            return jsonify({'error': '个人简介长度不能超过1000个字符'}), 400
        current_user.bio = data.get('bio')
    
    if 'avatar' in data:
        if data.get('avatar') and len(data['avatar']) > 500:
            return jsonify({'error': '头像URL过长'}), 400
        current_user.avatar = data.get('avatar')
    
    try:
        db.session.commit()
        logger.info(f"User {current_user.id} updated profile")
        return jsonify({
            'message': '更新成功',
            'user': current_user.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to update profile for user {current_user.id}: {str(e)}")
        return jsonify({'error': '更新失败'}), 500


@user_bp.route('/password', methods=['PUT'])
@login_required
@rate_limit_for_user_actions
def change_password():
    data = request.get_json()
    
    if not data or not data.get('old_password') or not data.get('new_password'):
        return jsonify({'error': '缺少必要字段'}), 400
    
    new_password = data.get('new_password')
    if len(new_password) < 6:
        return jsonify({'error': '新密码长度不能少于6位'}), 400
    
    if not current_user.check_password(data['old_password']):
        logger.warning(f"Failed password change attempt for user {current_user.id}: wrong old password")
        return jsonify({'error': '原密码错误'}), 400
    
    current_user.set_password(new_password)
    
    try:
        db.session.commit()
        logger.info(f"User {current_user.id} changed password")
        return jsonify({'message': '密码修改成功'})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to change password for user {current_user.id}: {str(e)}")
        return jsonify({'error': '修改失败'}), 500


@user_bp.route('/favorites', methods=['GET'])
@login_required
@log_data_access('get', 'favorites')
def get_favorites():
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    
    page, per_page = validate_page_params(page, per_page)
    
    try:
        favorites, total = data_query_service.get_user_favorites_with_animes(
            current_user.id, page, per_page
        )
        
        return jsonify({
            'favorites': favorites,
            'total': total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Failed to get favorites for user {current_user.id}: {str(e)}")
        return jsonify({'error': '获取收藏列表失败'}), 500


@user_bp.route('/favorites/<int:anime_id>', methods=['POST'])
@login_required
@rate_limit_for_user_actions
def add_favorite(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    anime = Anime.query.get_or_404(anime_id)
    
    existing = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    if existing:
        return jsonify({'error': '已收藏该动漫'}), 400
    
    data = request.get_json() or {}
    
    is_following = data.get('is_following', False)
    if not isinstance(is_following, bool):
        is_following = False
    
    favorite = Favorite(
        user_id=current_user.id,
        anime_id=anime_id,
        is_following=is_following
    )
    
    try:
        db.session.add(favorite)
        db.session.commit()
        
        _invalidate_user_recommendations(current_user.id)
        
        logger.info(f"User {current_user.id} added anime {anime_id} to favorites")
        
        return jsonify({
            'message': '收藏成功',
            'favorite': favorite.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to add favorite for user {current_user.id}: {str(e)}")
        return jsonify({'error': '收藏失败'}), 500


@user_bp.route('/favorites/<int:anime_id>', methods=['DELETE'])
@login_required
@rate_limit_for_user_actions
def remove_favorite(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if not favorite:
        return jsonify({'error': '未收藏该动漫'}), 404
    
    try:
        db.session.delete(favorite)
        db.session.commit()
        
        _invalidate_user_recommendations(current_user.id)
        
        logger.info(f"User {current_user.id} removed anime {anime_id} from favorites")
        
        return jsonify({'message': '已取消收藏'})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to remove favorite for user {current_user.id}: {str(e)}")
        return jsonify({'error': '操作失败'}), 500


@user_bp.route('/favorites/<int:anime_id>/follow', methods=['PUT'])
@login_required
@rate_limit_for_user_actions
def update_follow(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if not favorite:
        return jsonify({'error': '未收藏该动漫'}), 404
    
    data = request.get_json() or {}
    
    if 'is_following' in data:
        is_following = data.get('is_following')
        if isinstance(is_following, bool):
            favorite.is_following = is_following
    
    if 'current_episode' in data:
        current_episode = data.get('current_episode')
        if isinstance(current_episode, int) and current_episode >= 0:
            favorite.current_episode = current_episode
    
    try:
        db.session.commit()
        
        logger.info(f"User {current_user.id} updated follow status for anime {anime_id}")
        
        return jsonify({
            'message': '更新成功',
            'favorite': favorite.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to update follow for user {current_user.id}: {str(e)}")
        return jsonify({'error': '更新失败'}), 500


@user_bp.route('/favorites/check/<int:anime_id>', methods=['GET'])
@login_required
def check_favorite(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    return jsonify({
        'is_favorited': favorite is not None,
        'favorite': favorite.to_dict() if favorite else None
    })


@user_bp.route('/history', methods=['GET'])
@login_required
@log_data_access('get', 'history')
def get_history():
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    
    page, per_page = validate_page_params(page, per_page)
    
    try:
        history, total = data_query_service.get_user_history_with_animes(
            current_user.id, page, per_page
        )
        
        return jsonify({
            'history': history,
            'total': total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Failed to get history for user {current_user.id}: {str(e)}")
        return jsonify({'error': '获取历史记录失败'}), 500


@user_bp.route('/history/<int:anime_id>', methods=['POST'])
@login_required
@rate_limit_for_user_actions
def add_history(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    anime = Anime.query.get_or_404(anime_id)
    
    history = WatchHistory.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    data = request.get_json() or {}
    
    episode = 1
    watch_duration = 0
    
    if data.get('episode'):
        try:
            ep = int(data['episode'])
            if ep > 0:
                episode = ep
        except (TypeError, ValueError):
            pass
    
    if data.get('watch_duration'):
        try:
            wd = int(data['watch_duration'])
            if wd > 0:
                watch_duration = wd
        except (TypeError, ValueError):
            pass
    
    if history:
        history.episode = episode
        history.watch_duration += watch_duration
    else:
        history = WatchHistory(
            user_id=current_user.id,
            anime_id=anime_id,
            episode=episode,
            watch_duration=watch_duration
        )
        db.session.add(history)
    
    if anime.view_count is None:
        anime.view_count = 0
    anime.view_count += 1
    
    try:
        db.session.commit()
        
        _invalidate_user_recommendations(current_user.id)
        _invalidate_anime_cache(anime_id)
        
        return jsonify({
            'message': '历史记录已更新',
            'history': history.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to add history for user {current_user.id}: {str(e)}")
        return jsonify({'error': '更新失败'}), 500


@user_bp.route('/history', methods=['DELETE'])
@login_required
@rate_limit_for_user_actions
def clear_history():
    try:
        WatchHistory.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        
        logger.info(f"User {current_user.id} cleared watch history")
        
        return jsonify({'message': '历史记录已清空'})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to clear history for user {current_user.id}: {str(e)}")
        return jsonify({'error': '操作失败'}), 500


@user_bp.route('/ratings', methods=['GET'])
@login_required
@log_data_access('get', 'ratings')
def get_ratings():
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    
    page, per_page = validate_page_params(page, per_page)
    
    try:
        ratings, total = data_query_service.get_user_ratings_with_animes(
            current_user.id, page, per_page
        )
        
        return jsonify({
            'ratings': ratings,
            'total': total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Failed to get ratings for user {current_user.id}: {str(e)}")
        return jsonify({'error': '获取评分记录失败'}), 500


@user_bp.route('/ratings/<int:anime_id>', methods=['POST', 'PUT'])
@login_required
@rate_limit_for_user_actions
def rate_anime(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    anime = Anime.query.get_or_404(anime_id)
    data = request.get_json()
    
    if not data or not data.get('score'):
        return jsonify({'error': '缺少评分数值'}), 400
    
    score = data.get('score')
    try:
        score = float(score)
    except (TypeError, ValueError):
        return jsonify({'error': '评分必须是有效数字'}), 400
    
    if not validate_rating(score):
        return jsonify({'error': '评分必须在1-10之间'}), 400
    
    rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if rating:
        rating.score = int(score) if score == int(score) else score
    else:
        rating = Rating(
            user_id=current_user.id,
            anime_id=anime_id,
            score=int(score) if score == int(score) else score
        )
        db.session.add(rating)
    
    try:
        db.session.commit()
        anime.update_rating()
        db.session.commit()
        
        _invalidate_user_recommendations(current_user.id)
        _invalidate_anime_cache(anime_id)
        
        logger.info(f"User {current_user.id} rated anime {anime_id} with score {score}")
        
        return jsonify({
            'message': '评分成功',
            'rating': rating.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to rate anime for user {current_user.id}: {str(e)}")
        return jsonify({'error': '评分失败'}), 500


@user_bp.route('/ratings/<int:anime_id>', methods=['DELETE'])
@login_required
@rate_limit_for_user_actions
def delete_rating(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if not rating:
        return jsonify({'error': '未找到评分记录'}), 404
    
    try:
        db.session.delete(rating)
        db.session.commit()
        
        anime = Anime.query.get(anime_id)
        if anime:
            anime.update_rating()
            db.session.commit()
        
        _invalidate_user_recommendations(current_user.id)
        _invalidate_anime_cache(anime_id)
        
        logger.info(f"User {current_user.id} deleted rating for anime {anime_id}")
        
        return jsonify({'message': '评分已删除'})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to delete rating for user {current_user.id}: {str(e)}")
        return jsonify({'error': '删除失败'}), 500


@user_bp.route('/comments', methods=['GET'])
@login_required
@log_data_access('get', 'comments')
def get_comments():
    page = request.args.get('page', 1)
    per_page = request.args.get('per_page', 20)
    
    page, per_page = validate_page_params(page, per_page)
    
    try:
        from sqlalchemy.orm import joinedload
        
        query = Comment.query.filter_by(user_id=current_user.id).options(
            joinedload(Comment.anime)
        ).order_by(Comment.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        comments = []
        for comment in pagination.items:
            comment_dict = comment.to_dict()
            if comment.anime:
                comment_dict['anime_title'] = comment.anime.title
            comments.append(comment_dict)
        
        return jsonify({
            'comments': comments,
            'total': pagination.total,
            'page': page,
            'per_page': per_page
        })
    except Exception as e:
        logger.error(f"Failed to get comments for user {current_user.id}: {str(e)}")
        return jsonify({'error': '获取评论失败'}), 500
