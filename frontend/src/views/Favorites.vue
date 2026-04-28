<template>
  <div class="favorites-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Heart /></el-icon>
        我的收藏
      </h1>
      <el-tabs v-model="activeTab" class="filter-tabs">
        <el-tab-pane label="全部" name="all" />
        <el-tab-pane label="追更中" name="following" />
        <el-tab-pane label="已完结" name="completed" />
      </el-tabs>
    </div>

    <div v-loading="loading" class="content-section">
      <template v-if="!loading && favorites.length === 0">
        <el-empty description="暂无收藏的动漫">
          <el-button type="primary" @click="goToBrowse">去发现精彩</el-button>
        </el-empty>
      </template>

      <div v-else class="favorites-list">
        <div class="favorite-item" v-for="item in filteredFavorites" :key="item.id">
          <div class="item-cover" @click="goToAnime(item.anime.id)">
            <img :src="item.anime.cover_image || defaultCover" :alt="item.anime.title" />
            <div class="cover-overlay">
              <el-tag :type="getStatusType(item.anime.status)" size="small">
                {{ getStatusText(item.anime.status) }}
              </el-tag>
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
                <span class="meta-item" v-if="item.anime.studio">
                  <el-icon><OfficeBuilding /></el-icon>
                  {{ item.anime.studio }}
                </span>
              </div>
            </div>

            <div class="item-categories" v-if="item.anime.categories && item.anime.categories.length > 0">
              <el-tag
                size="small"
                v-for="cat in item.anime.categories.slice(0, 3)"
                :key="cat.id"
                class="category-tag"
              >
                {{ cat.name }}
              </el-tag>
            </div>

            <div class="item-actions">
              <template v-if="item.is_following">
                <el-button type="primary" size="small" @click="toggleFollow(item)">
                  <el-icon><BellFilled /></el-icon>
                  追更中
                </el-button>
                <div class="progress-section">
                  <span class="progress-label">已看到:</span>
                  <el-select
                    v-model="item.current_episode"
                    size="small"
                    @change="updateEpisode(item)"
                    style="width: 120px"
                  >
                    <el-option
                      v-for="n in Math.max(item.anime.episodes || 100, item.current_episode || 1)"
                      :key="n"
                      :label="`第 ${n} 集`"
                      :value="n"
                    />
                  </el-select>
                </div>
              </template>
              <el-button v-else size="small" @click="toggleFollow(item)">
                <el-icon><Bell /></el-icon>
                开始追更
              </el-button>
              <el-button type="danger" size="small" plain @click="removeFavorite(item)">
                <el-icon><Delete /></el-icon>
                取消收藏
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
        @current-change="fetchFavorites"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/utils/api'

const router = useRouter()

const favorites = ref([])
const loading = ref(false)
const activeTab = ref('all')
const currentPage = ref(1)
const total = ref(0)
const perPage = 20

const defaultCover = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjQwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZTJlOGYwIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzkwOTM5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuWbvueJh+WKoOi9veWksei0pTwvdGV4dD48L3N2Zz4='

const filteredFavorites = computed(() => {
  if (activeTab.value === 'all') {
    return favorites.value
  } else if (activeTab.value === 'following') {
    return favorites.value.filter(f => f.is_following)
  } else if (activeTab.value === 'completed') {
    return favorites.value.filter(f => f.anime?.status === 'completed')
  }
  return favorites.value
})

onMounted(() => {
  fetchFavorites()
})

const fetchFavorites = async () => {
  loading.value = true
  try {
    const response = await api.get('/user/favorites', {
      params: { page: currentPage.value, per_page: perPage }
    })
    favorites.value = response.data.favorites
    total.value = response.data.total
  } catch (error) {
    console.error('Failed to fetch favorites:', error)
    ElMessage.error('获取收藏列表失败')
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

const getStatusType = (status) => {
  const map = {
    'ongoing': 'success',
    'completed': 'primary',
    'upcoming': 'warning'
  }
  return map[status] || 'info'
}

const getStatusText = (status) => {
  const map = {
    'ongoing': '连载中',
    'completed': '已完结',
    'upcoming': '即将上线'
  }
  return map[status] || status
}

const toggleFollow = async (item) => {
  try {
    await api.put(`/user/favorites/${item.anime_id}/follow`, {
      is_following: !item.is_following
    })
    item.is_following = !item.is_following
    if (!item.is_following) {
      item.current_episode = 0
    }
    ElMessage.success(item.is_following ? '已开启追更' : '已取消追更')
  } catch (error) {
    console.error('Failed to toggle follow:', error)
    ElMessage.error('操作失败')
  }
}

const updateEpisode = async (item) => {
  try {
    await api.put(`/user/favorites/${item.anime_id}/follow`, {
      current_episode: item.current_episode
    })
    ElMessage.success(`已更新到第 ${item.current_episode} 集`)
  } catch (error) {
    console.error('Failed to update episode:', error)
    ElMessage.error('更新失败')
  }
}

const removeFavorite = async (item) => {
  try {
    await ElMessageBox.confirm(
      `确定要取消收藏 "${item.anime.title}" 吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/user/favorites/${item.anime_id}`)
    favorites.value = favorites.value.filter(f => f.id !== item.id)
    total.value--
    ElMessage.success('已取消收藏')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to remove favorite:', error)
      ElMessage.error('取消收藏失败')
    }
  }
}
</script>

<style scoped>
.favorites-page {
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

.filter-tabs {
  margin-bottom: 0;
}

.filter-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
}

.content-section {
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  min-height: 400px;
}

.favorites-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.favorite-item {
  display: flex;
  gap: 20px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 12px;
  transition: all 0.3s;
}

.favorite-item:hover {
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

.cover-overlay {
  position: absolute;
  top: 8px;
  right: 8px;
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

.item-categories {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 15px;
}

.item-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: auto;
  flex-wrap: wrap;
}

.progress-section {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: 10px;
  padding-left: 10px;
  border-left: 1px solid #dcdfe6;
}

.progress-label {
  font-size: 13px;
  color: #606266;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 30px;
}

@media (max-width: 768px) {
  .favorite-item {
    flex-direction: column;
  }

  .item-cover {
    width: 100%;
    height: 200px;
  }

  .item-actions {
    flex-direction: column;
    align-items: flex-start;
  }

  .progress-section {
    margin-left: 0;
    padding-left: 0;
    border-left: none;
    margin-top: 10px;
  }
}
</style>
