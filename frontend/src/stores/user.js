import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/utils/api'

export const useUserStore = defineStore('user', () => {
  const user = ref(null)
  const isLoggedIn = ref(false)

  const setUser = (userData) => {
    user.value = userData
    isLoggedIn.value = true
    localStorage.setItem('user', JSON.stringify(userData))
  }

  const clearUser = () => {
    user.value = null
    isLoggedIn.value = false
    localStorage.removeItem('user')
  }

  const initFromStorage = () => {
    const stored = localStorage.getItem('user')
    if (stored) {
      try {
        user.value = JSON.parse(stored)
        isLoggedIn.value = true
      } catch {
        clearUser()
      }
    }
  }

  const fetchUser = async () => {
    try {
      const response = await api.get('/auth/me')
      if (response.data.user) {
        setUser(response.data.user)
      }
    } catch (error) {
      if (error.response?.status === 401) {
        clearUser()
      }
    }
  }

  const login = async (username, password, remember = false) => {
    const response = await api.post('/auth/login', {
      username,
      password,
      remember
    })
    if (response.data.user) {
      setUser(response.data.user)
    }
    return response.data
  }

  const register = async (userData) => {
    const response = await api.post('/auth/register', userData)
    return response.data
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout')
    } catch (error) {
      console.error('Logout error:', error)
    }
    clearUser()
  }

  const updateProfile = async (profileData) => {
    const response = await api.put('/user/profile', profileData)
    if (response.data.user) {
      setUser(response.data.user)
    }
    return response.data
  }

  const changePassword = async (oldPassword, newPassword) => {
    const response = await api.put('/user/password', {
      old_password: oldPassword,
      new_password: newPassword
    })
    return response.data
  }

  return {
    user,
    isLoggedIn,
    setUser,
    clearUser,
    initFromStorage,
    fetchUser,
    login,
    register,
    logout,
    updateProfile,
    changePassword
  }
})
