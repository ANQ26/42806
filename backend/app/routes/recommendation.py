from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.services.recommender import recommender
from app.models import Anime, Favorite, Rating, WatchHistory

recommendation_bp = Blueprint('recommendation', __name__)

@recommendation_bp.route('/personalized', methods=['GET'])
@login_required
def get_personalized_recommendations():
    n = request.args.get('n', 10, type=int)
    
    try:
        recommendations = recommender.get_recommendations(current_user.id, n)
        
        result = []
        for anime_id, score in recommendations:
            anime = Anime.query.get(anime_id)
            if anime:
                anime_dict = anime.to_dict()
                anime_dict['predicted_score'] = round(score, 2)
                
                favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                anime_dict['is_favorited'] = favorite is not None
                anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'hybrid_collaborative_filtering'
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/user-based', methods=['GET'])
@login_required
def get_user_based_recommendations():
    n = request.args.get('n', 10, type=int)
    
    try:
        recommender.cf.build_matrices()
        recommendations = recommender.cf.get_user_based_recommendations(current_user.id, n)
        
        result = []
        for anime_id, score in recommendations:
            anime = Anime.query.get(anime_id)
            if anime:
                anime_dict = anime.to_dict()
                anime_dict['predicted_score'] = round(score, 2)
                
                favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                anime_dict['is_favorited'] = favorite is not None
                anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'user_based_collaborative_filtering'
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/item-based', methods=['GET'])
@login_required
def get_item_based_recommendations():
    n = request.args.get('n', 10, type=int)
    
    try:
        recommender.cf.build_matrices()
        recommendations = recommender.cf.get_item_based_recommendations(current_user.id, n)
        
        result = []
        for anime_id, score in recommendations:
            anime = Anime.query.get(anime_id)
            if anime:
                anime_dict = anime.to_dict()
                anime_dict['predicted_score'] = round(score, 2)
                
                favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                anime_dict['is_favorited'] = favorite is not None
                anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'item_based_collaborative_filtering'
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/similar/<int:anime_id>', methods=['GET'])
def get_similar_animes(anime_id):
    n = request.args.get('n', 10, type=int)
    
    try:
        similar_animes = recommender.get_similar_animes(anime_id, n)
        
        result = []
        for sim_anime_id, similarity in similar_animes:
            anime = Anime.query.get(sim_anime_id)
            if anime:
                anime_dict = anime.to_dict()
                anime_dict['similarity_score'] = round(similarity, 4)
                
                if current_user.is_authenticated:
                    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                    rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                    anime_dict['is_favorited'] = favorite is not None
                    anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'similar_animes': result,
            'source_anime_id': anime_id
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/trending', methods=['GET'])
def get_trending():
    n = request.args.get('n', 10, type=int)
    
    try:
        trending = recommender.get_trending_recommendations(n)
        
        result = []
        for anime_id, score in trending:
            anime = Anime.query.get(anime_id)
            if anime:
                anime_dict = anime.to_dict()
                anime_dict['trending_score'] = round(score, 2)
                
                if current_user.is_authenticated:
                    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                    rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                    anime_dict['is_favorited'] = favorite is not None
                    anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'trending': result
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/new-releases', methods=['GET'])
def get_new_releases():
    n = request.args.get('n', 10, type=int)
    
    try:
        new_releases = recommender.get_new_releases(n)
        
        result = []
        for anime_id, score in new_releases:
            anime = Anime.query.get(anime_id)
            if anime:
                anime_dict = anime.to_dict()
                
                if current_user.is_authenticated:
                    favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                    rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                    anime_dict['is_favorited'] = favorite is not None
                    anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'new_releases': result
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/category-based', methods=['GET'])
@login_required
def get_category_based_recommendations():
    n = request.args.get('n', 10, type=int)
    
    try:
        recommendations = recommender.get_based_on_categories(current_user.id, n)
        
        result = []
        for anime_id, score in recommendations:
            anime = Anime.query.get(anime_id)
            if anime:
                anime_dict = anime.to_dict()
                anime_dict['category_match_score'] = round(score, 2)
                
                favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                rating = Rating.query.filter_by(user_id=current_user.id, anime_id=anime.id).first()
                anime_dict['is_favorited'] = favorite is not None
                anime_dict['user_rating'] = rating.score if rating else None
                
                result.append(anime_dict)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'category_based'
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/for-you', methods=['GET'])
@login_required
def get_for_you():
    n = request.args.get('n', 20, type=int)
    
    try:
        personalized = recommender.get_recommendations(current_user.id, n // 3)
        category_based = recommender.get_based_on_categories(current_user.id, n // 3)
        trending = recommender.get_trending_recommendations(n // 3)
        
        seen_ids = set()
        combined = []
        
        for anime_id, score in personalized:
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                anime = Anime.query.get(anime_id)
                if anime:
                    anime_dict = anime.to_dict()
                    anime_dict['recommendation_type'] = 'personalized'
                    anime_dict['score'] = round(score, 2)
                    combined.append(anime_dict)
        
        for anime_id, score in category_based:
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                anime = Anime.query.get(anime_id)
                if anime:
                    anime_dict = anime.to_dict()
                    anime_dict['recommendation_type'] = 'category_based'
                    anime_dict['score'] = round(score, 2)
                    combined.append(anime_dict)
        
        for anime_id, score in trending:
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                anime = Anime.query.get(anime_id)
                if anime:
                    anime_dict = anime.to_dict()
                    anime_dict['recommendation_type'] = 'trending'
                    anime_dict['score'] = round(score, 2)
                    combined.append(anime_dict)
        
        for item in combined:
            favorite = Favorite.query.filter_by(user_id=current_user.id, anime_id=item['id']).first()
            rating = Rating.query.filter_by(user_id=current_user.id, anime_id=item['id']).first()
            item['is_favorited'] = favorite is not None
            item['user_rating'] = rating.score if rating else None
        
        return jsonify({
            'for_you': combined,
            'total': len(combined)
        })
    except Exception as e:
        return jsonify({'error': '推荐系统错误: ' + str(e)}), 500

@recommendation_bp.route('/refresh', methods=['POST'])
@login_required
def refresh_recommendations():
    try:
        recommender.cf.build_matrices()
        return jsonify({
            'message': '推荐模型已刷新',
            'user_count': len(recommender.cf.user_id_to_idx) if recommender.cf.user_id_to_idx else 0,
            'anime_count': len(recommender.cf.anime_id_to_idx) if recommender.cf.anime_id_to_idx else 0
        })
    except Exception as e:
        return jsonify({'error': '刷新失败: ' + str(e)}), 500

@recommendation_bp.route('/predict/<int:anime_id>', methods=['GET'])
@login_required
def predict_rating(anime_id):
    try:
        recommender.cf.build_matrices()
        
        user_based_pred = recommender.cf.predict_user_based(current_user.id, anime_id)
        item_based_pred = recommender.cf.predict_item_based(current_user.id, anime_id)
        
        predictions = {}
        if user_based_pred is not None:
            predictions['user_based'] = round(user_based_pred, 2)
        if item_based_pred is not None:
            predictions['item_based'] = round(item_based_pred, 2)
        
        if user_based_pred is not None and item_based_pred is not None:
            predictions['combined'] = round((user_based_pred + item_based_pred) / 2, 2)
        
        existing_rating = Rating.query.filter_by(
            user_id=current_user.id, 
            anime_id=anime_id
        ).first()
        
        return jsonify({
            'predictions': predictions,
            'actual_rating': existing_rating.score if existing_rating else None,
            'anime_id': anime_id
        })
    except Exception as e:
        return jsonify({'error': '预测失败: ' + str(e)}), 500
