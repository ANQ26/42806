<template>
  <div class="home-page">
    <div class="hero-section">
      <div class="hero-content">
        <h1 class="hero-title">发现属于你的动漫世界</h1>
        <p class="hero-subtitle">基于协同过滤算法，为你智能推荐精彩番剧</p>
        <div class="hero-actions">
          <el-button type="primary" size="large" @click="goToRecommendation" v-if="userStore.isLoggedIn">
            <el-icon><Star /></el-icon>
            查看个性化推荐
          </el-button>
          <el-button size="large" @click="goToBrowse">
            <el-icon><Grid /></el-icon>
            浏览全部动漫
          </el-button>
        </div>
      </div>
    </div>

    <div class="section trending-section">
      <div class="section-header">
        <h2 class="section-title">
          <el-icon><TrendCharts /></el-icon>
          热门趋势
        </h2>
        <router-link to="/browse" class="view-all">查看全部</router-link>
      </div>
      <el-row :gutter="20">
        <el-col :xs="12" :sm="8" :md="6" :lg="4" v-for="anime in trendingAnimes" :key="anime.id">
          <AnimeCard :anime="anime" @click="goToAnime(anime.id)" />
        </el-col>
      </el-row>
    </div>

    <div class="section top-rated-section">
      <div class="section-header">
        <h2 class="section-title">
          <el-icon><Trophy /></el-icon>
          高分佳作
        </h2>
        <router-link to="/browse?sort_by=rating_avg" class="view-all">查看全部</router-link>
      </div>
      <el-row :gutter="20">
        <el-col :xs="12" :sm="8" :md="6" :lg="4" v-for="anime in topRatedAnimes" :key="anime.id">
          <AnimeCard :anime="anime" @click="goToAnime(anime.id)" />
        </el-col>
      </el-row>
    </div>

    <div class="section categories-section">
      <div class="section-header">
        <h2 class="section-title">
          <el-icon><Collection /></el-icon>
          分类浏览
        </h2>
      </div>
      <div class="category-grid">
        <div
          class="category-item"
          v-for="category in categories"
          :key="category.id"
          @click="goToCategory(category.id)"
        >
          <span class="category-name">{{ category.name }}</span>
          <span class="category-desc" v-if="category.description">{{ category.description }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import api from '@/utils/api'
import AnimeCard from '@/components/AnimeCard.vue'

const router = useRouter()
const userStore = useUserStore()

const trendingAnimes = ref([])
const topRatedAnimes = ref([])
const categories = ref([])

onMounted(async () => {
  await Promise.all([
    fetchTrending(),
    fetchTopRated(),
    fetchCategories()
  ])
})

const fetchTrending = async () => {
  try {
    const response = await api.get('/recommendation/trending', { params: { n: 8 } })
    trendingAnimes.value = response.data.trending
  } catch (error) {
    console.error('Failed to fetch trending:', error)
    const popularResponse = await api.get('/anime/popular', { params: { limit: 8 } })
    trendingAnimes.value = popularResponse.data.animes
  }
}

const fetchTopRated = async () => {
  try {
    const response = await api.get('/anime/top-rated', { params: { limit: 8 } })
    topRatedAnimes.value = response.data.animes
  } catch (error) {
    console.error('Failed to fetch top rated:', error)
  }
}

const fetchCategories = async () => {
  try {
    const response = await api.get('/anime/categories')
    categories.value = response.data.categories
  } catch (error) {
    console.error('Failed to fetch categories:', error)
  }
}

const goToRecommendation = () => {
  router.push('/recommendation')
}

const goToBrowse = () => {
  router.push('/browse')
}

const goToAnime = (id) => {
  router.push(`/anime/${id}`)
}

const goToCategory = (categoryId) => {
  router.push(`/browse?category_id=${categoryId}`)
}
</script>

<style scoped>
.home-page {
  margin: -20px;
}

.hero-section {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 80px 20px;
  text-align: center;
  color: white;
}

.hero-title {
  font-size: 48px;
  font-weight: bold;
  margin-bottom: 20px;
}

.hero-subtitle {
  font-size: 20px;
  opacity: 0.9;
  margin-bottom: 40px;
}

.hero-actions {
  display: flex;
  gap: 20px;
  justify-content: center;
}

.section {
  padding: 40px 20px;
  max-width: 1400px;
  margin: 0 auto;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

.view-all {
  color: #667eea;
  text-decoration: none;
  font-size: 14px;
}

.view-all:hover {
  text-decoration: underline;
}

.categories-section {
  background-color: #fff;
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 15px;
}

.category-item {
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
}

.category-item:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.1);
  background: linear-gradient(135deg, #667eea20 0%, #764ba220 100%);
}

.category-name {
  display: block;
  font-size: 16px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.category-desc {
  display: block;
  font-size: 12px;
  color: #909399;
}
</style>
