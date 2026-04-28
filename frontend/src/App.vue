<template>
  <div class="app-container">
    <el-container>
      <el-header v-if="!isLoginPage">
        <div class="header-content">
          <router-link to="/" class="logo">
            <el-icon :size="32"><VideoPlay /></el-icon>
            <span class="logo-text">动漫推荐系统</span>
          </router-link>
          
          <div class="search-bar">
            <el-input
              v-model="searchKeyword"
              placeholder="搜索动漫..."
              clearable
              @keyup.enter="handleSearch"
              style="width: 400px"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </div>
          
          <div class="header-right">
            <router-link to="/recommendation" class="nav-link">
              <el-icon><Star /></el-icon>
              <span>为你推荐</span>
            </router-link>
            <router-link to="/browse" class="nav-link">
              <el-icon><Grid /></el-icon>
              <span>浏览</span>
            </router-link>
            <template v-if="userStore.isLoggedIn">
              <el-dropdown @command="handleCommand">
                <span class="user-info">
                  <el-avatar :size="32" :src="userStore.user?.avatar">
                    <el-icon><User /></el-icon>
                  </el-avatar>
                  <span class="username">{{ userStore.user?.nickname || userStore.user?.username }}</span>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="profile">
                      <el-icon><User /></el-icon>
                      个人中心
                    </el-dropdown-item>
                    <el-dropdown-item command="favorites">
                      <el-icon><Heart /></el-icon>
                      我的收藏
                    </el-dropdown-item>
                    <el-dropdown-item command="history">
                      <el-icon><Clock /></el-icon>
                      观看历史
                    </el-dropdown-item>
                    <el-dropdown-item command="ratings">
                      <el-icon><Star /></el-icon>
                      我的评分
                    </el-dropdown-item>
                    <el-dropdown-item divided command="logout">
                      <el-icon><SwitchButton /></el-icon>
                      退出登录
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </template>
            <template v-else>
              <router-link to="/login" class="nav-link">登录</router-link>
              <router-link to="/register" class="nav-link register-btn">注册</router-link>
            </template>
          </div>
        </div>
      </el-header>
      
      <el-main class="main-content">
        <router-view />
      </el-main>
      
      <el-footer v-if="!isLoginPage" class="app-footer">
        <p>© 2024 动漫推荐系统 - 基于协同过滤算法</p>
      </el-footer>
    </el-container>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const searchKeyword = ref('')

const isLoginPage = computed(() => {
  return route.path === '/login' || route.path === '/register'
})

watch(() => route.path, () => {
  if (!isLoginPage.value && userStore.isLoggedIn) {
    userStore.fetchUser()
  }
})

const handleSearch = () => {
  if (searchKeyword.value.trim()) {
    router.push(`/browse?keyword=${encodeURIComponent(searchKeyword.value.trim())}`)
  }
}

const handleCommand = (command) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'favorites':
      router.push('/favorites')
      break
    case 'history':
      router.push('/history')
      break
    case 'ratings':
      router.push('/ratings')
      break
    case 'logout':
      userStore.logout()
      router.push('/')
      break
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background-color: #f5f7fa;
}

.app-container {
  min-height: 100vh;
}

.el-container {
  min-height: 100vh;
}

.el-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  position: sticky;
  top: 0;
  z-index: 100;
  padding: 0;
}

.header-content {
  max-width: 1400px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}

.logo {
  display: flex;
  align-items: center;
  color: white;
  text-decoration: none;
  font-size: 20px;
  font-weight: bold;
}

.logo-text {
  margin-left: 10px;
}

.search-bar {
  flex: 1;
  display: flex;
  justify-content: center;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.nav-link {
  color: white;
  text-decoration: none;
  display: flex;
  align-items: center;
  gap: 5px;
  transition: opacity 0.3s;
}

.nav-link:hover {
  opacity: 0.8;
}

.register-btn {
  background: rgba(255, 255, 255, 0.2);
  padding: 8px 16px;
  border-radius: 20px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  color: white;
  cursor: pointer;
}

.username {
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.main-content {
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
  padding: 20px;
  background-color: #f5f7fa;
}

.app-footer {
  background-color: #303133;
  color: #909399;
  text-align: center;
  padding: 20px;
}
</style>
