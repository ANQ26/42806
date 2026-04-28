import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from collections import defaultdict
from app import db
from app.models import User, Anime, Rating, Favorite, WatchHistory, Category

class CollaborativeFiltering:
    def __init__(self):
        self.user_similarity_matrix = None
        self.item_similarity_matrix = None
        self.user_id_to_idx = {}
        self.idx_to_user_id = {}
        self.anime_id_to_idx = {}
        self.idx_to_anime_id = {}
        self.ratings_matrix = None
    
    def build_matrices(self):
        ratings = Rating.query.all()
        
        if not ratings:
            return
        
        user_ids = sorted(list(set(r.user_id for r in ratings)))
        anime_ids = sorted(list(set(r.anime_id for r in ratings)))
        
        self.user_id_to_idx = {uid: idx for idx, uid in enumerate(user_ids)}
        self.idx_to_user_id = {idx: uid for idx, uid in enumerate(user_ids)}
        self.anime_id_to_idx = {aid: idx for idx, aid in enumerate(anime_ids)}
        self.idx_to_anime_id = {idx: aid for idx, aid in enumerate(anime_ids)}
        
        n_users = len(user_ids)
        n_animes = len(anime_ids)
        
        self.ratings_matrix = np.zeros((n_users, n_animes))
        
        for rating in ratings:
            user_idx = self.user_id_to_idx[rating.user_id]
            anime_idx = self.anime_id_to_idx[rating.anime_id]
            self.ratings_matrix[user_idx, anime_idx] = rating.score
        
        self._compute_user_similarity()
        self._compute_item_similarity()
    
    def _compute_user_similarity(self):
        if self.ratings_matrix is None or self.ratings_matrix.size == 0:
            return
        
        user_ratings_mean = np.nanmean(np.where(self.ratings_matrix == 0, np.nan, self.ratings_matrix), axis=1, keepdims=True)
        user_ratings_mean = np.nan_to_num(user_ratings_mean, nan=0)
        
        ratings_normalized = np.where(
            self.ratings_matrix != 0,
            self.ratings_matrix - user_ratings_mean,
            0
        )
        
        self.user_similarity_matrix = cosine_similarity(ratings_normalized)
    
    def _compute_item_similarity(self):
        if self.ratings_matrix is None or self.ratings_matrix.size == 0:
            return
        
        item_ratings_mean = np.nanmean(np.where(self.ratings_matrix == 0, np.nan, self.ratings_matrix), axis=0, keepdims=True)
        item_ratings_mean = np.nan_to_num(item_ratings_mean, nan=0)
        
        ratings_normalized = np.where(
            self.ratings_matrix != 0,
            self.ratings_matrix - item_ratings_mean,
            0
        )
        
        self.item_similarity_matrix = cosine_similarity(ratings_normalized.T)
    
    def predict_user_based(self, user_id, anime_id, k=10):
        if self.user_similarity_matrix is None:
            self.build_matrices()
        
        if user_id not in self.user_id_to_idx or anime_id not in self.anime_id_to_idx:
            return None
        
        user_idx = self.user_id_to_idx[user_id]
        anime_idx = self.anime_id_to_idx[anime_id]
        
        similar_users = self.user_similarity_matrix[user_idx].copy()
        similar_users[user_idx] = 0
        
        rated_users = np.where(self.ratings_matrix[:, anime_idx] != 0)[0]
        
        if len(rated_users) == 0:
            return None
        
        similar_users = np.array([similar_users[i] if i in rated_users else 0 for i in range(len(similar_users))])
        
        top_k_indices = np.argsort(similar_users)[::-1][:k]
        top_k_similarities = similar_users[top_k_indices]
        
        if np.sum(np.abs(top_k_similarities)) == 0:
            return None
        
        user_ratings = self.ratings_matrix[top_k_indices, anime_idx]
        user_means = np.nanmean(np.where(self.ratings_matrix[top_k_indices] == 0, np.nan, self.ratings_matrix[top_k_indices]), axis=1)
        user_means = np.nan_to_num(user_means, nan=0)
        
        current_user_mean = np.nanmean(np.where(self.ratings_matrix[user_idx] == 0, np.nan, self.ratings_matrix[user_idx]))
        current_user_mean = np.nan_to_num(current_user_mean, nan=5)
        
        weighted_sum = np.sum(top_k_similarities * (user_ratings - user_means))
        prediction = current_user_mean + weighted_sum / np.sum(np.abs(top_k_similarities))
        
        return np.clip(prediction, 1, 10)
    
    def predict_item_based(self, user_id, anime_id, k=10):
        if self.item_similarity_matrix is None:
            self.build_matrices()
        
        if user_id not in self.user_id_to_idx or anime_id not in self.anime_id_to_idx:
            return None
        
        user_idx = self.user_id_to_idx[user_id]
        anime_idx = self.anime_id_to_idx[anime_id]
        
        similar_items = self.item_similarity_matrix[anime_idx].copy()
        similar_items[anime_idx] = 0
        
        rated_items = np.where(self.ratings_matrix[user_idx] != 0)[0]
        
        if len(rated_items) == 0:
            return None
        
        similar_items = np.array([similar_items[i] if i in rated_items else 0 for i in range(len(similar_items))])
        
        top_k_indices = np.argsort(similar_items)[::-1][:k]
        top_k_similarities = similar_items[top_k_indices]
        
        if np.sum(np.abs(top_k_similarities)) == 0:
            return None
        
        item_ratings = self.ratings_matrix[user_idx, top_k_indices]
        
        weighted_sum = np.sum(top_k_similarities * item_ratings)
        prediction = weighted_sum / np.sum(np.abs(top_k_similarities))
        
        return np.clip(prediction, 1, 10)
    
    def get_user_based_recommendations(self, user_id, n_recommendations=10, k=10):
        if self.user_similarity_matrix is None:
            self.build_matrices()
        
        if user_id not in self.user_id_to_idx:
            return []
        
        user_idx = self.user_id_to_idx[user_id]
        
        rated_animes = set(np.where(self.ratings_matrix[user_idx] != 0)[0])
        unrated_animes = [idx for idx in range(len(self.anime_id_to_idx)) if idx not in rated_animes]
        
        predictions = []
        for anime_idx in unrated_animes:
            anime_id = self.idx_to_anime_id[anime_idx]
            pred = self.predict_user_based(user_id, anime_id, k)
            if pred is not None:
                predictions.append((anime_id, pred))
        
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        return predictions[:n_recommendations]
    
    def get_item_based_recommendations(self, user_id, n_recommendations=10, k=10):
        if self.item_similarity_matrix is None:
            self.build_matrices()
        
        if user_id not in self.user_id_to_idx:
            return []
        
        user_idx = self.user_id_to_idx[user_id]
        
        rated_animes = set(np.where(self.ratings_matrix[user_idx] != 0)[0])
        unrated_animes = [idx for idx in range(len(self.anime_id_to_idx)) if idx not in rated_animes]
        
        predictions = []
        for anime_idx in unrated_animes:
            anime_id = self.idx_to_anime_id[anime_idx]
            pred = self.predict_item_based(user_id, anime_id, k)
            if pred is not None:
                predictions.append((anime_id, pred))
        
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        return predictions[:n_recommendations]
    
    def get_similar_animes(self, anime_id, n_similar=10):
        if self.item_similarity_matrix is None:
            self.build_matrices()
        
        if anime_id not in self.anime_id_to_idx:
            return []
        
        anime_idx = self.anime_id_to_idx[anime_id]
        
        similar_scores = self.item_similarity_matrix[anime_idx].copy()
        similar_scores[anime_idx] = 0
        
        top_indices = np.argsort(similar_scores)[::-1][:n_similar]
        
        similar_animes = []
        for idx in top_indices:
            if similar_scores[idx] > 0:
                similar_animes.append((self.idx_to_anime_id[idx], similar_scores[idx]))
        
        return similar_animes
    
    def get_combined_recommendations(self, user_id, n_recommendations=10):
        user_based = self.get_user_based_recommendations(user_id, n_recommendations * 2)
        item_based = self.get_item_based_recommendations(user_id, n_recommendations * 2)
        
        combined = defaultdict(float)
        weights = {}
        
        for anime_id, score in user_based:
            combined[anime_id] += score * 0.5
            weights[anime_id] = weights.get(anime_id, 0) + 0.5
        
        for anime_id, score in item_based:
            combined[anime_id] += score * 0.5
            weights[anime_id] = weights.get(anime_id, 0) + 0.5
        
        for anime_id in combined:
            if weights[anime_id] > 0:
                combined[anime_id] /= weights[anime_id]
        
        sorted_recs = sorted(combined.items(), key=lambda x: x[1], reverse=True)
        
        return sorted_recs[:n_recommendations]

class HybridRecommender:
    def __init__(self):
        self.cf = CollaborativeFiltering()
    
    def get_recommendations(self, user_id, n_recommendations=10):
        self.cf.build_matrices()
        
        cf_recs = self.cf.get_combined_recommendations(user_id, n_recommendations * 2)
        
        cf_dict = {aid: score for aid, score in cf_recs}
        
        favorites = Favorite.query.filter_by(user_id=user_id).all()
        history = WatchHistory.query.filter_by(user_id=user_id).all()
        
        favorite_anime_ids = [f.anime_id for f in favorites]
        history_anime_ids = [h.anime_id for h in history]
        
        similar_from_behavior = []
        for anime_id in favorite_anime_ids + history_anime_ids:
            similar = self.cf.get_similar_animes(anime_id, 5)
            similar_from_behavior.extend(similar)
        
        behavior_scores = defaultdict(float)
        for aid, score in similar_from_behavior:
            behavior_scores[aid] += score
        
        all_candidates = set(list(cf_dict.keys()) + list(behavior_scores.keys()))
        
        final_scores = {}
        for aid in all_candidates:
            cf_score = cf_dict.get(aid, 0)
            behavior_score = behavior_scores.get(aid, 0)
            
            if cf_score > 0 and behavior_score > 0:
                final_score = cf_score * 0.6 + (behavior_score * 5) * 0.4
            elif cf_score > 0:
                final_score = cf_score
            else:
                final_score = behavior_score * 5
            
            final_scores[aid] = final_score
        
        rated_anime_ids = [r.anime_id for r in Rating.query.filter_by(user_id=user_id).all()]
        for aid in rated_anime_ids:
            if aid in final_scores:
                del final_scores[aid]
        
        sorted_recs = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)
        
        return sorted_recs[:n_recommendations]
    
    def get_similar_animes(self, anime_id, n_similar=10):
        self.cf.build_matrices()
        
        cf_similar = self.cf.get_similar_animes(anime_id, n_similar * 2)
        
        anime = Anime.query.get(anime_id)
        if not anime:
            return cf_similar[:n_similar]
        
        category_ids = [c.id for c in anime.categories]
        category_animes = Anime.query.filter(
            Anime.categories.any(Category.id.in_(category_ids)),
            Anime.id != anime_id
        ).limit(n_similar * 2).all()
        
        combined = {aid: score for aid, score in cf_similar}
        
        for cat_anime in category_animes:
            if cat_anime.id in combined:
                combined[cat_anime.id] += 0.3
            else:
                combined[cat_anime.id] = 0.3
        
        sorted_similar = sorted(combined.items(), key=lambda x: x[1], reverse=True)
        
        return sorted_similar[:n_similar]
    
    def get_trending_recommendations(self, n_recommendations=10):
        from datetime import datetime, timedelta
        
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        recent_ratings = Rating.query.filter(Rating.created_at >= week_ago).all()
        
        rating_counts = defaultdict(int)
        rating_sums = defaultdict(float)
        
        for rating in recent_ratings:
            rating_counts[rating.anime_id] += 1
            rating_sums[rating.anime_id] += rating.score
        
        trending = []
        for anime_id, count in rating_counts.items():
            if count >= 3:
                avg_rating = rating_sums[anime_id] / count
                trending.append((anime_id, avg_rating, count))
        
        trending.sort(key=lambda x: (x[1], x[2]), reverse=True)
        
        return [(anime_id, score) for anime_id, score, count in trending[:n_recommendations]]
    
    def get_new_releases(self, n_recommendations=10):
        from datetime import datetime, timedelta
        
        month_ago = datetime.utcnow() - timedelta(days=30)
        
        new_animes = Anime.query.filter(
            Anime.release_date >= month_ago.date() if hasattr(month_ago, 'date') else month_ago
        ).order_by(Anime.release_date.desc()).limit(n_recommendations).all()
        
        return [(anime.id, anime.rating_avg or 5.0) for anime in new_animes]
    
    def get_based_on_categories(self, user_id, n_recommendations=10):
        favorites = Favorite.query.filter_by(user_id=user_id).all()
        history = WatchHistory.query.filter_by(user_id=user_id).all()
        ratings = Rating.query.filter_by(user_id=user_id).all()
        
        category_scores = defaultdict(float)
        
        for fav in favorites:
            anime = Anime.query.get(fav.anime_id)
            if anime:
                for cat in anime.categories:
                    category_scores[cat.id] += 2.0
        
        for hist in history:
            anime = Anime.query.get(hist.anime_id)
            if anime:
                for cat in anime.categories:
                    category_scores[cat.id] += 1.0
        
        for rating in ratings:
            if rating.score >= 7:
                anime = Anime.query.get(rating.anime_id)
                if anime:
                    for cat in anime.categories:
                        category_scores[cat.id] += (rating.score - 5)
        
        if not category_scores:
            return []
        
        top_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)[:5]
        top_category_ids = [cat_id for cat_id, score in top_categories]
        
        watched_anime_ids = set([f.anime_id for f in favorites] + 
                                 [h.anime_id for h in history] +
                                 [r.anime_id for r in ratings])
        
        recommendations = []
        for cat_id, score in top_categories:
            cat_animes = Anime.query.filter(
                Anime.categories.any(id=cat_id),
                Anime.id.notin_(watched_anime_ids)
            ).order_by(Anime.rating_avg.desc().nullslast()).limit(5).all()
            
            for anime in cat_animes:
                if anime.id not in [r[0] for r in recommendations]:
                    rec_score = (score / max(category_scores.values())) * 5
                    recommendations.append((anime.id, rec_score))
        
        recommendations.sort(key=lambda x: x[1], reverse=True)
        
        return recommendations[:n_recommendations]

recommender = HybridRecommender()
