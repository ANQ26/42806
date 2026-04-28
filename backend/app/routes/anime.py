from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Anime, Category, Rating, Comment, Favorite

anime_bp = Blueprint('anime', __name__)

@anime_bp.route('/categories', methods=['GET'])
def get_categories():
    categories = Category.query.all()
    return jsonify({
        'categories': [cat.to_dict() for cat in categories]
    })

@anime_bp.route('/categories', methods=['POST'])
@login_required
def create_category():
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({'error': '缺少分类名称'}), 400
    
    if Category.query.filter_by(name=data['name']).first():
        return jsonify({'error': '分类已存在'}), 400
    
    category = Category(
        name=data['name'],
        description=data.get('description')
    )
    
    try:
        db.session.add(category)
        db.session.commit()
        return jsonify({
            'message': '分类创建成功',
            'category': category.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '创建失败: ' + str(e)}), 500

@anime_bp.route('', methods=['GET'])
def get_anime_list():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    sort_by = request.args.get('sort_by', 'rating_avg')
    sort_order = request.args.get('sort_order', 'desc')
    category_id = request.args.get('category_id', type=int)
    status = request.args.get('status')
    keyword = request.args.get('keyword')
    min_rating = request.args.get('min_rating', type=float)
    
    query = Anime.query
    
    if category_id:
        query = query.filter(Anime.categories.any(id=category_id))
    
    if status:
        query = query.filter_by(status=status)
    
    if keyword:
        query = query.filter(
            db.or_(
                Anime.title.contains(keyword),
                Anime.original_title.contains(keyword),
                Anime.synopsis.contains(keyword),
                Anime.studio.contains(keyword)
            )
        )
    
    if min_rating is not None:
        query = query.filter(Anime.rating_avg >= min_rating)
    
    sort_column = getattr(Anime, sort_by, Anime.rating_avg)
    if sort_order == 'desc':
        query = query.order_by(sort_column.desc().nullslast())
    else:
        query = query.order_by(sort_column.asc().nullsfirst())
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    animes = []
    for anime in pagination.items:
        anime_dict = anime.to_dict()
        if current_user.is_authenticated:
            favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
            rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
            anime_dict['is_favorited'] = favorite is not None
            anime_dict['user_rating'] = rating.score if rating else None
            if favorite:
                anime_dict['is_following'] = favorite.is_following
                anime_dict['current_episode'] = favorite.current_episode
        animes.append(anime_dict)
    
    return jsonify({
        'animes': animes,
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    })

@anime_bp.route('/<int:anime_id>', methods=['GET'])
def get_anime(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    
    anime_dict = anime.to_dict()
    
    if current_user.is_authenticated:
        favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
        rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
        anime_dict['is_favorited'] = favorite is not None
        anime_dict['user_rating'] = rating.score if rating else None
        if favorite:
            anime_dict['is_following'] = favorite.is_following
            anime_dict['current_episode'] = favorite.current_episode
    
    return jsonify({'anime': anime_dict})

@anime_bp.route('', methods=['POST'])
@login_required
def create_anime():
    data = request.get_json()
    
    if not data or not data.get('title'):
        return jsonify({'error': '缺少必要字段'}), 400
    
    anime = Anime(
        title=data['title'],
        original_title=data.get('original_title'),
        synopsis=data.get('synopsis'),
        cover_image=data.get('cover_image'),
        status=data.get('status', 'ongoing'),
        episodes=data.get('episodes', 0),
        studio=data.get('studio')
    )
    
    if data.get('release_date'):
        from datetime import datetime
        try:
            anime.release_date = datetime.strptime(data['release_date'], '%Y-%m-%d').date()
        except ValueError:
            pass
    
    if data.get('category_ids'):
        categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
        anime.categories = categories
    
    try:
        db.session.add(anime)
        db.session.commit()
        return jsonify({
            'message': '动漫创建成功',
            'anime': anime.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '创建失败: ' + str(e)}), 500

@anime_bp.route('/<int:anime_id>', methods=['PUT'])
@login_required
def update_anime(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    data = request.get_json()
    
    if data.get('title'):
        anime.title = data['title']
    if 'original_title' in data:
        anime.original_title = data['original_title']
    if 'synopsis' in data:
        anime.synopsis = data['synopsis']
    if 'cover_image' in data:
        anime.cover_image = data['cover_image']
    if 'status' in data:
        anime.status = data['status']
    if 'episodes' in data:
        anime.episodes = data['episodes']
    if 'studio' in data:
        anime.studio = data['studio']
    
    if data.get('release_date'):
        from datetime import datetime
        try:
            anime.release_date = datetime.strptime(data['release_date'], '%Y-%m-%d').date()
        except ValueError:
            pass
    
    if 'category_ids' in data:
        if data['category_ids']:
            categories = Category.query.filter(Category.id.in_(data['category_ids'])).all()
            anime.categories = categories
        else:
            anime.categories = []
    
    try:
        db.session.commit()
        return jsonify({
            'message': '更新成功',
            'anime': anime.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '更新失败: ' + str(e)}), 500

@anime_bp.route('/<int:anime_id>', methods=['DELETE'])
@login_required
def delete_anime(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    
    try:
        db.session.delete(anime)
        db.session.commit()
        return jsonify({'message': '动漫已删除'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '删除失败: ' + str(e)}), 500

@anime_bp.route('/<int:anime_id>/comments', methods=['GET'])
def get_comments(anime_id):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Comment.query.filter_by(anime_id=anime_id, parent_id=None, is_approved=True)\
        .order_by(Comment.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    comments = []
    for comment in pagination.items:
        comment_dict = comment.to_dict(include_user=True)
        replies = Comment.query.filter_by(parent_id=comment.id, is_approved=True)\
            .order_by(Comment.created_at.asc()).all()
        comment_dict['replies'] = [reply.to_dict(include_user=True) for reply in replies]
        comments.append(comment_dict)
    
    return jsonify({
        'comments': comments,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })

@anime_bp.route('/<int:anime_id>/comments', methods=['POST'])
@login_required
def add_comment(anime_id):
    anime = Anime.query.get_or_404(anime_id)
    data = request.get_json()
    
    if not data or not data.get('content'):
        return jsonify({'error': '评论内容不能为空'}), 400
    
    parent_id = data.get('parent_id')
    if parent_id:
        parent = Comment.query.get(parent_id)
        if not parent or parent.anime_id != anime_id:
            return jsonify({'error': '无效的父评论'}), 400
    
    comment = Comment(
        user_id=current_user.id,
        anime_id=anime_id,
        content=data['content'],
        parent_id=parent_id
    )
    
    try:
        db.session.add(comment)
        db.session.commit()
        return jsonify({
            'message': '评论发布成功',
            'comment': comment.to_dict(include_user=True)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': '评论失败: ' + str(e)}), 500

@anime_bp.route('/<int:anime_id>/ratings', methods=['GET'])
def get_anime_ratings(anime_id):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Rating.query.filter_by(anime_id=anime_id).order_by(Rating.updated_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    ratings = []
    for rating in pagination.items:
        rating_dict = rating.to_dict()
        user = User.query.get(rating.user_id)
        if user:
            rating_dict['user'] = {
                'id': user.id,
                'username': user.username,
                'nickname': user.nickname,
                'avatar': user.avatar
            }
        ratings.append(rating_dict)
    
    return jsonify({
        'ratings': ratings,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    })

@anime_bp.route('/popular', methods=['GET'])
def get_popular():
    limit = request.args.get('limit', 10, type=int)
    
    animes = Anime.query.order_by(Anime.view_count.desc().nullslast()).limit(limit).all()
    
    result = []
    for anime in animes:
        anime_dict = anime.to_dict()
        if current_user.is_authenticated:
            favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
            anime_dict['is_favorited'] = favorite is not None
        result.append(anime_dict)
    
    return jsonify({'animes': result})

@anime_bp.route('/top-rated', methods=['GET'])
def get_top_rated():
    limit = request.args.get('limit', 10, type=int)
    
    animes = Anime.query.filter(Anime.rating_count >= 5)\
        .order_by(Anime.rating_avg.desc().nullslast()).limit(limit).all()
    
    result = []
    for anime in animes:
        anime_dict = anime.to_dict()
        if current_user.is_authenticated:
            favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
            anime_dict['is_favorited'] = favorite is not None
        result.append(anime_dict)
    
    return jsonify({'animes': result})

from app.models import User
