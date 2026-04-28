<template>
  <div class="recommendation-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><MagicStick /></el-icon>
        为你推荐
      </h1>
      <p class="page-subtitle">基于协同过滤算法，根据你的兴趣偏好智能推荐</p>
    </div>

    <div class="tabs-section">
      <el-tabs v-model="activeTab" class="recommendation-tabs">
        <el-tab-pane label="综合推荐" name="combined">
          <template #label>
            <el-icon><MagicStick /></el-icon>
            综合推荐
          </template>
        </el-tab-pane>
        <el-tab-pane label="基于用户" name="user_based">
          <template #label>
            <el-icon><User /></el-icon>
            用户协同
          </template>
        </el-tab-pane>
        <el-tab-pane label="基于物品" name="item_based">
          <template #label>
            <el-icon><Collection /></el-icon>
            物品协同
          </template>
        </el-tab-pane>
        <el-tab-pane label="兴趣分类" name="category">
          <template #label>
            <el-icon><Grid /></el-icon>
            兴趣分类
          </template>
        </el-tab-pane>
      </el-tabs>
    </div>

    <div class="recommendation-content">
      <div v-loading="loading" class="recommendation-loading">
        <template v-if="!loading && recommendations.length === 0">
          <el-empty description="暂无推荐数据，快去给一些动漫评分吧！">
            <template #description>
              <p>暂无推荐数据</p>
              <p style="font-size: 12px; color: #909399; margin-top: 10px;">
                系统需要你的评分数据来生成个性化推荐
              </p>
            </template>
            <el-button type="primary" @click="goToBrowse">去浏览动漫</el-button>
          </el-empty>
        </template>

        <div v-else>
          <div class="recommendation-info" v-if="activeTab === 'combined'">
            <el-alert type="info" :closable="false">
              <template #title>
                <div class="alert-title">
                  <el-icon><InfoFilled /></el-icon>
                  综合推荐说明
                </div>
              </template>
              <p>综合推荐融合了以下多种推荐策略：</p>
              <ul>
                <li><strong>基于用户的协同过滤</strong>：找到兴趣相似的用户，推荐他们喜欢的动漫</li>
                <li><strong>基于物品的协同过滤</strong>：根据你喜欢的动漫，推荐相似的动漫</li>
                <li><strong>行为分析</strong>：结合你的收藏、历史记录等行为数据</li>
              </ul>
            </el-alert>
          </div>

          <div class="recommendation-info" v-else-if="activeTab === 'user_based'">
            <el-alert type="success" :closable="false">
              <template #title>
                <div class="alert-title">
                  <el-icon><UserFilled /></el-icon>
                  基于用户的协同过滤
                </div>
              </template>
              <p>算法原理：</p>
              <ol>
                <li>计算用户之间的余弦相似度，找到与你兴趣相似的用户群体</li>
                <li>分析这些相似用户的评分和收藏行为</li>
                <li>预测你可能喜欢的动漫，并生成推荐列表</li>
              </ol>
            </el-alert>
          </div>

          <div class="recommendation-info" v-else-if="activeTab === 'item_based'">
            <el-alert type="warning" :closable="false">
              <template #title>
                <div class="alert-title">
                  <el-icon><Collection /></el-icon>
                  基于物品的协同过滤
                </div>
              </template>
              <p>算法原理：</p>
              <ol>
                <li>计算动漫之间的相似度（基于用户评分模式）</li>
                <li>找到与你喜欢的动漫相似的其他动漫</li>
                <li>预测你对这些动漫的评分，推荐高分作品</li>
              </ol>
            </el-alert>
          </div>

          <div class="recommendation-info" v-else-if="activeTab === 'category'">
            <el-alert type="error" :closable="false">
              <template #title>
                <div class="alert-title">
                  <el-icon><Grid /></el-icon>
                  兴趣分类推荐
                </div>
              </template>
              <p>基于你的行为数据分析出的兴趣分类：</p>
              <ul>
                <li><strong>收藏偏好</strong>：你收藏的动漫所属分类权重加倍</li>
                <li><strong>历史浏览</strong>：你观看过的动漫分类</li>
                <li><strong>高分评价</strong>：你给出高分的动漫分类</li>
              </ul>
            </el-alert>
          </div>

          <el-row :gutter="20" class="anime-grid">
            <el-col
              :xs="12"
              :sm="8"
              :md="6"
              :lg="4"
              v-for="(anime, index) in recommendations"
              :key="anime.id"
            >
              <div class="ranked-card">
                <div class="rank-badge" :class="{ top: index < 3 }">
                  {{ index + 1 }}
                </div>
                <AnimeCard :anime="anime" @click="goToAnime(anime.id)" />
                <div class="score-badge" v-if="anime.predicted_score">
                  <el-icon><Star /></el-icon>
                  预测评分: {{ anime.predicted_score }}
                </div>
                <div class="score-badge" v-else-if="anime.score">
                  <el-icon><Star /></el-icon>
                  推荐指数: {{ anime.score }}
                </div>
                <div class="tag-badge" v-if="anime.recommendation_type">
                  <el-tag :type="getTagType(anime.recommendation_type)" size="small">
                    {{ getTagLabel(anime.recommendation_type) }}
                  </el-tag>
                </div>
              </div>
            </el-col>
          </el-row>
        </div>
      </div>
    </div>

    <div class="action-section">
      <el-button type="primary" size="large" :loading="refreshing" @click="refreshRecommendations">
        <el-icon><Refresh /></el-icon>
        刷新推荐模型
      </el-button>
      <span class="action-tip">点击刷新可重新计算相似度矩阵</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/utils/api'
import AnimeCard from '@/components/AnimeCard.vue'

const router = useRouter()

const activeTab = ref('combined')
const loading = ref(false)
const refreshing = ref(false)
const recommendations = ref([])

watch(activeTab, () => {
  fetchRecommendations()
})

onMounted(() => {
  fetchRecommendations()
})

const fetchRecommendations = async () => {
  loading.value = true
  recommendations.value = []

  try {
    let endpoint = ''
    switch (activeTab.value) {
      case 'combined':
        endpoint = '/recommendation/for-you'
        break
      case 'user_based':
        endpoint = '/recommendation/user-based'
        break
      case 'item_based':
        endpoint = '/recommendation/item-based'
        break
      case 'category':
        endpoint = '/recommendation/category-based'
        break
    }

    const response = await api.get(endpoint, { params: { n: 20 } })
    
    if (activeTab.value === 'combined') {
      recommendations.value = response.data.for_you || []
    } else {
      recommendations.value = response.data.recommendations || []
    }
  } catch (error) {
    console.error('Failed to fetch recommendations:', error)
    ElMessage.error('获取推荐数据失败')
  } finally {
    loading.value = false
  }
}

const refreshRecommendations = async () => {
  refreshing.value = true
  try {
    const response = await api.post('/recommendation/refresh')
    ElMessage.success(`推荐模型已刷新，共 ${response.data.user_count} 位用户，${response.data.anime_count} 部动漫`)
    await fetchRecommendations()
  } catch (error) {
    console.error('Failed to refresh recommendations:', error)
    ElMessage.error('刷新失败')
  } finally {
    refreshing.value = false
  }
}

const goToAnime = (id) => {
  router.push(`/anime/${id}`)
}

const goToBrowse = () => {
  router.push('/browse')
}

const getTagType = (type) => {
  const map = {
    'personalized': 'primary',
    'category_based': 'success',
    'trending': 'warning'
  }
  return map[type] || 'info'
}

const getTagLabel = (type) => {
  const map = {
    'personalized': '个性化',
    'category_based': '兴趣分类',
    'trending': '热门趋势'
  }
  return map[type] || type
}
</script>

<style scoped>
.recommendation-page {
  min-height: calc(100vh - 120px);
}

.page-header {
  text-align: center;
  margin-bottom: 30px;
}

.page-title {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
  font-size: 32px;
  font-weight: bold;
  color: #303133;
  margin: 0 0 10px 0;
}

.page-subtitle {
  color: #909399;
  font-size: 16px;
  margin: 0;
}

.tabs-section {
  margin-bottom: 30px;
}

.recommendation-tabs {
  background: white;
  border-radius: 12px;
  padding: 0 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.recommendation-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
}

.recommendation-tabs :deep(.el-tabs__nav-wrap::after) {
  display: none;
}

.recommendation-content {
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.recommendation-info {
  margin-bottom: 30px;
}

.alert-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: bold;
}

.alert-title + p {
  margin-top: 10px;
}

.anime-grid {
  margin: 0 -10px;
}

.ranked-card {
  position: relative;
  margin-bottom: 20px;
}

.rank-badge {
  position: absolute;
  top: -5px;
  left: -5px;
  z-index: 10;
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  font-size: 16px;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.rank-badge.top {
  width: 44px;
  height: 44px;
  font-size: 20px;
}

.rank-badge.top:nth-child(1) {
  background: linear-gradient(135deg, #ffd700 0%, #ffb347 100%);
}

.score-badge {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  background: linear-gradient(135deg, #ffd700 0%, #ffb347 100%);
  color: #333;
  padding: 8px 12px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: bold;
  margin-top: 10px;
  text-align: center;
}

.tag-badge {
  text-align: center;
  margin-top: 10px;
}

.action-section {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-top: 30px;
  padding: 20px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.action-tip {
  color: #909399;
  font-size: 14px;
}
</style>
