import logging
from flask import Blueprint, request, jsonify, g
from flask_login import login_required, current_user

from app.services.recommender import recommender
from app.services.data_query_service import (
    data_query_service,
    validate_recommendation_count,
    validate_positive_integer
)
from app.services.cache_manager import cache_manager
from app.services.monitoring import log_recommendation
from app.services.security import (
    admin_required,
    rate_limit_for_recommendation,
    rate_limit_for_search,
    validate_params,
    validate_rating
)
from app.models import Anime

recommendation_bp = Blueprint('recommendation', __name__)
logger = logging.getLogger(__name__)

MIN_RECS = 1
MAX_RECS = 100
DEFAULT_RECS = 10


def _get_validated_n() -> int:
    n = request.args.get('n', DEFAULT_RECS)
    return validate_recommendation_count(n)


def _build_anime_result_with_info(
    recommendations: list,
    user_id: int,
    score_key: str = 'predicted_score'
) -> list:
    if not recommendations:
        return []
    
    anime_ids = []
    score_map = {}
    
    for item in recommendations:
        if isinstance(item, tuple) and len(item) >= 1:
            anime_id = item[0]
            score = item[1] if len(item) > 1 else 0.0
        elif isinstance(item, dict):
            anime_id = item.get('id')
            score = item.get('score', 0.0)
            if 'recommendation_type' in item:
                score_map[anime_id] = {
                    'score': score,
                    'recommendation_type': item.get('recommendation_type')
                }
                continue
        else:
            continue
        
        if anime_id is not None:
            anime_ids.append(anime_id)
            if anime_id not in score_map:
                score_map[anime_id] = {'score': score}
    
    if not anime_ids:
        return []
    
    anime_info = data_query_service.get_animes_with_user_info(user_id, anime_ids)
    
    result = []
    seen_ids = set()
    
    for anime_id in anime_ids:
        if anime_id in seen_ids:
            continue
        seen_ids.add(anime_id)
        
        if anime_id in anime_info:
            anime_dict = anime_info[anime_id]
            if anime_id in score_map:
                score_data = score_map[anime_id]
                if score_data.get('score'):
                    anime_dict[score_key] = round(score_data['score'], 2)
                if score_data.get('recommendation_type'):
                    anime_dict['recommendation_type'] = score_data['recommendation_type']
            result.append(anime_dict)
    
    return result


@recommendation_bp.route('/personalized', methods=['GET'])
@login_required
@rate_limit_for_recommendation
@log_recommendation('personalized')
def get_personalized_recommendations():
    n = _get_validated_n()
    
    cached = cache_manager.get_user_recommendations(current_user.id, 'personalized')
    if cached:
        g.from_cache = True
        logger.debug(f"Returning cached personalized recommendations for user {current_user.id}")
        return jsonify({
            'recommendations': cached,
            'algorithm': 'hybrid_collaborative_filtering',
            'from_cache': True
        })
    
    try:
        recommendations = recommender.get_recommendations(current_user.id, n)
        
        result = _build_anime_result_with_info(
            recommendations,
            current_user.id,
            'predicted_score'
        )
        
        cache_manager.set_user_recommendations(
            current_user.id,
            'personalized',
            result
        )
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'hybrid_collaborative_filtering',
            'from_cache': False
        })
    except Exception as e:
        logger.error(f"Personalized recommendation error for user {current_user.id}: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/user-based', methods=['GET'])
@login_required
@rate_limit_for_recommendation
@log_recommendation('user_based')
def get_user_based_recommendations():
    n = _get_validated_n()
    
    cached = cache_manager.get_user_recommendations(current_user.id, 'user_based')
    if cached:
        g.from_cache = True
        return jsonify({
            'recommendations': cached,
            'algorithm': 'user_based_collaborative_filtering',
            'from_cache': True
        })
    
    try:
        recommender.cf.build_matrices()
        recommendations = recommender.cf.get_user_based_recommendations(current_user.id, n)
        
        result = _build_anime_result_with_info(
            recommendations,
            current_user.id,
            'predicted_score'
        )
        
        cache_manager.set_user_recommendations(current_user.id, 'user_based', result)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'user_based_collaborative_filtering',
            'from_cache': False
        })
    except Exception as e:
        logger.error(f"User-based recommendation error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/item-based', methods=['GET'])
@login_required
@rate_limit_for_recommendation
@log_recommendation('item_based')
def get_item_based_recommendations():
    n = _get_validated_n()
    
    cached = cache_manager.get_user_recommendations(current_user.id, 'item_based')
    if cached:
        g.from_cache = True
        return jsonify({
            'recommendations': cached,
            'algorithm': 'item_based_collaborative_filtering',
            'from_cache': True
        })
    
    try:
        recommender.cf.build_matrices()
        recommendations = recommender.cf.get_item_based_recommendations(current_user.id, n)
        
        result = _build_anime_result_with_info(
            recommendations,
            current_user.id,
            'predicted_score'
        )
        
        cache_manager.set_user_recommendations(current_user.id, 'item_based', result)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'item_based_collaborative_filtering',
            'from_cache': False
        })
    except Exception as e:
        logger.error(f"Item-based recommendation error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/similar/<int:anime_id>', methods=['GET'])
@rate_limit_for_search
@log_recommendation('similar')
def get_similar_animes(anime_id):
    n = _get_validated_n()
    
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
    cached = cache_manager.get_similar_animes(anime_id)
    if cached:
        g.from_cache = True
        return jsonify({
            'similar_animes': cached,
            'source_anime_id': anime_id,
            'from_cache': True
        })
    
    try:
        similar_animes = recommender.get_similar_animes(anime_id, n)
        
        user_id = current_user.id if current_user.is_authenticated else None
        result = []
        
        if similar_animes:
            anime_ids = [aid for aid, _ in similar_animes]
            similarity_map = {aid: sim for aid, sim in similar_animes}
            
            anime_info = data_query_service.get_animes_with_user_info(user_id, anime_ids)
            
            seen_ids = set()
            for anime_id_sim in anime_ids:
                if anime_id_sim in seen_ids:
                    continue
                seen_ids.add(anime_id_sim)
                
                if anime_id_sim in anime_info:
                    anime_dict = anime_info[anime_id_sim]
                    if anime_id_sim in similarity_map:
                        anime_dict['similarity_score'] = round(similarity_map[anime_id_sim], 4)
                    result.append(anime_dict)
        
        cache_manager.set_similar_animes(anime_id, result)
        
        return jsonify({
            'similar_animes': result,
            'source_anime_id': anime_id,
            'from_cache': False
        })
    except Exception as e:
        logger.error(f"Similar anime recommendation error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/trending', methods=['GET'])
@rate_limit_for_search
@log_recommendation('trending')
def get_trending():
    n = _get_validated_n()
    
    try:
        trending = recommender.get_trending_recommendations(n)
        
        user_id = current_user.id if current_user.is_authenticated else None
        result = []
        
        if trending:
            anime_ids = [aid for aid, _ in trending]
            score_map = {aid: score for aid, score in trending}
            
            anime_info = data_query_service.get_animes_with_user_info(user_id, anime_ids)
            
            for anime_id, score in trending:
                if anime_id in anime_info:
                    anime_dict = anime_info[anime_id]
                    anime_dict['trending_score'] = round(score, 2)
                    result.append(anime_dict)
        
        return jsonify({
            'trending': result
        })
    except Exception as e:
        logger.error(f"Trending recommendation error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/new-releases', methods=['GET'])
@rate_limit_for_search
def get_new_releases():
    n = _get_validated_n()
    
    try:
        new_releases = recommender.get_new_releases(n)
        
        user_id = current_user.id if current_user.is_authenticated else None
        result = []
        
        if new_releases:
            anime_ids = [aid for aid, _ in new_releases]
            
            anime_info = data_query_service.get_animes_with_user_info(user_id, anime_ids)
            
            for anime_id, score in new_releases:
                if anime_id in anime_info:
                    result.append(anime_info[anime_id])
        
        return jsonify({
            'new_releases': result
        })
    except Exception as e:
        logger.error(f"New releases error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/category-based', methods=['GET'])
@login_required
@rate_limit_for_recommendation
@log_recommendation('category_based')
def get_category_based_recommendations():
    n = _get_validated_n()
    
    cached = cache_manager.get_user_recommendations(current_user.id, 'category')
    if cached:
        g.from_cache = True
        return jsonify({
            'recommendations': cached,
            'algorithm': 'category_based',
            'from_cache': True
        })
    
    try:
        recommendations = recommender.get_based_on_categories(current_user.id, n)
        
        result = _build_anime_result_with_info(
            recommendations,
            current_user.id,
            'category_match_score'
        )
        
        cache_manager.set_user_recommendations(current_user.id, 'category', result)
        
        return jsonify({
            'recommendations': result,
            'algorithm': 'category_based',
            'from_cache': False
        })
    except Exception as e:
        logger.error(f"Category-based recommendation error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/for-you', methods=['GET'])
@login_required
@rate_limit_for_recommendation
@log_recommendation('for_you')
def get_for_you():
    n = _get_validated_n()
    
    cached = cache_manager.get_user_recommendations(current_user.id, 'for_you')
    if cached:
        g.from_cache = True
        return jsonify({
            'for_you': cached,
            'total': len(cached),
            'from_cache': True
        })
    
    try:
        personalized = recommender.get_recommendations(current_user.id, max(1, n // 3))
        category_based = recommender.get_based_on_categories(current_user.id, max(1, n // 3))
        trending = recommender.get_trending_recommendations(max(1, n // 3))
        
        combined = []
        seen_ids = set()
        
        for anime_id, score in personalized:
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                combined.append({
                    'id': anime_id,
                    'score': score,
                    'recommendation_type': 'personalized'
                })
        
        for anime_id, score in category_based:
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                combined.append({
                    'id': anime_id,
                    'score': score,
                    'recommendation_type': 'category_based'
                })
        
        for anime_id, score in trending:
            if anime_id not in seen_ids:
                seen_ids.add(anime_id)
                combined.append({
                    'id': anime_id,
                    'score': score,
                    'recommendation_type': 'trending'
                })
        
        result = _build_anime_result_with_info(
            combined,
            current_user.id,
            'score'
        )
        
        cache_manager.set_user_recommendations(current_user.id, 'for_you', result)
        
        return jsonify({
            'for_you': result,
            'total': len(result),
            'from_cache': False
        })
    except Exception as e:
        logger.error(f"For-you recommendation error: {str(e)}", exc_info=True)
        return jsonify({'error': '推荐系统错误'}), 500


@recommendation_bp.route('/refresh', methods=['POST'])
@login_required
@admin_required
def refresh_recommendations():
    try:
        logger.info(f"Admin {current_user.id} is refreshing recommendation model")
        
        recommender.cf.build_matrices()
        
        cache_manager.clear('recommendation')
        cache_manager.clear('similar')
        
        user_count = len(recommender.cf.user_id_to_idx) if recommender.cf.user_id_to_idx else 0
        anime_count = len(recommender.cf.anime_id_to_idx) if recommender.cf.anime_id_to_idx else 0
        
        logger.info(f"Recommendation model refreshed: {user_count} users, {anime_count} animes")
        
        return jsonify({
            'message': '推荐模型已刷新',
            'user_count': user_count,
            'anime_count': anime_count,
            'caches_cleared': True
        })
    except Exception as e:
        logger.error(f"Refresh recommendations error: {str(e)}", exc_info=True)
        return jsonify({'error': '刷新失败'}), 500


@recommendation_bp.route('/predict/<int:anime_id>', methods=['GET'])
@login_required
@rate_limit_for_recommendation
def predict_rating(anime_id):
    if not isinstance(anime_id, int) or anime_id <= 0:
        return jsonify({'error': '无效的动漫ID'}), 400
    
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
        
        from app.models import Rating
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
        logger.error(f"Predict rating error: {str(e)}", exc_info=True)
        return jsonify({'error': '预测失败'}), 500
