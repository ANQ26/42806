from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import User, Favorite, WatchHistory, Rating, Comment, Anime

user_bp = Blueprint('user', __name__)

@user_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    return jsonify({
        'user': current_user.to_dict()
    })

@user_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    data = request.get_json()
    
    if data.get('nickname'):
        current_user.nickname = data['nickname']
    if data.get('bio'):
        current_user.bio = data['bio']
    if data.get('avatar'):
        current_user.avatar = data['avatar']
    
    try:
        db.session.commit()
        return jsonify({
            'message': '更新成功',
            'user': current_user.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '更新失败: ' + str(e)}), 500

@user_bp.route('/password', methods=['PUT'])
@login_required
def change_password():
    data = request.get_json()
    
    if not data.get('old_password') or not data.get('new_password'):
        return jsonify({'error': '缺少必要字段'}), 400
    
    if not current_user.check_password(data['old_password']):
        return jsonify({'error': '原密码错误'}), 400
    
    current_user.set_password(data['new_password'])
    
    try:
        db.session.commit()
        return jsonify({'message': '密码修改成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '修改失败: ' + str(e)}), 500

@user_bp.route('/favorites', methods=['GET'])
@login_required
def get_favorites():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Favorite.query.filter_by(user_id=current_user.id).order_by(Favorite.updated_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    favorites = []
    for fav in pagination.items:
        anime = Anime.query.get(fav.anime_id)
        if anime:
            fav_dict = fav.to_dict()
            fav_dict['anime'] = anime.to_dict()
            favorites.append(fav_dict)
    
    return jsonify({
        'favorites': favorites,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })

@user_bp.route('/favorites/<int:anime_id>', methods=['POST'])
@login_required
def add_favorite(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    
    existing = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    if existing:
        return jsonify({'error': '已收藏该动漫'}), 400
    
    favorite = Favorite(
        user_id=current_user.id,
        anime_id=anime_id,
        is_following=request.json.get('is_following', False)
    )
    
    try:
        db.session.add(favorite)
        db.session.commit()
        return jsonify({
            'message': '收藏成功',
            'favorite': favorite.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '收藏失败: ' + str(e)}), 500

@user_bp.route('/favorites/<int:anime_id>', methods=['DELETE'])
@login_required
def remove_favorite(anime_id):
    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if not favorite:
        return jsonify({'error': '未收藏该动漫'}), 404
    
    try:
        db.session.delete(favorite)
        db.session.commit()
        return jsonify({'message': '已取消收藏'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '操作失败: ' + str(e)}), 500

@user_bp.route('/favorites/<int:anime_id>/follow', methods=['PUT'])
@login_required
def update_follow(anime_id):
    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if not favorite:
        return jsonify({'error': '未收藏该动漫'}), 404
    
    data = request.get_json()
    favorite.is_following = data.get('is_following', favorite.is_following)
    favorite.current_episode = data.get('current_episode', favorite.current_episode)
    
    try:
        db.session.commit()
        return jsonify({
            'message': '更新成功',
            'favorite': favorite.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '更新失败: ' + str(e)}), 500

@user_bp.route('/favorites/check/<int:anime_id>', methods=['GET'])
@login_required
def check_favorite(anime_id):
    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    return jsonify({
        'is_favorited': favorite is not None,
        'favorite': favorite.to_dict() if favorite else None
    })

@user_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = WatchHistory.query.filter_by(user_id=current_user.id).order_by(WatchHistory.updated_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    history = []
    for item in pagination.items:
        anime = Anime.query.get(item.anime_id)
        if anime:
            hist_dict = item.to_dict()
            hist_dict['anime'] = anime.to_dict()
            history.append(hist_dict)
    
    return jsonify({
        'history': history,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })

@user_bp.route('/history/<int:anime_id>', methods=['POST'])
@login_required
def add_history(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    
    history = WatchHistory.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    data = request.get_json() or {}
    
    if history:
        history.episode = data.get('episode', history.episode)
        history.watch_duration += data.get('watch_duration', 0)
    else:
        history = WatchHistory(
            user_id=current_user.id,
            anime_id=anime_id,
            episode=data.get('episode', 1),
            watch_duration=data.get('watch_duration', 0)
        )
        db.session.add(history)
    
    anime.view_count = (anime.view_count or 0) + 1
    
    try:
        db.session.commit()
        return jsonify({
            'message': '历史记录已更新',
            'history': history.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '更新失败: ' + str(e)}), 500

@user_bp.route('/history', methods=['DELETE'])
@login_required
def clear_history():
    try:
        WatchHistory.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        return jsonify({'message': '历史记录已清空'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '操作失败: ' + str(e)}), 500

@user_bp.route('/ratings', methods=['GET'])
@login_required
def get_ratings():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Rating.query.filter_by(user_id=current_user.id).order_by(Rating.updated_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    ratings = []
    for rating in pagination.items:
        anime = Anime.query.get(rating.anime_id)
        if anime:
            rating_dict = rating.to_dict()
            rating_dict['anime'] = anime.to_dict()
            ratings.append(rating_dict)
    
    return jsonify({
        'ratings': ratings,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })

@user_bp.route('/ratings/<int:anime_id>', methods=['POST', 'PUT'])
@login_required
def rate_anime(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    data = request.get_json()
    
    if not data or not data.get('score'):
        return jsonify({'error': '缺少评分数值'}), 400
    
    score = data['score']
    if not (1 <= score <= 10):
        return jsonify({'error': '评分必须在1-10之间'}), 400
    
    rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime_id).first()
    
    if rating:
        rating.score = score
    else:
        rating = Rating(
            user_id=current_user.id,
            anime_id=anime_id,
            score=score
        )
        db.session.add(rating)
    
    try:
        db.session.commit()
        anime.update_rating()
        db.session.commit()
        return jsonify({
            'message': '评分成功',
            'rating': rating.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '评分失败: ' + str(e)}), 500

@user_bp.route('/ratings/<int:anime_id>', methods=['DELETE'])
@login_required
def delete_rating(anime_id):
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
        
        return jsonify({'message': '评分已删除'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '删除失败: ' + str(e)}), 500

@user_bp.route('/comments', methods=['GET'])
@login_required
def get_comments():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Comment.query.filter_by(user_id=current_user.id).order_by(Comment.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    comments = []
    for comment in pagination.items:
        anime = Anime.query.get(comment.anime_id)
        comment_dict = comment.to_dict()
        if anime:
            comment_dict['anime_title'] = anime.title
        comments.append(comment_dict)
    
    return jsonify({
        'comments': comments,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })
