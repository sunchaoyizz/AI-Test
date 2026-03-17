<template>
  <div class="home">
    <h2>欢迎来到 FastAPI Project</h2>
    <p>这是一个基于 FastAPI 框架开发的现代化 Web 应用，支持以下功能：</p>
    <ul>
      <li>用户管理系统</li>
      <li>支付管理（支付宝和微信支付）</li>
      <li>豆包大模型集成（文字对话、图片生成、视频生成）</li>
      <li>异步任务处理</li>
    </ul>
    <div class="features">
      <div class="feature-card">
        <h3>AI 工具</h3>
        <p>文字生成、图片生成、视频生成</p>
        <router-link to="/ai" class="btn">使用 AI 工具</router-link>
      </div>
      <div class="feature-card">
        <h3>支付管理</h3>
        <p>支付宝、微信支付集成</p>
        <router-link to="/payments" class="btn">支付管理</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
// 首页组件
</script>

<style scoped>
.home {
  max-width: 1200px;
  margin: 0 auto;
}

h2 {
  color: #333;
  margin-bottom: 1rem;
}

ul {
  margin-bottom: 2rem;
}

.features {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 2rem;
  margin-top: 2rem;
}

.feature-card {
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 1.5rem;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  transition: transform 0.3s ease;
}

.feature-card:hover {
  transform: translateY(-5px);
}

.feature-card h3 {
  color: #333;
  margin-bottom: 0.5rem;
}

.feature-card p {
  color: #666;
  margin-bottom: 1rem;
}

.btn {
  display: inline-block;
  background-color: #333;
  color: white;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  text-decoration: none;
  transition: background-color 0.3s ease;
}

.btn:hover {
  background-color: #555;
}
</style>
