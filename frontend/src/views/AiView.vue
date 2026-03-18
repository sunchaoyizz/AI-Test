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
          <button type="submit" class="btn" :disabled="isTextLoading">
            {{ isTextLoading ? '生成中...' : '生成文字' }}
          </button>
        </form>
        <div v-if="textResult" class="result">
          <h4>生成结果</h4>
          <p>{{ textResult.text }}</p>
        </div>
      </div>

      <div v-if="activeTab === 'image'" class="ai-tab-content image-tab-content">
        <div class="media-layout">
          <section class="media-generator-panel">
            <h3>图片生成</h3>
            <form @submit.prevent="generateImage">
              <div class="form-group">
                <label for="image-prompt">提示词</label>
                <textarea id="image-prompt" v-model="imageForm.prompt" rows="4" required></textarea>
                <small class="form-text">建议长度 &lt;= 120 字，最长不超过 800 字</small>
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
              <button type="submit" class="btn" :disabled="isImageBusy">
                {{ isImageBusy ? '生成中...' : '生成图片' }}
              </button>
            </form>
            <div v-if="imageResult" class="result">
              <h4>{{ imageResult.status === 'completed' ? '生成结果' : '任务状态' }}</h4>
              <p class="task-status" :class="imageResult.status">{{ imageResult.message }}</p>
              <p v-if="imageResult.request_id" class="task-meta">任务编号：{{ imageResult.request_id }}</p>
              <img v-if="imageResult.image_url" :src="imageResult.image_url" alt="Generated image" />
            </div>
          </section>

          <aside class="media-history-panel">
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
              <div
                v-for="item in imageHistory"
                :key="item.request_id"
                class="history-card"
                :class="{ active: selectedHistoryId === item.request_id }"
              >
                <button type="button" class="history-card-main" @click="selectHistoryImage(item)">
                  <img :src="item.image_url" alt="History image" class="history-thumbnail" />
                  <div class="history-card-content">
                    <p class="history-prompt">{{ item.prompt }}</p>
                    <p class="history-time">{{ formatHistoryTime(item.created_at) }}</p>
                  </div>
                </button>
                <button
                  type="button"
                  class="history-delete-btn"
                  :disabled="deletingHistoryIds.includes(item.request_id)"
                  @click="deleteHistoryImage(item)"
                >
                  {{ deletingHistoryIds.includes(item.request_id) ? '删除中...' : '删除' }}
                </button>
              </div>
            </div>

            <div v-if="selectedHistoryImage" class="history-preview result">
              <h4>历史大图</h4>
              <img :src="selectedHistoryImage.image_url" alt="历史大图" />
              <p class="history-preview-prompt">{{ selectedHistoryImage.prompt }}</p>
            </div>
          </aside>
        </div>
      </div>

      <div v-if="activeTab === 'video'" class="ai-tab-content image-tab-content">
        <div class="media-layout">
          <section class="media-generator-panel">
            <h3>视频生成</h3>
            <form @submit.prevent="generateVideo">
              <div class="form-group">
                <label for="video-mode">生成方式</label>
                <select id="video-mode" v-model="videoForm.input_mode">
                  <option v-for="option in videoModeOptions" :key="option.value" :value="option.value">
                    {{ option.label }}
                  </option>
                </select>
              </div>

              <div class="form-group">
                <label for="video-prompt">提示词</label>
                <textarea id="video-prompt" v-model="videoForm.prompt" rows="4" placeholder="输入视频提示词；文生视频建议必填，图生视频可作为补充描述"></textarea>
                <small class="form-text">提示词建议 400 字以内，最大 800 字。</small>
              </div>

              <div v-if="videoForm.input_mode === 'image_url'" class="form-group">
                <label for="video-image-url">首帧图片 URL</label>
                <input id="video-image-url" v-model="videoForm.image_url" type="url" placeholder="https://example.com/your-image.png" />
                <small class="form-text">仅支持 1 张图片，适用于图生视频场景。</small>
              </div>

              <div v-if="videoForm.input_mode === 'image_upload'" class="form-group">
                <label for="video-image-file">上传首帧图片</label>
                <input id="video-image-file" type="file" accept="image/png,image/jpeg" @change="handleVideoFileChange" />
                <small class="form-text">仅支持 JPEG / PNG，且仅上传 1 张图片。</small>
                <small v-if="videoUploadName" class="form-text">已选择：{{ videoUploadName }}</small>
              </div>

              <div class="form-row">
                <div class="form-group">
                  <label for="video-frames">视频时长</label>
                  <select id="video-frames" v-model.number="videoForm.frames">
                    <option v-for="option in videoFrameOptions" :key="option.value" :value="option.value">
                      {{ option.label }}
                    </option>
                  </select>
                  <small class="form-text">按 2025-12-01 官方文档，这个接口当前只列出 121 / 241 帧可选。</small>
                </div>
                <div class="form-group">
                  <label for="video-aspect-ratio">画面比例</label>
                  <select id="video-aspect-ratio" v-model="videoForm.aspect_ratio">
                    <option v-for="option in videoAspectRatioOptions" :key="option.value" :value="option.value">
                      {{ option.label }}
                    </option>
                  </select>
                  <small class="form-text">图生视频时，接口会尽量贴近首帧图片比例生成。</small>
                </div>
              </div>

              <div class="form-group">
                <label for="video-seed">随机种子</label>
                <input id="video-seed" v-model.number="videoForm.seed" type="number" min="-1" />
                <small class="form-text">-1 为随机；相同正整数种子在其余参数一致时，结果更接近。</small>
              </div>

              <button type="submit" class="btn" :disabled="isVideoBusy">
                {{ isVideoBusy ? '生成中...' : '生成视频' }}
              </button>
            </form>

            <div v-if="videoResult || currentVideoObjectUrl || currentVideoError" class="result">
              <h4>{{ videoResult?.status === 'completed' ? '生成结果' : '任务状态' }}</h4>
              <p v-if="videoResult" class="task-status" :class="videoResult.status">{{ videoResult.message }}</p>
              <p v-if="videoResult?.request_id" class="task-meta">任务编号：{{ videoResult.request_id }}</p>
              <p v-if="isCurrentVideoLoading" class="history-message">正在加载视频预览...</p>
              <p v-else-if="currentVideoError" class="history-message error">{{ currentVideoError }}</p>
              <video v-else-if="currentVideoObjectUrl" :src="currentVideoObjectUrl" controls></video>
            </div>
          </section>

          <aside class="media-history-panel">
            <div class="history-header">
              <h3>我的历史视频</h3>
              <button type="button" class="btn btn-secondary" @click="fetchVideoHistory" :disabled="isVideoHistoryLoading">
                {{ isVideoHistoryLoading ? '加载中...' : '刷新' }}
              </button>
            </div>

            <p v-if="videoHistoryError" class="history-message error">{{ videoHistoryError }}</p>
            <p v-else-if="isVideoHistoryLoading" class="history-message">正在加载历史视频...</p>
            <p v-else-if="!videoHistory.length" class="history-message">你还没有生成过视频，先试试左侧生视频吧。</p>

            <div v-else class="history-list">
              <div
                v-for="item in videoHistory"
                :key="item.request_id"
                class="history-card"
                :class="{ active: selectedVideoHistoryId === item.request_id }"
              >
                <button
                  type="button"
                  class="video-history-card"
                  @click="selectVideoHistory(item)"
                >
                  <div class="history-card-content">
                    <p class="history-prompt">{{ item.prompt }}</p>
                    <p class="history-time">{{ formatHistoryTime(item.created_at) }}</p>
                  </div>
                </button>
                <button
                  type="button"
                  class="history-delete-btn"
                  :disabled="deletingVideoHistoryIds.includes(item.request_id)"
                  @click="deleteVideoHistory(item)"
                >
                  {{ deletingVideoHistoryIds.includes(item.request_id) ? '???...' : '??' }}
                </button>
              </div>
            </div>

            <div v-if="selectedVideoHistory" class="history-preview result">
              <h4>历史视频预览</h4>
              <p v-if="isSelectedVideoLoading" class="history-message">正在加载历史视频...</p>
              <p v-else-if="selectedVideoError" class="history-message error">{{ selectedVideoError }}</p>
              <video v-else-if="selectedVideoObjectUrl" :src="selectedVideoObjectUrl" controls></video>
              <p class="history-preview-prompt">{{ selectedVideoHistory.prompt }}</p>
            </div>
          </aside>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import axios from 'axios'

const POLL_INTERVAL_MS = 3000

const activeTab = ref('text')
const isTextLoading = ref(false)
const isImageSubmitting = ref(false)
const isVideoSubmitting = ref(false)

let imagePollTimer = null
let videoPollTimer = null

const tabs = [
  { id: 'text', name: '文字生成' },
  { id: 'image', name: '图片生成' },
  { id: 'video', name: '视频生成' }
]

const videoModeOptions = [
  { value: 'text', label: '文生视频' },
  { value: 'image_url', label: '图生视频（图片 URL）' },
  { value: 'image_upload', label: '图生视频（上传图片）' }
]

const videoFrameOptions = [
  { value: 121, label: '121 帧（约 5 秒）' },
  { value: 241, label: '241 帧（约 10 秒）' }
]

const videoAspectRatioOptions = [
  { value: '16:9', label: '16:9（1920 × 1088）' },
  { value: '4:3', label: '4:3（1664 × 1248）' },
  { value: '1:1', label: '1:1（1440 × 1440）' },
  { value: '3:4', label: '3:4（1248 × 1664）' },
  { value: '9:16', label: '9:16（1088 × 1920）' },
  { value: '21:9', label: '21:9（2176 × 928）' }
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
const deletingHistoryIds = ref([])
const deletingVideoHistoryIds = ref([])

const videoForm = ref({
  input_mode: 'text',
  prompt: '',
  image_url: '',
  image_base64: '',
  seed: -1,
  frames: 121,
  aspect_ratio: '16:9'
})
const videoResult = ref(null)
const videoUploadName = ref('')
const videoHistory = ref([])
const isVideoHistoryLoading = ref(false)
const videoHistoryError = ref('')
const selectedVideoHistory = ref(null)
const selectedVideoHistoryId = ref(null)
const currentVideoObjectUrl = ref('')
const currentVideoError = ref('')
const isCurrentVideoLoading = ref(false)
const selectedVideoObjectUrl = ref('')
const selectedVideoError = ref('')
const isSelectedVideoLoading = ref(false)

const isTaskRunning = (task) => ['pending', 'processing'].includes(task?.status)
const isImageBusy = computed(() => isImageSubmitting.value || isTaskRunning(imageResult.value))
const isVideoBusy = computed(() => isVideoSubmitting.value || isTaskRunning(videoResult.value))

const clearImagePolling = () => {
  if (imagePollTimer) {
    window.clearTimeout(imagePollTimer)
    imagePollTimer = null
  }
}

const clearVideoPolling = () => {
  if (videoPollTimer) {
    window.clearTimeout(videoPollTimer)
    videoPollTimer = null
  }
}

const scheduleImagePolling = (requestId, delay = POLL_INTERVAL_MS) => {
  clearImagePolling()
  imagePollTimer = window.setTimeout(() => {
    pollImageStatus(requestId)
  }, delay)
}

const scheduleVideoPolling = (requestId, delay = POLL_INTERVAL_MS) => {
  clearVideoPolling()
  videoPollTimer = window.setTimeout(() => {
    pollVideoStatus(requestId)
  }, delay)
}

const revokeObjectUrl = (targetRef) => {
  if (targetRef.value) {
    URL.revokeObjectURL(targetRef.value)
    targetRef.value = ''
  }
}

const getBlobErrorMessage = async (error, fallback) => {
  const status = error.response?.status
  const expiredMessage = '历史视频源已失效，请重新生成。'
  const genericExpiredMessage = '该历史视频已失效，请重新生成。'
  const mapVideoErrorMessage = (message) => {
    if (status === 410) return genericExpiredMessage
    if (typeof message === 'string' && message.includes(expiredMessage)) return genericExpiredMessage
    return message || fallback
  }

  const data = error.response?.data
  if (data instanceof Blob) {
    try {
      const text = await data.text()
      const parsed = JSON.parse(text)
      return mapVideoErrorMessage(parsed.detail)
    } catch {
      return mapVideoErrorMessage('')
    }
  }
  return mapVideoErrorMessage(error.response?.data?.detail)
}

const loadProtectedVideo = async (url, targetRef, loadingRef, errorRef, fallbackMessage) => {
  try {
    loadingRef.value = true
    errorRef.value = ''
    revokeObjectUrl(targetRef)
    const response = await axios.get(url, { responseType: 'blob' })
    targetRef.value = URL.createObjectURL(response.data)
  } catch (error) {
    errorRef.value = await getBlobErrorMessage(error, fallbackMessage)
  } finally {
    loadingRef.value = false
  }
}

const fetchTaskStatus = async (requestId) => {
  const response = await axios.get(`/ai/requests/${requestId}/status`)
  return response.data
}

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

const fetchVideoHistory = async () => {
  try {
    isVideoHistoryLoading.value = true
    videoHistoryError.value = ''
    const response = await axios.get('/ai/video/history')
    videoHistory.value = response.data

    if (videoHistory.value.length > 0) {
      const existingSelected = videoHistory.value.find(item => item.request_id === selectedVideoHistoryId.value)
      const nextSelected = existingSelected || videoHistory.value[0]
      await selectVideoHistory(nextSelected)
    } else {
      selectedVideoHistory.value = null
      selectedVideoHistoryId.value = null
      revokeObjectUrl(selectedVideoObjectUrl)
      selectedVideoError.value = ''
    }
  } catch (error) {
    videoHistory.value = []
    selectedVideoHistory.value = null
    selectedVideoHistoryId.value = null
    revokeObjectUrl(selectedVideoObjectUrl)
    videoHistoryError.value = error.response?.status === 401
      ? '请先登录后查看历史视频。'
      : (error.response?.data?.detail || '加载历史视频失败，请稍后重试。')
  } finally {
    isVideoHistoryLoading.value = false
  }
}

const selectHistoryImage = (item) => {
  selectedHistoryImage.value = item
  selectedHistoryId.value = item.request_id
}

const selectVideoHistory = async (item) => {
  selectedVideoHistory.value = item
  selectedVideoHistoryId.value = item.request_id
  await loadProtectedVideo(item.video_url, selectedVideoObjectUrl, isSelectedVideoLoading, selectedVideoError, '加载历史视频失败，请稍后重试。')
}

const prependHistoryItem = (item) => {
  imageHistory.value = [item, ...imageHistory.value.filter(history => history.request_id !== item.request_id)]
  selectHistoryImage(item)
}

const prependVideoHistoryItem = async (item) => {
  videoHistory.value = [item, ...videoHistory.value.filter(history => history.request_id !== item.request_id)]
  await selectVideoHistory(item)
}

const pollImageStatus = async (requestId) => {
  try {
    const statusData = await fetchTaskStatus(requestId)
    const previousStatus = imageResult.value?.status
    imageResult.value = { ...imageResult.value, ...statusData }

    if (statusData.status === 'completed') {
      clearImagePolling()
      if (previousStatus !== 'completed' && statusData.image_url) {
        prependHistoryItem({
          request_id: statusData.request_id,
          prompt: imageResult.value.prompt,
          image_url: statusData.image_url,
          created_at: new Date().toISOString()
        })
        window.alert('图片生成成功')
      }
      return
    }

    if (statusData.status === 'failed') {
      clearImagePolling()
      if (previousStatus !== 'failed') {
        window.alert(statusData.error_message || statusData.message || '图片生成失败，请稍后重试。')
      }
      return
    }

    scheduleImagePolling(requestId)
  } catch (error) {
    imageResult.value = {
      ...imageResult.value,
      message: '生成状态获取失败，正在自动重试...'
    }
    scheduleImagePolling(requestId, 5000)
  }
}

const pollVideoStatus = async (requestId) => {
  try {
    const statusData = await fetchTaskStatus(requestId)
    const previousStatus = videoResult.value?.status
    videoResult.value = { ...videoResult.value, ...statusData }

    if (statusData.status === 'completed') {
      clearVideoPolling()
      if (previousStatus !== 'completed' && statusData.video_url) {
        await loadProtectedVideo(statusData.video_url, currentVideoObjectUrl, isCurrentVideoLoading, currentVideoError, '加载视频预览失败，请稍后重试。')
        await prependVideoHistoryItem({
          request_id: statusData.request_id,
          prompt: videoResult.value.prompt,
          video_url: statusData.video_url,
          created_at: new Date().toISOString()
        })
        window.alert('视频生成成功')
      }
      return
    }

    if (statusData.status === 'failed') {
      clearVideoPolling()
      if (previousStatus !== 'failed') {
        window.alert(statusData.error_message || statusData.message || '视频生成失败，请稍后重试。')
      }
      return
    }

    scheduleVideoPolling(requestId)
  } catch (error) {
    videoResult.value = {
      ...videoResult.value,
      message: '生成状态获取失败，正在自动重试...'
    }
    scheduleVideoPolling(requestId, 5000)
  }
}

const deleteVideoHistory = async (item) => {
  if (deletingVideoHistoryIds.value.includes(item.request_id)) return

  const confirmed = window.confirm('?????????????????????')
  if (!confirmed) return

  try {
    deletingVideoHistoryIds.value = [...deletingVideoHistoryIds.value, item.request_id]
    await axios.delete(`/ai/video/history/${item.request_id}`)

    const nextHistory = videoHistory.value.filter(history => history.request_id !== item.request_id)
    videoHistory.value = nextHistory

    if (selectedVideoHistoryId.value === item.request_id) {
      const nextSelected = nextHistory[0] || null
      selectedVideoHistory.value = nextSelected
      selectedVideoHistoryId.value = nextSelected?.request_id ?? null
      revokeObjectUrl(selectedVideoObjectUrl)
      selectedVideoError.value = ''
      if (nextSelected) {
        await selectVideoHistory(nextSelected)
      }
    }

    if (videoResult.value?.request_id === item.request_id) {
      videoResult.value = null
      revokeObjectUrl(currentVideoObjectUrl)
      currentVideoError.value = ''
    }
  } catch (error) {
    alert(error.response?.data?.detail || '??????????????')
  } finally {
    deletingVideoHistoryIds.value = deletingVideoHistoryIds.value.filter(id => id !== item.request_id)
  }
}


const deleteHistoryImage = async (item) => {
  if (deletingHistoryIds.value.includes(item.request_id)) return

  const confirmed = window.confirm('确认删除这张历史图片吗？删除后将无法恢复。')
  if (!confirmed) return

  try {
    deletingHistoryIds.value = [...deletingHistoryIds.value, item.request_id]
    await axios.delete(`/ai/image/history/${item.request_id}`)

    const nextHistory = imageHistory.value.filter(history => history.request_id !== item.request_id)
    imageHistory.value = nextHistory

    if (selectedHistoryId.value === item.request_id) {
      const nextSelected = nextHistory[0] || null
      selectedHistoryImage.value = nextSelected
      selectedHistoryId.value = nextSelected?.request_id ?? null
    }
  } catch (error) {
    alert(error.response?.data?.detail || '删除历史图片失败，请稍后重试')
  } finally {
    deletingHistoryIds.value = deletingHistoryIds.value.filter(id => id !== item.request_id)
  }
}

const readFileAsBase64 = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader()
  reader.onload = () => {
    const result = typeof reader.result === 'string' ? reader.result : ''
    const base64 = result.includes(',') ? result.split(',')[1] : result
    resolve(base64)
  }
  reader.onerror = () => reject(new Error('读取图片失败'))
  reader.readAsDataURL(file)
})

const handleVideoFileChange = async (event) => {
  const file = event.target.files?.[0]
  videoForm.value.image_base64 = ''
  videoUploadName.value = ''

  if (!file) return

  try {
    videoForm.value.image_base64 = await readFileAsBase64(file)
    videoUploadName.value = file.name
  } catch (error) {
    event.target.value = ''
    alert('读取图片失败，请重新选择文件')
  }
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
    isTextLoading.value = true
    const response = await axios.post('/ai/text/generate', textForm.value)
    textResult.value = response.data
  } catch (error) {
    alert(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    isTextLoading.value = false
  }
}

const generateImage = async () => {
  try {
    isImageSubmitting.value = true
    historyError.value = ''
    clearImagePolling()

    const requestData = {
      ...imageForm.value,
      use_pre_llm: imageForm.value.use_pre_llm === 'true',
      seed: parseInt(imageForm.value.seed, 10)
    }
    const response = await axios.post('/ai/image/generate', requestData)
    imageResult.value = {
      ...response.data,
      prompt: imageForm.value.prompt
    }
    scheduleImagePolling(response.data.request_id, 1200)
  } catch (error) {
    alert(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    isImageSubmitting.value = false
  }
}

const generateVideo = async () => {
  try {
    const prompt = videoForm.value.prompt.trim()
    const requestData = {
      seed: Number.parseInt(videoForm.value.seed, 10),
      frames: Number(videoForm.value.frames),
      aspect_ratio: videoForm.value.aspect_ratio
    }

    if (prompt) requestData.prompt = prompt

    if (videoForm.value.input_mode === 'text' && !prompt) {
      alert('文生视频模式下请输入提示词')
      return
    }

    if (videoForm.value.input_mode === 'image_url') {
      const imageUrl = videoForm.value.image_url.trim()
      if (!imageUrl) {
        alert('请输入首帧图片 URL')
        return
      }
      requestData.image_urls = [imageUrl]
    }

    if (videoForm.value.input_mode === 'image_upload') {
      if (!videoForm.value.image_base64) {
        alert('请先上传一张首帧图片')
        return
      }
      requestData.binary_data_base64 = [videoForm.value.image_base64]
    }

    isVideoSubmitting.value = true
    clearVideoPolling()
    revokeObjectUrl(currentVideoObjectUrl)
    currentVideoError.value = ''

    const response = await axios.post('/ai/video/generate', requestData)
    videoResult.value = {
      ...response.data,
      prompt: prompt || '图生视频任务'
    }
    scheduleVideoPolling(response.data.request_id, 1500)
  } catch (error) {
    alert(error.response?.data?.detail || '生成失败，请稍后重试')
  } finally {
    isVideoSubmitting.value = false
  }
}

watch(() => videoForm.value.input_mode, (newMode) => {
  if (newMode !== 'image_url') videoForm.value.image_url = ''
  if (newMode !== 'image_upload') {
    videoForm.value.image_base64 = ''
    videoUploadName.value = ''
  }
})

watch(activeTab, (newTab) => {
  if (newTab === 'image') fetchImageHistory()
  if (newTab === 'video') fetchVideoHistory()
}, { immediate: true })

onBeforeUnmount(() => {
  clearImagePolling()
  clearVideoPolling()
  revokeObjectUrl(currentVideoObjectUrl)
  revokeObjectUrl(selectedVideoObjectUrl)
})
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

.media-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(320px, 0.8fr);
  gap: 1.5rem;
  align-items: start;
}

.media-generator-panel,
.media-history-panel {
  min-width: 0;
}

.media-history-panel {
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

.result img,
.result video {
  max-width: 100%;
  border-radius: 4px;
}

.task-status {
  margin: 0 0 0.75rem;
  padding: 0.875rem 1rem;
  border-radius: 10px;
  font-weight: 600;
}

.task-status.pending,
.task-status.processing {
  background-color: #eff6ff;
  color: #1d4ed8;
}

.task-status.completed {
  background-color: #ecfdf3;
  color: #027a48;
}

.task-status.failed {
  background-color: #fef3f2;
  color: #b42318;
}

.task-meta {
  margin: 0 0 1rem;
  color: #6b7280;
  font-size: 0.9rem;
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
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 12px;
  background-color: #fff;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.history-card-main {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr);
  gap: 0.875rem;
  flex: 1;
  padding: 0;
  border: none;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.video-history-card {
  width: 100%;
  padding: 0.875rem 1rem;
  border: 1px solid #d1d5db;
  border-radius: 12px;
  background-color: #fff;
  text-align: left;
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.history-card:hover,
.video-history-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 18px rgba(15, 23, 42, 0.08);
}

.history-card.active,
.video-history-card.active {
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

.history-delete-btn {
  flex-shrink: 0;
  padding: 0.5rem 0.75rem;
  border: 1px solid #fecaca;
  border-radius: 999px;
  background-color: #fff1f2;
  color: #b42318;
  font-size: 0.875rem;
  cursor: pointer;
  transition: background-color 0.2s ease, border-color 0.2s ease;
}

.history-delete-btn:hover {
  background-color: #ffe4e6;
  border-color: #fda4af;
}

.history-delete-btn:disabled {
  background-color: #f3f4f6;
  border-color: #e5e7eb;
  color: #9ca3af;
  cursor: not-allowed;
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
  .media-layout {
    grid-template-columns: 1fr;
  }

  .history-list {
    max-height: none;
  }

  .history-card {
    flex-direction: column;
  }

  .history-delete-btn {
    align-self: flex-end;
  }
}
</style>
