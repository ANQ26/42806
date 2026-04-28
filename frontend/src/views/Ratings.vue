<template>
  <div class="ratings-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Star /></el-icon>
        我的评分
      </h1>
      <div class="stats-info">
        <el-statistic title="总评分" :value="stats.total" class="stat-item" />
        <el-statistic title="平均评分" :value="stats.avg" :precision="1" class="stat-item" />
        <el-statistic title="最高评分" :value="stats.max" class="stat-item" />
      </div>
    </div>

    <div v-loading="loading" class="content-section">
      <template v-if="!loading && ratings.length === 0">
        <el-empty description="暂无评分记录">
          <p style="font-size: 14px; color: #909399; margin-bottom: 20px;">
            给动漫评分可以帮助我们为你提供更精准的个性化推荐
          </p>
          <el-button type="primary" @click="goToBrowse">去浏览动漫</el-button>
        </el-empty>
      </template>

      <div v-else class="ratings-list">
        <div class="rating-item" v-for="item in ratings" :key="item.id">
          <div class="item-cover" @click="goToAnime(item.anime.id)">
            <img :src="item.anime.cover_image || defaultCover" :alt="item.anime.title" />
          </div>
          <div class="item-info">
            <h3 class="item-title" @click="goToAnime(item.anime.id)">
              {{ item.anime.title }}
            </h3>
            <p class="item-original" v-if="item.anime.original_title">
              {{ item.anime.original_title }}
            </p>

            <div class="rating-section">
              <div class="my-rating">
                <span class="rating-label">我的评分:</span>
                <el-rate
                  v-model="item.score"
                  :max="10"
                  allow-half
                  show-score
                  text-color="#667eea"
                  @change="updateRating(item)"
                />
              </div>
              <div class="anime-rating">
                <span class="rating-label">整体评分:</span>
                <el-rate
                  :model-value="item.anime.rating_avg"
                  disabled
                  :max="10"
                  show-score
                  text-color="#f59e0b"
                />
                <span class="rating-count">({{ item.anime.rating_count }} 人评价)</span>
              </div>
            </div>

            <div class="item-meta">
              <span class="meta-item">
                <el-icon><VideoCamera /></el-icon>
                {{ item.anime.episodes || '-' }} 集
              </span>
              <span class="meta-item" v-if="item.anime.studio">
                <el-icon><OfficeBuilding /></el-icon>
                {{ item.anime.studio }}
              </span>
              <span class="meta-item">
                <el-icon><Clock /></el-icon>
                评分时间: {{ formatTime(item.updated_at || item.created_at) }}
              </span>
            </div>

            <div class="item-actions">
              <el-button type="primary" size="small" @click="goToAnime(item.anime.id)">
                <el-icon><View /></el-icon>
                查看详情
              </el-button>
              <el-button type="danger" size="small" plain @click="deleteRating(item)">
                <el-icon><Delete /></el-icon>
                删除评分
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="pagination-wrapper" v-if="total > perPage">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="perPage"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="fetchRatings"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/utils/api'

const router = useRouter()

const ratings = ref([])
const loading = ref(false)
const currentPage = ref(1)
const total = ref(0)
const perPage = 20

const stats = reactive({
  total: 0,
  avg: 0,
  max: 0
})

const defaultCover = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjQwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZTJlOGYwIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzkwOTM5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuWbvueJh+WKoOi9veWksei0pTwvdGV4dD48L3N2Zz4='

onMounted(() => {
  fetchRatings()
})

const fetchRatings = async () => {
  loading.value = true
  try {
    const response = await api.get('/user/ratings', {
      params: { page: currentPage.value, per_page: perPage }
    })
    ratings.value = response.data.ratings
    total.value = response.data.total
    
    if (ratings.value.length > 0) {
      const scores = ratings.value.map(r => r.score)
      stats.total = total.value
      stats.avg = scores.reduce((a, b) => a + b, 0) / scores.length
      stats.max = Math.max(...scores)
    }
  } catch (error) {
    console.error('Failed to fetch ratings:', error)
    ElMessage.error('获取评分记录失败')
  } finally {
    loading.value = false
  }
}

const goToAnime = (id) => {
  router.push(`/anime/${id}`)
}

const goToBrowse = () => {
  router.push('/browse')
}

const formatTime = (timeStr) => {
  if (!timeStr) return '-'
  const date = new Date(timeStr)
  return date.toLocaleDateString('zh-CN')
}

const updateRating = async (item) => {
  try {
    await api.post(`/user/ratings/${item.anime_id}`, { score: item.score })
    ElMessage.success('评分已更新')
  } catch (error) {
    console.error('Failed to update rating:', error)
    ElMessage.error('更新评分失败')
  }
}

const deleteRating = async (item) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除对 "${item.anime.title}" 的评分吗？`,
      '提示',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/user/ratings/${item.anime_id}`)
    ratings.value = ratings.value.filter(r => r.id !== item.id)
    total.value--
    
    if (ratings.value.length > 0) {
      const scores = ratings.value.map(r => r.score)
      stats.total = total.value
      stats.avg = scores.reduce((a, b) => a + b, 0) / scores.length
      stats.max = Math.max(...scores)
    } else {
      stats.total = 0
      stats.avg = 0
      stats.max = 0
    }
    
    ElMessage.success('评分已删除')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete rating:', error)
      ElMessage.error('删除评分失败')
    }
  }
}
</script>

<style scoped>
.ratings-page {
  min-height: calc(100vh - 120px);
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  margin: 0 0 20px 0;
}

.stats-info {
  display: flex;
  gap: 40px;
  background: white;
  padding: 20px;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.stat-item {
  text-align: center;
}

.content-section {
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  min-height: 400px;
}

.ratings-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.rating-item {
  display: flex;
  gap: 20px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 12px;
  transition: all 0.3s;
}

.rating-item:hover {
  background: #e4e7ed;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.item-cover {
  flex-shrink: 0;
  width: 120px;
  height: 168px;
  cursor: pointer;
  border-radius: 8px;
  overflow: hidden;
}

.item-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.item-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.item-title {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
  margin: 0 0 5px 0;
  cursor: pointer;
  transition: color 0.3s;
}

.item-title:hover {
  color: #667eea;
}

.item-original {
  font-size: 13px;
  color: #909399;
  margin: 0 0 15px 0;
}

.rating-section {
  margin-bottom: 15px;
}

.my-rating,
.anime-rating {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.rating-label {
  font-size: 14px;
  color: #606266;
  min-width: 80px;
}

.rating-count {
  font-size: 12px;
  color: #909399;
  margin-left: 5px;
}

.item-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  margin-bottom: 15px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  color: #606266;
}

.item-actions {
  display: flex;
  gap: 10px;
  margin-top: auto;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 30px;
}

@media (max-width: 768px) {
  .rating-item {
    flex-direction: column;
  }

  .item-cover {
    width: 100%;
    height: 200px;
  }

  .stats-info {
    flex-direction: column;
    gap: 20px;
  }

  .my-rating,
  .anime-rating {
    flex-direction: column;
    align-items: flex-start;
  }

  .item-actions {
    flex-direction: column;
  }
}
</style>
