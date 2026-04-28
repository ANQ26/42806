<template>
  <div class="profile-page">
    <el-row :gutter="20">
      <el-col :xs="24" :sm="8" :md="6">
        <el-card class="profile-card">
          <div class="avatar-section">
            <el-avatar :size="100" :src="userStore.user?.avatar">
              <el-icon :size="50"><User /></el-icon>
            </el-avatar>
            <h2 class="nickname">{{ userStore.user?.nickname || userStore.user?.username }}</h2>
            <p class="username">@{{ userStore.user?.username }}</p>
          </div>

          <el-divider />

          <div class="stats-section">
            <div class="stat-item">
              <span class="stat-value">{{ stats.favorites }}</span>
              <span class="stat-label">收藏</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ stats.ratings }}</span>
              <span class="stat-label">评分</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ stats.history }}</span>
              <span class="stat-label">浏览</span>
            </div>
          </div>

          <el-divider />

          <el-menu
            :default-active="activeMenu"
            class="profile-menu"
            @select="handleMenuSelect"
          >
            <el-menu-item index="info">
              <el-icon><User /></el-icon>
              个人信息
            </el-menu-item>
            <el-menu-item index="password">
              <el-icon><Lock /></el-icon>
              修改密码
            </el-menu-item>
            <el-menu-item index="favorites">
              <el-icon><Heart /></el-icon>
              我的收藏
            </el-menu-item>
            <el-menu-item index="history">
              <el-icon><Clock /></el-icon>
              观看历史
            </el-menu-item>
            <el-menu-item index="ratings">
              <el-icon><Star /></el-icon>
              我的评分
            </el-menu-item>
          </el-menu>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="16" :md="18">
        <el-card v-if="activeMenu === 'info'" class="content-card">
          <template #header>
            <div class="card-header">
              <span>个人信息</span>
            </div>
          </template>

          <el-form
            ref="profileFormRef"
            :model="profileForm"
            :rules="profileRules"
            label-width="100px"
          >
            <el-form-item label="用户名">
              <el-input v-model="userStore.user?.username" disabled />
            </el-form-item>

            <el-form-item label="邮箱">
              <el-input v-model="userStore.user?.email" disabled />
            </el-form-item>

            <el-form-item label="昵称" prop="nickname">
              <el-input v-model="profileForm.nickname" placeholder="请输入昵称" />
            </el-form-item>

            <el-form-item label="头像">
              <el-upload
                class="avatar-uploader"
                action="#"
                :show-file-list="false"
                :auto-upload="false"
                :on-change="handleAvatarChange"
              >
                <el-avatar :size="80" :src="profileForm.avatar">
                  <el-icon :size="30"><Plus /></el-icon>
                </el-avatar>
              </el-upload>
              <div class="upload-tip">点击上传头像（暂只支持本地预览）</div>
            </el-form-item>

            <el-form-item label="个人简介" prop="bio">
              <el-input
                v-model="profileForm.bio"
                type="textarea"
                :rows="4"
                placeholder="介绍一下自己吧..."
                maxlength="200"
                show-word-limit
              />
            </el-form-item>

            <el-form-item>
              <el-button type="primary" :loading="saving" @click="saveProfile">
                保存修改
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <el-card v-if="activeMenu === 'password'" class="content-card">
          <template #header>
            <div class="card-header">
              <span>修改密码</span>
            </div>
          </template>

          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-width="120px"
            style="max-width: 400px"
          >
            <el-form-item label="原密码" prop="oldPassword">
              <el-input
                v-model="passwordForm.oldPassword"
                type="password"
                show-password
                placeholder="请输入原密码"
              />
            </el-form-item>

            <el-form-item label="新密码" prop="newPassword">
              <el-input
                v-model="passwordForm.newPassword"
                type="password"
                show-password
                placeholder="请输入新密码（至少6位）"
              />
            </el-form-item>

            <el-form-item label="确认新密码" prop="confirmPassword">
              <el-input
                v-model="passwordForm.confirmPassword"
                type="password"
                show-password
                placeholder="请再次输入新密码"
              />
            </el-form-item>

            <el-form-item>
              <el-button type="primary" :loading="changingPassword" @click="changePassword">
                修改密码
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import api from '@/utils/api'

const router = useRouter()
const userStore = useUserStore()

const profileFormRef = ref(null)
const passwordFormRef = ref(null)
const saving = ref(false)
const changingPassword = ref(false)

const activeMenu = ref('info')

const stats = reactive({
  favorites: 0,
  ratings: 0,
  history: 0
})

const profileForm = reactive({
  nickname: '',
  avatar: '',
  bio: ''
})

const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const profileRules = {
  nickname: [
    { max: 50, message: '昵称长度不能超过50个字符', trigger: 'blur' }
  ],
  bio: [
    { max: 200, message: '个人简介长度不能超过200个字符', trigger: 'blur' }
  ]
}

const validateConfirmPassword = (rule, value, callback) => {
  if (!value) {
    callback(new Error('请再次输入新密码'))
  } else if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  oldPassword: [
    { required: true, message: '请输入原密码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

watch(() => userStore.user, (newUser) => {
  if (newUser) {
    profileForm.nickname = newUser.nickname || ''
    profileForm.avatar = newUser.avatar || ''
    profileForm.bio = newUser.bio || ''
  }
}, { immediate: true })

onMounted(async () => {
  await fetchStats()
})

const fetchStats = async () => {
  try {
    const [favRes, ratingRes, histRes] = await Promise.all([
      api.get('/user/favorites', { params: { per_page: 1 } }),
      api.get('/user/ratings', { params: { per_page: 1 } }),
      api.get('/user/history', { params: { per_page: 1 } })
    ])
    
    stats.favorites = favRes.data.total || 0
    stats.ratings = ratingRes.data.total || 0
    stats.history = histRes.data.total || 0
  } catch (error) {
    console.error('Failed to fetch stats:', error)
  }
}

const handleMenuSelect = (index) => {
  activeMenu.value = index
  if (index === 'favorites') {
    router.push('/favorites')
  } else if (index === 'history') {
    router.push('/history')
  } else if (index === 'ratings') {
    router.push('/ratings')
  }
}

const handleAvatarChange = (file) => {
  const reader = new FileReader()
  reader.onload = (e) => {
    profileForm.avatar = e.target.result
  }
  reader.readAsDataURL(file.raw)
}

const saveProfile = async () => {
  if (!profileFormRef.value) return

  await profileFormRef.value.validate(async (valid) => {
    if (valid) {
      saving.value = true
      try {
        await userStore.updateProfile({
          nickname: profileForm.nickname,
          bio: profileForm.bio,
          avatar: profileForm.avatar
        })
        ElMessage.success('个人信息更新成功')
      } catch (error) {
        console.error('Failed to update profile:', error)
      } finally {
        saving.value = false
      }
    }
  })
}

const changePassword = async () => {
  if (!passwordFormRef.value) return

  await passwordFormRef.value.validate(async (valid) => {
    if (valid) {
      changingPassword.value = true
      try {
        await userStore.changePassword(passwordForm.oldPassword, passwordForm.newPassword)
        ElMessage.success('密码修改成功')
        passwordForm.oldPassword = ''
        passwordForm.newPassword = ''
        passwordForm.confirmPassword = ''
      } catch (error) {
        console.error('Failed to change password:', error)
      } finally {
        changingPassword.value = false
      }
    }
  })
}
</script>

<style scoped>
.profile-page {
  min-height: calc(100vh - 120px);
}

.profile-card {
  position: sticky;
  top: 80px;
}

.avatar-section {
  text-align: center;
  padding: 20px 0;
}

.nickname {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  margin: 15px 0 5px 0;
}

.username {
  color: #909399;
  font-size: 14px;
  margin: 0;
}

.stats-section {
  display: flex;
  justify-content: space-around;
  text-align: center;
}

.stat-item {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #667eea;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}

.profile-menu {
  border-right: none;
}

.profile-menu :deep(.el-menu-item) {
  border-radius: 8px;
  margin-bottom: 5px;
}

.profile-menu :deep(.el-menu-item.is-active) {
  background-color: #667eea20;
  color: #667eea;
}

.card-header {
  font-size: 18px;
  font-weight: bold;
}

.avatar-uploader {
  display: block;
}

.upload-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 10px;
}
</style>
