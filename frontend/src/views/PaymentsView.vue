<template>
  <div class="payments">
    <h2>支付管理</h2>
    
    <!-- 创建支付 -->
    <div class="create-payment">
      <h3>创建支付</h3>
      <form @submit.prevent="createPayment">
        <div class="form-group">
          <label for="amount">金额</label>
          <input type="number" id="amount" v-model.number="paymentForm.amount" min="0.01" step="0.01" required />
        </div>
        <div class="form-group">
          <label for="order_id">订单号</label>
          <input type="text" id="order_id" v-model="paymentForm.order_id" />
        </div>
        <div class="form-group">
          <label for="method">支付方式</label>
          <select id="method" v-model="paymentForm.method" required>
            <option value="alipay">支付宝</option>
            <option value="wechat">微信支付</option>
          </select>
        </div>
        <button type="submit" class="btn">创建支付</button>
      </form>
      
      <div v-if="paymentResult" class="result">
        <h4>支付信息</h4>
        <p>支付ID: {{ paymentResult.payment_id }}</p>
        <p>订单号: {{ paymentResult.order_id }}</p>
        <p>支付方式: {{ paymentResult.method }}</p>
        <p>支付链接: <a :href="paymentResult.pay_url" target="_blank">{{ paymentResult.pay_url }}</a></p>
      </div>
    </div>
    
    <!-- 支付记录 -->
    <div class="payment-history">
      <h3>支付记录</h3>
      <button class="btn" @click="getPaymentHistory">获取支付记录</button>
      <table v-if="payments.length > 0">
        <thead>
          <tr>
            <th>ID</th>
            <th>订单号</th>
            <th>金额</th>
            <th>支付方式</th>
            <th>状态</th>
            <th>创建时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="payment in payments" :key="payment.id">
            <td>{{ payment.id }}</td>
            <td>{{ payment.order_id }}</td>
            <td>{{ payment.amount }}</td>
            <td>{{ payment.method }}</td>
            <td>{{ payment.status }}</td>
            <td>{{ payment.created_at }}</td>
            <td>
              <button v-if="payment.status === 'success'" class="btn btn-sm" @click="refundPayment(payment.id)">退款</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else-if="paymentHistoryLoaded">暂无支付记录</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'

// 创建支付表单
const paymentForm = ref({
  amount: 0,
  order_id: '',
  method: 'alipay'
})

const paymentResult = ref(null)

// 支付记录
const payments = ref([])
const paymentHistoryLoaded = ref(false)

// 创建支付
const createPayment = async () => {
  try {
    const response = await axios.post('/payments/', paymentForm.value)
    paymentResult.value = response.data
    alert('支付创建成功，请使用生成的链接进行支付')
  } catch (error) {
    alert('创建支付失败：' + (error.response?.data?.detail || '请稍后重试'))
  }
}

// 获取支付记录
const getPaymentHistory = async () => {
  try {
    const response = await axios.get('/payments/me')
    payments.value = response.data
    paymentHistoryLoaded.value = true
  } catch (error) {
    alert('获取支付记录失败：' + (error.response?.data?.detail || '请稍后重试'))
  }
}

// 退款
const refundPayment = async (paymentId) => {
  try {
    const payment = payments.value.find(p => p.id === paymentId)
    await axios.post(`/payments/${paymentId}/refund`, payment.amount)
    alert('退款成功')
    getPaymentHistory() // 刷新支付记录
  } catch (error) {
    alert('退款失败：' + (error.response?.data?.detail || '请稍后重试'))
  }
}
</script>

<style scoped>
.payments {
  max-width: 1000px;
  margin: 0 auto;
}

h2 {
  color: #333;
  margin-bottom: 2rem;
}

.create-payment {
  margin-bottom: 3rem;
  padding: 2rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

h3 {
  color: #333;
  margin-bottom: 1.5rem;
}

.form-group {
  margin-bottom: 1.5rem;
}

label {
  display: block;
  margin-bottom: 0.5rem;
  color: #333;
}

input, select {
  width: 100%;
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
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

.btn:hover {
  background-color: #555;
}

.btn-sm {
  padding: 0.25rem 0.5rem;
  font-size: 0.875rem;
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

.payment-history {
  padding: 2rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.payment-history .btn {
  margin-bottom: 1rem;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 1rem;
}

th, td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #ddd;
}

th {
  background-color: #f2f2f2;
  font-weight: bold;
}

tr:hover {
  background-color: #f5f5f5;
}
</style>
