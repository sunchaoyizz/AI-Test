<template>
  <div class="profile">
    <h2>个人主页</h2>
    <div class="profile-info">
      <h3>用户信息</h3>
      <div class="info-item">
        <span class="label">用户名:</span>
        <span class="value">{{ username }}</span>
      </div>
      <div class="info-item">
        <span class="label">邮箱:</span>
        <span class="value">{{ email }}</span>
      </div>
      <div class="info-item">
        <span class="label">注册时间:</span>
        <span class="value">{{ registrationDate }}</span>
      </div>
    </div>
    <div class="profile-actions">
      <h3>账户操作</h3>
      <button class="btn" @click="updateProfile">更新个人信息</button>
      <button class="btn btn-danger" @click="deleteAccount">删除账户</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const router = useRouter()
const username = ref('')
const email = ref('')
const registrationDate = ref('')

// 获取用户信息
const fetchUserInfo = async () => {
  try {
    const response = await axios.get('/users/me')
    username.value = response.data.username
    email.value = response.data.email
    registrationDate.value = response.data.created_at
  } catch (error) {
    console.error('获取用户信息失败:', error)
    alert('获取用户信息失败，请重新登录')
    router.push('/login')
  }
}

// 更新个人信息
const updateProfile = () => {
  // 这里可以实现更新个人信息的逻辑
  alert('更新个人信息功能开发中')
}

// 删除账户
const deleteAccount = () => {
  if (confirm('确定要删除账户吗？此操作不可恢复。')) {
    // 这里可以实现删除账户的逻辑
    alert('删除账户功能开发中')
  }
}

// 组件挂载时获取用户信息
onMounted(() => {
  fetchUserInfo()
})
</script>

<style scoped>
.profile {
  max-width: 800px;
  margin: 0 auto;
  padding: 2rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

h2 {
  color: #333;
  margin-bottom: 2rem;
  text-align: center;
}

.profile-info {
  margin-bottom: 2rem;
  padding: 1.5rem;
  background-color: #f9f9f9;
  border-radius: 8px;
}

.profile-info h3 {
  color: #333;
  margin-bottom: 1rem;
}

.info-item {
  display: flex;
  margin-bottom: 1rem;
}

.label {
  width: 100px;
  font-weight: bold;
  color: #666;
}

.value {
  flex: 1;
  color: #333;
}

.profile-actions {
  padding: 1.5rem;
  background-color: #f9f9f9;
  border-radius: 8px;
}

.profile-actions h3 {
  color: #333;
  margin-bottom: 1rem;
}

.btn {
  background-color: #333;
  color: white;
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 4px;
  font-size: 1rem;
  cursor: pointer;
  transition: background-color 0.3s ease;
  margin-right: 1rem;
  margin-bottom: 1rem;
}

.btn:hover {
  background-color: #555;
}

.btn-danger {
  background-color: #dc3545;
}

.btn-danger:hover {
  background-color: #c82333;
}
</style>
