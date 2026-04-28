<template>
  <div class="browse-page">
    <el-card class="filter-card">
      <el-form :inline="true" :model="filterForm" class="filter-form">
        <el-form-item label="分类">
          <el-select
            v-model="filterForm.category_id"
            placeholder="全部分类"
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="category in categories"
              :key="category.id"
              :label="category.name"
              :value="category.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="状态">
          <el-select
            v-model="filterForm.status"
            placeholder="全部状态"
            clearable
            @change="handleFilterChange"
          >
            <el-option label="连载中" value="ongoing" />
            <el-option label="已完结" value="completed" />
            <el-option label="即将上线" value="upcoming" />
          </el-select>
        </el-form-item>

        <el-form-item label="最低评分">
          <el-slider
            v-model="filterForm.min_rating"
            :min="0"
            :max="10"
            :step="1"
            show-input
            :disabled="filterForm.min_rating === 0 ? false : true"
            @change="handleFilterChange"
          />
        </el-form-item>

        <el-form-item label="排序">
          <el-select v-model="filterForm.sort_by" @change="handleFilterChange">
            <el-option label="评分最高" value="rating_avg" />
            <el-option label="最多观看" value="view_count" />
            <el-option label="最新发布" value="release_date" />
            <el-option label="名称排序" value="title" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-select v-model="filterForm.sort_order" @change="handleFilterChange">
            <el-option label="降序" value="desc" />
            <el-option label="升序" value="asc" />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="resetFilters">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <div class="results-header">
      <h2 class="results-title">
        <template v-if="filterForm.keyword">
          搜索 "{{ filterForm.keyword }}" 的结果
        </template>
        <template v-else-if="selectedCategory">
          {{ selectedCategory.name }} 分类
        </template>
        <template v-else>
          全部动漫
        </template>
      </h2>
      <span class="results-count">共 {{ total }} 部</span>
    </div>

    <div v-loading="loading" class="anime-grid">
      <el-row :gutter="20">
        <el-col
          :xs="12"
          :sm="8"
          :md="6"
          :lg="4"
          v-for="anime in animes"
          :key="anime.id"
        >
          <AnimeCard :anime="anime" @click="goToAnime(anime.id)" />
        </el-col>
      </el-row>
    </div>

    <div class="pagination-wrapper" v-if="total > 0">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="perPage"
        :page-sizes="[20, 40, 60, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>

    <el-empty v-if="!loading && animes.length === 0" description="没有找到相关动漫" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api from '@/utils/api'
import AnimeCard from '@/components/AnimeCard.vue'

const router = useRouter()
const route = useRoute()

const animes = ref([])
const categories = ref([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const perPage = ref(20)

const filterForm = reactive({
  keyword: '',
  category_id: null,
  status: null,
  min_rating: 0,
  sort_by: 'rating_avg',
  sort_order: 'desc'
})

const selectedCategory = computed(() => {
  if (filterForm.category_id) {
    return categories.value.find(c => c.id === filterForm.category_id)
  }
  return null
})

onMounted(async () => {
  await fetchCategories()
  syncFromRoute()
  await fetchAnimes()
})

watch(() => route.query, () => {
  syncFromRoute()
  fetchAnimes()
}, { deep: true })

const syncFromRoute = () => {
  const query = route.query
  
  if (query.keyword) filterForm.keyword = query.keyword
  if (query.category_id) filterForm.category_id = parseInt(query.category_id)
  if (query.status) filterForm.status = query.status
  if (query.min_rating) filterForm.min_rating = parseFloat(query.min_rating)
  if (query.sort_by) filterForm.sort_by = query.sort_by
  if (query.sort_order) filterForm.sort_order = query.sort_order
  if (query.page) currentPage.value = parseInt(query.page)
}

const fetchCategories = async () => {
  try {
    const response = await api.get('/anime/categories')
    categories.value = response.data.categories
  } catch (error) {
    console.error('Failed to fetch categories:', error)
  }
}

const fetchAnimes = async () => {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      per_page: perPage.value,
      sort_by: filterForm.sort_by,
      sort_order: filterForm.sort_order
    }
    
    if (filterForm.keyword) params.keyword = filterForm.keyword
    if (filterForm.category_id) params.category_id = filterForm.category_id
    if (filterForm.status) params.status = filterForm.status
    if (filterForm.min_rating > 0) params.min_rating = filterForm.min_rating
    
    const response = await api.get('/anime', { params })
    animes.value = response.data.animes
    total.value = response.data.total
  } catch (error) {
    console.error('Failed to fetch animes:', error)
    animes.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

const handleFilterChange = () => {
  currentPage.value = 1
  updateRoute()
  fetchAnimes()
}

const handleSizeChange = (size) => {
  perPage.value = size
  currentPage.value = 1
  updateRoute()
  fetchAnimes()
}

const handleCurrentChange = (page) => {
  currentPage.value = page
  updateRoute()
  fetchAnimes()
}

const resetFilters = () => {
  filterForm.keyword = ''
  filterForm.category_id = null
  filterForm.status = null
  filterForm.min_rating = 0
  filterForm.sort_by = 'rating_avg'
  filterForm.sort_order = 'desc'
  currentPage.value = 1
  updateRoute()
  fetchAnimes()
}

const updateRoute = () => {
  const query = {}
  
  if (filterForm.keyword) query.keyword = filterForm.keyword
  if (filterForm.category_id) query.category_id = filterForm.category_id
  if (filterForm.status) query.status = filterForm.status
  if (filterForm.min_rating > 0) query.min_rating = filterForm.min_rating
  if (filterForm.sort_by !== 'rating_avg') query.sort_by = filterForm.sort_by
  if (filterForm.sort_order !== 'desc') query.sort_order = filterForm.sort_order
  if (currentPage.value > 1) query.page = currentPage.value
  
  router.replace({ query })
}

const goToAnime = (id) => {
  router.push(`/anime/${id}`)
}
</script>

<style scoped>
.browse-page {
  min-height: calc(100vh - 120px);
}

.filter-card {
  margin-bottom: 20px;
}

.filter-form {
  flex-wrap: wrap;
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 15px;
}

.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.results-title {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  margin: 0;
}

.results-count {
  color: #909399;
  font-size: 14px;
}

.anime-grid {
  margin: 0 -10px;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 30px;
  padding: 20px 0;
}
</style>
