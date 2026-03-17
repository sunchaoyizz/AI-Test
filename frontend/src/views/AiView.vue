<template>
  <div class="ai">
    <h2>AI 工具</h2>
    <div class="ai-tabs">
      <button 
        v-for="tab in tabs" 
        :key="tab.id"
        :class="{ active: activeTab === tab.id }"
        @click="activeTab = tab.id"
      >
        {{ tab.name }}
      </button>
    </div>
    
    <div class="ai-content">
      <!-- 文字生成 -->
      <div v-if="activeTab === 'text'" class="ai-tab-content">
        <h3>文字生成</h3>
        <form @submit.prevent="generateText">
          <div class="form-group">
            <label for="text-prompt">提示词</label>
            <textarea id="text-prompt" v-model="textForm.prompt" rows="4" required></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label for="text-max-tokens">最大 tokens</label>
              <input type="number" id="text-max-tokens" v-model.number="textForm.max_tokens" min="1" max="5000" />
            </div>
            <div class="form-group">
              <label for="text-temperature">温度</label>
              <input type="number" id="text-temperature" v-model.number="textForm.temperature" min="0.1" max="1.0" step="0.1" />
            </div>
          </div>
          <button type="submit" class="btn" :disabled="isLoading">
            {{ isLoading ? '生成中...' : '生成文字' }}
          </button>
        </form>
        <div v-if="textResult" class="result">
          <h4>生成结果</h4>
          <p>{{ textResult.text }}</p>
        </div>
      </div>
      
      <!-- 图片生成 -->
      <div v-if="activeTab === 'image'" class="ai-tab-content image-tab-content">
        <div class="image-layout">
          <section class="image-generator-panel">
            <h3>图片生成</h3>
            <form @submit.prevent="generateImage">
              <div class="form-group">
                <label for="image-prompt">提示词</label>
                <textarea id="image-prompt" v-model="imageForm.prompt" rows="4" required></textarea>
                <small class="form-text">建议长度&lt;=120字符，最长不超过800字符</small>
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label for="image-size">尺寸</label>
                  <select id="image-size" v-model="imageForm.size">
                    <option value="1328x1328">1328x1328 (1:1)</option>
                    <option value="1472x1104">1472x1104 (4:3)</option>
                    <option value="1584x1056">1584x1056 (3:2)</option>
                    <option value="1664x936">1664x936 (16:9)</option>
                    <option value="2016x864">2016x864 (21:9)</option>
                    <option value="2048x2048">2048x2048 (1:1 高清)</option>
                    <option value="2304x1728">2304x1728 (4:3 高清)</option>
                    <option value="2496x1664">2496x1664 (3:2 高清)</option>
                    <option value="2560x1440">2560x1440 (16:9 高清)</option>
                    <option value="3024x1296">3024x1296 (21:9 高清)</option>
                  </select>
                </div>
                <div class="form-group">
                  <label for="image-use-pre-llm">文本扩写</label>
                  <select id="image-use-pre-llm" v-model="imageForm.use_pre_llm">
                    <option value="true">开启</option>
                    <option value="false">关闭</option>
                  </select>
                  <small class="form-text">开启后会对提示词进行扩写优化</small>
                </div>
              </div>
              <div class="form-group">
                <label for="image-seed">随机种子</label>
                <input type="number" id="image-seed" v-model.number="imageForm.seed" min="-1" />
                <small class="form-text">-1 为随机，相同种子会生成相似结果</small>
              </div>
              <button type="submit" class="btn" :disabled="isLoading">
                {{ isLoading ? '生成中...' : '生成图片' }}
              </button>
            </form>
            <div v-if="imageResult" class="result">
              <h4>生成结果</h4>
              <img :src="imageResult.image_url" alt="Generated image" />
            </div>
          </section>

          <aside class="image-history-panel">
            <div class="history-header">
              <h3>我的历史图片</h3>
              <button type="button" class="btn btn-secondary" @click="fetchImageHistory" :disabled="isHistoryLoading">
                {{ isHistoryLoading ? '加载中...' : '刷新' }}
              </button>
            </div>

            <p v-if="historyError" class="history-message error">{{ historyError }}</p>
            <p v-else-if="isHistoryLoading" class="history-message">正在加载历史图片...</p>
            <p v-else-if="!imageHistory.length" class="history-message">你还没有生成过图片，先试试左侧文生图吧。</p>

            <div v-else class="history-list">
              <button
                v-for="item in imageHistory"
                :key="item.request_id"
                type="button"
                class="history-card"
                :class="{ active: selectedHistoryId === item.request_id }"
                @click="selectHistoryImage(item)"
              >
                <img :src="item.image_url" alt="历史生成图片" class="history-thumbnail" />
                <div class="history-card-content">
                  <p class="history-prompt">{{ item.prompt }}</p>
                  <p class="history-time">{{ formatHistoryTime(item.created_at) }}</p>
                </div>
              </button>
            </div>

            <div v-if="selectedHistoryImage" class="history-preview result">
              <h4>历史大图</h4>
              <img :src="selectedHistoryImage.image_url" alt="历史大图" />
              <p class="history-preview-prompt">{{ selectedHistoryImage.prompt }}</p>
            </div>
          </aside>
        </div>
      </div>
      
      <!-- 视频生成 -->
      <div v-if="activeTab === 'video'" class="ai-tab-content">
        <h3>视频生成</h3>
        <form @submit.prevent="generateVideo">
          <div class="form-group">
            <label for="video-prompt">提示词</label>
            <textarea id="video-prompt" v-model="videoForm.prompt" rows="4" required></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label for="video-duration">时长（秒）</label>
              <input type="number" id="video-duration" v-model.number="videoForm.duration" min="5" max="60" />
            </div>
            <div class="form-group">
              <label for="video-resolution">分辨率</label>
              <select id="video-resolution" v-model="videoForm.resolution">
                <option value="720p">720p</option>
                <option value="1080p">1080p</option>
              </select>
            </div>
          </div>
          <button type="submit" class="btn" :disabled="isLoading">
            {{ isLoading ? '生成中...' : '生成视频' }}
          </button>
        </form>
        <div v-if="videoResult" class="result">
          <h4>生成结果</h4>
          <video :src="videoResult.video_url" controls></video>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import axios from 'axios'

const activeTab = ref('text')
const isLoading = ref(false)

const tabs = [
  { id: 'text', name: '文字生成' },
  { id: 'image', name: '图片生成' },
  { id: 'video', name: '视频生成' }
]

const textForm = ref({
  prompt: '',
  max_tokens: 1000,
  temperature: 0.7
})

const textResult = ref(null)

const imageForm = ref({
  prompt: '',
  size: '1328x1328',
  use_pre_llm: 'true',
  seed: -1
})

const imageResult = ref(null)
const imageHistory = ref([])
const isHistoryLoading = ref(false)
const historyError = ref('')
const selectedHistoryImage = ref(null)
const selectedHistoryId = ref(null)

const videoForm = ref({
  prompt: '',
  duration: 10,
  resolution: '720p'
})

const videoResult = ref(null)

const fetchImageHistory = async () => {
  try {
    isHistoryLoading.value = true
    historyError.value = ''
    const response = await axios.get('/ai/image/history')
    imageHistory.value = response.data

    if (imageHistory.value.length > 0) {
      const existingSelected = imageHistory.value.find(item => item.request_id === selectedHistoryId.value)
      const nextSelected = existingSelected || imageHistory.value[0]
      selectedHistoryImage.value = nextSelected
      selectedHistoryId.value = nextSelected.request_id
    } else {
      selectedHistoryImage.value = null
      selectedHistoryId.value = null
    }
  } catch (error) {
    imageHistory.value = []
    selectedHistoryImage.value = null
    selectedHistoryId.value = null
    historyError.value = error.response?.status === 401
      ? '请先登录后查看历史图片。'
      : (error.response?.data?.detail || '加载历史图片失败，请稍后重试。')
  } finally {
    isHistoryLoading.value = false
  }
}

const selectHistoryImage = (item) => {
  selectedHistoryImage.value = item
  selectedHistoryId.value = item.request_id
}

const prependHistoryItem = (item) => {
  imageHistory.value = [item, ...imageHistory.value.filter(history => history.request_id !== item.request_id)]
  selectHistoryImage(item)
}

const formatHistoryTime = (value) => {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const generateText = async () => {
  try {
    isLoading.value = true
    const response = await axios.post('/ai/text/generate', textForm.value)
    textResult.value = response.data
  } catch (error) {
    alert(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    isLoading.value = false
  }
}

const generateImage = async () => {
  try {
    isLoading.value = true
    historyError.value = ''
    const requestData = {
      ...imageForm.value,
      use_pre_llm: imageForm.value.use_pre_llm === 'true',
      seed: parseInt(imageForm.value.seed)
    }
    const response = await axios.post('/ai/image/generate', requestData)
    imageResult.value = response.data
    prependHistoryItem({
      request_id: response.data.request_id,
      prompt: imageForm.value.prompt,
      image_url: response.data.image_url,
      created_at: new Date().toISOString()
    })
  } catch (error) {
    alert(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    isLoading.value = false
  }
}

const generateVideo = async () => {
  try {
    isLoading.value = true
    const response = await axios.post('/ai/video/generate', videoForm.value)
    videoResult.value = response.data
  } catch (error) {
    alert(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    isLoading.value = false
  }
}

watch(activeTab, (newTab) => {
  if (newTab === 'image') {
    fetchImageHistory()
  }
}, { immediate: true })
</script>

<style scoped>
.ai {
  max-width: 1280px;
  margin: 0 auto;
}

h2 {
  color: #333;
  margin-bottom: 2rem;
}

.ai-tabs {
  display: flex;
  margin-bottom: 2rem;
  border-bottom: 1px solid #ddd;
}

.ai-tabs button {
  padding: 0.75rem 1.5rem;
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.3s ease;
}

.ai-tabs button.active {
  border-bottom-color: #333;
  color: #333;
  font-weight: bold;
}

.ai-tab-content {
  padding: 2rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.image-tab-content {
  padding: 1.5rem;
}

.image-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(320px, 0.8fr);
  gap: 1.5rem;
  align-items: start;
}

.image-generator-panel,
.image-history-panel {
  min-width: 0;
}

.image-history-panel {
  padding: 1.25rem;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  background: linear-gradient(180deg, #fafafa 0%, #f5f5f5 100%);
}

h3 {
  color: #333;
  margin-bottom: 1.5rem;
}

.form-group {
  margin-bottom: 1.5rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

label {
  display: block;
  margin-bottom: 0.5rem;
  color: #333;
}

input, textarea, select {
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
}

textarea {
  resize: vertical;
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
}

.btn-secondary {
  background-color: #6b7280;
}

.btn:hover {
  background-color: #555;
}

.btn-secondary:hover {
  background-color: #4b5563;
}

.btn:disabled {
  background-color: #999;
  cursor: not-allowed;
}

.form-text {
  display: block;
  margin-top: 0.25rem;
  font-size: 0.875rem;
  color: #666;
}

.result {
  margin-top: 2rem;
  padding: 1.5rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  background-color: #f9f9f9;
}

.result h4 {
  margin-bottom: 1rem;
  color: #333;
}

.result img {
  max-width: 100%;
  border-radius: 4px;
}

.result video {
  max-width: 100%;
  border-radius: 4px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1rem;
}

.history-header h3 {
  margin-bottom: 0;
}

.history-message {
  margin: 0;
  padding: 1rem;
  border-radius: 10px;
  background-color: #fff;
  color: #4b5563;
}

.history-message.error {
  color: #b42318;
  background-color: #fef3f2;
}

.history-list {
  display: grid;
  gap: 0.875rem;
  max-height: 540px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.history-card {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr);
  gap: 0.875rem;
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 12px;
  background-color: #fff;
  text-align: left;
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.history-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 18px rgba(15, 23, 42, 0.08);
}

.history-card.active {
  border-color: #111827;
  box-shadow: 0 12px 24px rgba(17, 24, 39, 0.12);
}

.history-thumbnail {
  width: 96px;
  height: 96px;
  object-fit: cover;
  border-radius: 10px;
  background-color: #f3f4f6;
}

.history-card-content {
  min-width: 0;
}

.history-prompt {
  margin: 0 0 0.5rem;
  color: #111827;
  font-size: 0.95rem;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.history-time {
  margin: 0;
  color: #6b7280;
  font-size: 0.85rem;
}

.history-preview {
  margin-top: 1rem;
}

.history-preview-prompt {
  margin: 1rem 0 0;
  color: #374151;
  line-height: 1.6;
}

@media (max-width: 960px) {
  .image-layout {
    grid-template-columns: 1fr;
  }

  .history-list {
    max-height: none;
  }
}
</style>
