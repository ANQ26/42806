<template>
  <div class="anime-detail-page" v-loading="loading">
    <template v-if="anime">
      <div class="detail-header">
        <div class="cover-section">
          <img :src="anime.cover_image || defaultCover" :alt="anime.title" class="cover-image" />
        </div>
        <div class="info-section">
          <h1 class="anime-title">{{ anime.title }}</h1>
          <p class="original-title" v-if="anime.original_title">{{ anime.original_title }}</p>

          <div class="rating-section">
            <el-rate v-model="userRating" :max="10" allow-half show-text @change="handleRatingChange">
              <template #text>
                <span class="rating-text" v-if="userRating > 0">
                  我的评分: {{ userRating }} 分
                </span>
                <span class="rating-text" v-else>
                  <el-icon><Star /></el-icon>
                  平均评分: {{ anime.rating_avg }} ({{ anime.rating_count }} 人评价)
                </span>
              </template>
            </el-rate>
          </div>

          <div class="meta-grid">
            <div class="meta-item">
              <span class="meta-label">状态</span>
              <el-tag :type="statusType" size="small">{{ statusText }}</el-tag>
            </div>
            <div class="meta-item" v-if="anime.episodes">
              <span class="meta-label">集数</span>
              <span class="meta-value">{{ anime.episodes }} 集</span>
            </div>
            <div class="meta-item" v-if="anime.studio">
              <span class="meta-label">制作公司</span>
              <span class="meta-value">{{ anime.studio }}</span>
            </div>
            <div class="meta-item" v-if="anime.release_date">
              <span class="meta-label">上映日期</span>
              <span class="meta-value">{{ formatDate(anime.release_date) }}</span>
            </div>
            <div class="meta-item">
              <span class="meta-label">观看次数</span>
              <span class="meta-value">{{ anime.view_count || 0 }}</span>
            </div>
          </div>

          <div class="categories" v-if="anime.categories && anime.categories.length > 0">
            <span class="meta-label">分类:</span>
            <router-link
              v-for="cat in anime.categories"
              :key="cat.id"
              :to="`/browse?category_id=${cat.id}`"
            >
              <el-tag size="small" class="category-tag">{{ cat.name }}</el-tag>
            </router-link>
          </div>

          <div class="action-buttons">
            <el-button
              :type="anime.is_favorited ? 'danger' : 'primary'"
              size="large"
              @click="toggleFavorite"
            >
              <el-icon><HeartFilled v-if="anime.is_favorited" /><Heart v-else /></el-icon>
              {{ anime.is_favorited ? '取消收藏' : '收藏' }}
            </el-button>
            <el-button
              v-if="anime.is_favorited"
              type="primary"
              size="large"
              :plain="!anime.is_following"
              @click="toggleFollow"
            >
              <el-icon><BellFilled v-if="anime.is_following" /><Bell v-else /></el-icon>
              {{ anime.is_following ? '取消追更' : '追更' }}
            </el-button>
          </div>
        </div>
      </div>

      <el-card class="section-card">
        <template #header>
          <div class="card-header">
            <el-icon><Document /></el-icon>
            简介
          </div>
        </template>
        <p class="synopsis">{{ anime.synopsis || '暂无简介' }}</p>
      </el-card>

      <el-card class="section-card" v-if="predictedRating">
        <template #header>
          <div class="card-header">
            <el-icon><MagicStick /></el-icon>
            智能预测
          </div>
        </template>
        <div class="prediction-section">
          <div class="prediction-item">
            <span class="prediction-label">基于用户协同过滤预测评分:</span>
            <el-rate :model-value="predictedRating.user_based" disabled :max="10" show-score text-color="#667eea" />
          </div>
          <div class="prediction-item" v-if="predictedRating.item_based">
            <span class="prediction-label">基于物品协同过滤预测评分:</span>
            <el-rate :model-value="predictedRating.item_based" disabled :max="10" show-score text-color="#764ba2" />
          </div>
          <div class="prediction-item" v-if="predictedRating.combined">
            <span class="prediction-label">综合预测评分:</span>
            <el-rate :model-value="predictedRating.combined" disabled :max="10" show-score text-color="#f59e0b" />
          </div>
        </div>
      </el-card>

      <el-card class="section-card" v-if="similarAnimes.length > 0">
        <template #header>
          <div class="card-header">
            <el-icon><CopyDocument /></el-icon>
            相似推荐
            <span class="header-subtitle">（基于物品协同过滤算法）</span>
          </div>
        </template>
        <el-row :gutter="20">
          <el-col :xs="12" :sm="8" :md="6" :lg="4" v-for="sim in similarAnimes" :key="sim.id">
            <AnimeCard :anime="sim" @click="goToAnime(sim.id)" />
          </el-col>
        </el-row>
      </el-card>

      <el-card class="section-card">
        <template #header>
          <div class="card-header">
            <el-icon><ChatDotRound /></el-icon>
            评论 ({{ commentsTotal }})
          </div>
        </template>

        <div class="comment-input-section" v-if="userStore.isLoggedIn">
          <el-avatar :size="40" :src="userStore.user?.avatar">
            <el-icon><User /></el-icon>
          </el-avatar>
          <div class="input-wrapper">
            <el-input
              v-model="newComment"
              type="textarea"
              :rows="2"
              placeholder="写下你的评论..."
              maxlength="500"
              show-word-limit
            />
            <el-button type="primary" :disabled="!newComment.trim()" @click="submitComment">
              发表评论
            </el-button>
          </div>
        </div>

        <div class="comments-list">
          <div v-loading="commentsLoading" class="comments-loading">
            <template v-if="!commentsLoading && comments.length === 0">
              <el-empty description="暂无评论" />
            </template>
            <div v-else class="comment-item" v-for="comment in comments" :key="comment.id">
              <el-avatar :size="40" :src="comment.user?.avatar">
                <el-icon><User /></el-icon>
              </el-avatar>
              <div class="comment-content">
                <div class="comment-header">
                  <span class="comment-author">{{ comment.user?.nickname || comment.user?.username }}</span>
                  <span class="comment-time">{{ formatTime(comment.created_at) }}</span>
                </div>
                <p class="comment-text">{{ comment.content }}</p>
                <div class="reply-section" v-if="comment.replies && comment.replies.length > 0">
                  <div class="reply-item" v-for="reply in comment.replies" :key="reply.id">
                    <el-avatar :size="24" :src="reply.user?.avatar">
                      <el-icon><User /></el-icon>
                    </el-avatar>
                    <div class="reply-content">
                      <span class="reply-author">{{ reply.user?.nickname || reply.user?.username }}</span>
                      <span class="reply-time">{{ formatTime(reply.created_at) }}</span>
                      <p class="reply-text">{{ reply.content }}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="pagination-wrapper" v-if="commentsTotal > perPage">
          <el-pagination
            v-model:current-page="commentsPage"
            :page-size="perPage"
            :total="commentsTotal"
            layout="prev, pager, next"
            @current-change="fetchComments"
          />
        </div>
      </el-card>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import api from '@/utils/api'
import AnimeCard from '@/components/AnimeCard.vue'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const anime = ref(null)
const loading = ref(false)
const userRating = ref(0)
const newComment = ref('')
const comments = ref([])
const commentsLoading = ref(false)
const commentsPage = ref(1)
const commentsTotal = ref(0)
const similarAnimes = ref([])
const predictedRating = ref(null)

const perPage = 20

const defaultCover = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjQwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZTJlOGYwIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzkwOTM5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuWbvueJh+WKoOi9veWksei0pTwvdGV4dD48L3N2Zz4='

const statusText = computed(() => {
  if (!anime.value) return ''
  const map = {
    'ongoing': '连载中',
    'completed': '已完结',
    'upcoming': '即将上线'
  }
  return map[anime.value.status] || anime.value.status
})

const statusType = computed(() => {
  if (!anime.value) return 'info'
  const map = {
    'ongoing': 'success',
    'completed': 'primary',
    'upcoming': 'warning'
  }
  return map[anime.value.status] || 'info'
})

onMounted(async () => {
  const animeId = route.params.id
  if (animeId) {
    await fetchAnime(animeId)
    if (userStore.isLoggedIn) {
      await fetchPrediction(animeId)
    }
    await fetchSimilarAnimes(animeId)
    await fetchComments()
  }
})

const fetchAnime = async (id) => {
  loading.value = true
  try {
    const response = await api.get(`/anime/${id}`)
    anime.value = response.data.anime
    userRating.value = anime.value.user_rating || 0
    
    await api.post(`/user/history/${id}`)
  } catch (error) {
    console.error('Failed to fetch anime:', error)
  } finally {
    loading.value = false
  }
}

const fetchPrediction = async (id) => {
  try {
    const response = await api.get(`/recommendation/predict/${id}`)
    predictedRating.value = response.data.predictions
  } catch (error) {
    console.error('Failed to fetch prediction:', error)
  }
}

const fetchSimilarAnimes = async (id) => {
  try {
    const response = await api.get(`/recommendation/similar/${id}`, { params: { n: 8 } })
    similarAnimes.value = response.data.similar_animes
  } catch (error) {
    console.error('Failed to fetch similar animes:', error)
  }
}

const fetchComments = async () => {
  commentsLoading.value = true
  try {
    const response = await api.get(`/anime/${route.params.id}/comments`, {
      params: { page: commentsPage.value, per_page: perPage }
    })
    comments.value = response.data.comments
    commentsTotal.value = response.data.total
  } catch (error) {
    console.error('Failed to fetch comments:', error)
  } finally {
    commentsLoading.value = false
  }
}

const handleRatingChange = async (score) => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    userRating.value = 0
    router.push('/login')
    return
  }

  try {
    await api.post(`/user/ratings/${route.params.id}`, { score })
    ElMessage.success('评分成功')
    if (anime.value) {
      anime.value.user_rating = score
    }
    await fetchAnime(route.params.id)
  } catch (error) {
    console.error('Failed to rate:', error)
    userRating.value = anime.value?.user_rating || 0
  }
}

const toggleFavorite = async () => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }

  try {
    if (anime.value.is_favorited) {
      await api.delete(`/user/favorites/${route.params.id}`)
      anime.value.is_favorited = false
      anime.value.is_following = false
      ElMessage.success('已取消收藏')
    } else {
      await api.post(`/user/favorites/${route.params.id}`)
      anime.value.is_favorited = true
      ElMessage.success('收藏成功')
    }
  } catch (error) {
    console.error('Failed to toggle favorite:', error)
  }
}

const toggleFollow = async () => {
  try {
    await api.put(`/user/favorites/${route.params.id}/follow`, {
      is_following: !anime.value.is_following
    })
    anime.value.is_following = !anime.value.is_following
    ElMessage.success(anime.value.is_following ? '已开启追更' : '已取消追更')
  } catch (error) {
    console.error('Failed to toggle follow:', error)
  }
}

const submitComment = async () => {
  if (!newComment.value.trim()) return

  try {
    await api.post(`/anime/${route.params.id}/comments`, {
      content: newComment.value.trim()
    })
    ElMessage.success('评论发表成功')
    newComment.value = ''
    commentsPage.value = 1
    await fetchComments()
  } catch (error) {
    console.error('Failed to submit comment:', error)
  }
}

const goToAnime = (id) => {
  router.push(`/anime/${id}`)
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.anime-detail-page {
  min-height: calc(100vh - 120px);
}

.detail-header {
  display: flex;
  gap: 30px;
  margin-bottom: 30px;
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.cover-section {
  flex-shrink: 0;
}

.cover-image {
  width: 250px;
  height: 350px;
  object-fit: cover;
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
}

.info-section {
  flex: 1;
}

.anime-title {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  margin: 0 0 10px 0;
}

.original-title {
  font-size: 16px;
  color: #909399;
  margin: 0 0 20px 0;
}

.rating-section {
  margin-bottom: 20px;
}

.rating-text {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 14px;
  color: #909399;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.meta-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.meta-label {
  font-size: 12px;
  color: #909399;
}

.meta-value {
  font-size: 14px;
  color: #303133;
  font-weight: 500;
}

.categories {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.category-tag {
  cursor: pointer;
}

.action-buttons {
  display: flex;
  gap: 15px;
}

.section-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: bold;
}

.header-subtitle {
  font-size: 12px;
  color: #909399;
  font-weight: normal;
}

.synopsis {
  font-size: 14px;
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}

.prediction-section {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.prediction-item {
  display: flex;
  align-items: center;
  gap: 15px;
}

.prediction-label {
  font-size: 14px;
  color: #606266;
  min-width: 200px;
}

.comment-input-section {
  display: flex;
  gap: 15px;
  margin-bottom: 30px;
  padding-bottom: 20px;
  border-bottom: 1px solid #ebeef5;
}

.input-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.comments-list {
  min-height: 100px;
}

.comment-item {
  display: flex;
  gap: 15px;
  padding: 15px 0;
  border-bottom: 1px solid #f0f0f0;
}

.comment-content {
  flex: 1;
}

.comment-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.comment-author {
  font-size: 14px;
  font-weight: bold;
  color: #303133;
}

.comment-time {
  font-size: 12px;
  color: #909399;
}

.comment-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  margin: 0;
}

.reply-section {
  margin-top: 10px;
  padding-left: 15px;
  border-left: 2px solid #e4e7ed;
}

.reply-item {
  display: flex;
  gap: 10px;
  padding: 10px 0;
}

.reply-content {
  flex: 1;
}

.reply-author {
  font-size: 12px;
  font-weight: bold;
  color: #303133;
  margin-right: 10px;
}

.reply-time {
  font-size: 11px;
  color: #909399;
}

.reply-text {
  font-size: 13px;
  color: #606266;
  margin: 5px 0 0 0;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

@media (max-width: 768px) {
  .detail-header {
    flex-direction: column;
    align-items: center;
  }

  .meta-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .action-buttons {
    flex-wrap: wrap;
  }
}
</style>
