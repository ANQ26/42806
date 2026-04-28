<template>
  <div class="anime-card" @click="$emit('click')">
    <div class="card-cover">
      <img :src="anime.cover_image || defaultCover" :alt="anime.title" class="cover-image" />
      <div class="cover-overlay">
        <span class="rating-badge" v-if="anime.rating_avg > 0">
          <el-icon><Star /></el-icon>
          {{ anime.rating_avg }}
        </span>
        <span class="status-badge" :class="anime.status">
          {{ statusText }}
        </span>
      </div>
      <div class="favorite-badge" v-if="anime.is_favorited">
        <el-icon color="#ff6b6b"><HeartFilled /></el-icon>
      </div>
    </div>
    <div class="card-info">
      <h3 class="anime-title" :title="anime.title">{{ anime.title }}</h3>
      <p class="anime-original-title" v-if="anime.original_title" :title="anime.original_title">
        {{ anime.original_title }}
      </p>
      <div class="anime-meta">
        <span class="meta-item" v-if="anime.episodes">
          <el-icon><VideoCamera /></el-icon>
          {{ anime.episodes }} 集
        </span>
        <span class="meta-item" v-if="anime.studio">
          <el-icon><OfficeBuilding /></el-icon>
          {{ anime.studio }}
        </span>
      </div>
      <div class="categories" v-if="anime.categories && anime.categories.length > 0">
        <el-tag size="small" v-for="cat in anime.categories.slice(0, 3)" :key="cat.id" class="category-tag">
          {{ cat.name }}
        </el-tag>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  anime: {
    type: Object,
    required: true
  }
})

defineEmits(['click'])

const defaultCover = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjQwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZTJlOGYwIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzkwOTM5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuWbvueJh+WKoOi9veWksei0pTwvdGV4dD48L3N2Zz4='

const statusText = computed(() => {
  const statusMap = {
    'ongoing': '连载中',
    'completed': '已完结',
    'upcoming': '即将上线'
  }
  return statusMap[props.anime.status] || props.anime.status
})
</script>

<style scoped>
.anime-card {
  background: white;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  cursor: pointer;
  transition: all 0.3s ease;
  margin-bottom: 20px;
}

.anime-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}

.card-cover {
  position: relative;
  width: 100%;
  padding-top: 140%;
  overflow: hidden;
}

.cover-image {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  padding: 10px;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  background: linear-gradient(to bottom, rgba(0,0,0,0.5), transparent);
}

.rating-badge {
  display: flex;
  align-items: center;
  gap: 4px;
  background: rgba(255, 215, 0, 0.9);
  color: #333;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
}

.status-badge {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
}

.status-badge.ongoing {
  background: rgba(76, 175, 80, 0.9);
  color: white;
}

.status-badge.completed {
  background: rgba(33, 150, 243, 0.9);
  color: white;
}

.status-badge.upcoming {
  background: rgba(156, 39, 176, 0.9);
  color: white;
}

.favorite-badge {
  position: absolute;
  bottom: 10px;
  right: 10px;
  background: rgba(255, 255, 255, 0.9);
  padding: 6px;
  border-radius: 50%;
}

.card-info {
  padding: 15px;
}

.anime-title {
  font-size: 14px;
  font-weight: bold;
  color: #303133;
  margin: 0 0 5px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.anime-original-title {
  font-size: 12px;
  color: #909399;
  margin: 0 0 10px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.anime-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 10px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #606266;
}

.categories {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.category-tag {
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
