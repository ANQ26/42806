<template>
  <div class="history-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Clock /></el-icon>
        观看历史
      </h1>
      <el-button type="danger" plain @click="clearHistory" v-if="history.length > 0">
        <el-icon><Delete /></el-icon>
        清空历史
      </el-button>
    </div>

    <div v-loading="loading" class="content-section">
      <template v-if="!loading && history.length === 0">
        <el-empty description="暂无观看历史">
          <el-button type="primary" @click="goToBrowse">去发现精彩</el-button>
        </el-empty>
      </template>

      <div v-else class="history-list">
        <div class="history-item" v-for="item in history" :key="item.id">
          <div class="item-cover" @click="goToAnime(item.anime.id)">
            <img :src="item.anime.cover_image || defaultCover" :alt="item.anime.title" />
            <div class="episode-badge" v-if="item.episode">
              第 {{ item.episode }} 集
            </div>
          </div>
          <div class="item-info">
            <h3 class="item-title" @click="goToAnime(item.anime.id)">
              {{ item.anime.title }}
            </h3>
            <p class="item-original" v-if="item.anime.original_title">
              {{ item.anime.original_title }}
            </p>

            <div class="item-meta">
              <div class="meta-row">
                <el-rate
                  :model-value="item.anime.rating_avg"
                  disabled
                  :max="10"
                  show-score
                  text-color="#667eea"
                />
              </div>
              <div class="meta-row">
                <span class="meta-item">
                  <el-icon><VideoCamera /></el-icon>
                  {{ item.anime.episodes || '-' }} 集
                </span>
                <span class="meta-item" v-if="item.watch_duration">
                  <el-icon><Timer /></el-icon>
                  观看 {{ formatDuration(item.watch_duration) }}
                </span>
              </div>
            </div>

            <div class="item-time">
              <el-icon><Clock /></el-icon>
              观看时间: {{ formatTime(item.updated_at || item.created_at) }}
            </div>

            <div class="item-actions">
              <el-button type="primary" size="small" @click="goToAnime(item.anime.id)">
                <el-icon><VideoPlay /></el-icon>
                继续观看
              </el-button>
              <el-button
                size="small"
                :type="item.anime.is_favorited ? 'danger' : 'default'"
                @click="toggleFavorite(item)"
              >
                <el-icon><HeartFilled v-if="item.anime.is_favorited" /><Heart v-else /></el-icon>
                {{ item.anime.is_favorited ? '已收藏' : '收藏' }}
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
        @current-change="fetchHistory"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import api from '@/utils/api'

const router = useRouter()
const userStore = useUserStore()

const history = ref([])
const loading = ref(false)
const currentPage = ref(1)
const total = ref(0)
const perPage = 20

const defaultCover = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjQwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZTJlOGYwIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzkwOTM5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuWbvueJh+WKoOi9veWksei0pTwvdGV4dD48L3N2Zz4='

onMounted(() => {
  fetchHistory()
})

const fetchHistory = async () => {
  loading.value = true
  try {
    const response = await api.get('/user/history', {
      params: { page: currentPage.value, per_page: perPage }
    })
    history.value = response.data.history
    total.value = response.data.total
  } catch (error) {
    console.error('Failed to fetch history:', error)
    ElMessage.error('获取历史记录失败')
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
  const now = new Date()
  const diff = now - date
  
  if (diff < 60000) {
    return '刚刚'
  } else if (diff < 3600000) {
    return `${Math.floor(diff / 60000)} 分钟前`
  } else if (diff < 86400000) {
    return `${Math.floor(diff / 3600000)} 小时前`
  } else if (diff < 604800000) {
    return `${Math.floor(diff / 86400000)} 天前`
  } else {
    return date.toLocaleDateString('zh-CN')
  }
}

const formatDuration = (seconds) => {
  if (!seconds) return '0 秒'
  if (seconds < 60) {
    return `${seconds} 秒`
  } else if (seconds < 3600) {
    return `${Math.floor(seconds / 60)} 分钟`
  } else {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    return minutes > 0 ? `${hours} 小时 ${minutes} 分钟` : `${hours} 小时`
  }
}

const toggleFavorite = async (item) => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }

  try {
    if (item.anime.is_favorited) {
      await api.delete(`/user/favorites/${item.anime.id}`)
      item.anime.is_favorited = false
      ElMessage.success('已取消收藏')
    } else {
      await api.post(`/user/favorites/${item.anime.id}`)
      item.anime.is_favorited = true
      ElMessage.success('收藏成功')
    }
  } catch (error) {
    console.error('Failed to toggle favorite:', error)
    ElMessage.error('操作失败')
  }
}

const clearHistory = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要清空所有观看历史吗？此操作不可恢复。',
      '提示',
      {
        confirmButtonText: '确定清空',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete('/user/history')
    history.value = []
    total.value = 0
    ElMessage.success('历史记录已清空')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to clear history:', error)
      ElMessage.error('清空失败')
    }
  }
}
</script>

<style scoped>
.history-page {
  min-height: calc(100vh - 120px);
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  margin: 0;
}

.content-section {
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  min-height: 400px;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.history-item {
  display: flex;
  gap: 20px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 12px;
  transition: all 0.3s;
}

.history-item:hover {
  background: #e4e7ed;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.item-cover {
  position: relative;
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

.episode-badge {
  position: absolute;
  bottom: 8px;
  left: 8px;
  background: rgba(0, 0, 0, 0.7);
  color: white;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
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
  margin: 0 0 10px 0;
}

.item-meta {
  margin-bottom: 10px;
}

.meta-row {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-bottom: 8px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  color: #606266;
}

.item-time {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  color: #909399;
  margin-bottom: 15px;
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
  .history-item {
    flex-direction: column;
  }

  .item-cover {
    width: 100%;
    height: 200px;
  }

  .item-actions {
    flex-direction: column;
  }
}
</style>
