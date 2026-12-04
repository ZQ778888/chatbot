<template>
  <div class="board-container">
    <!-- 1. 页头与提示 -->
    <header class="card">
      <h1>班级作业提交板</h1>
      <p class="course">Web 前端开发 · 个人主页</p>
      <p class="date">今天是：{{ currentDate }}</p>

      <div class="tips">
        <div v-html="tipHtml" class="fixed-text"></div>
        <a :href="linkUrl" target="_blank" class="ext-link">查看 Vue 官方文档</a>
      </div>
    </header>

    <!-- 2. 统计与进度 -->
    <section class="card stats">
      <h2>提交进度</h2>
      <div class="progress-bar-container">
        <div class="progress-bar"
             :style="{ width: rate + '%' }"
             :class="{ done: rate === 100, doing: rate > 0 && rate < 100 }">
        </div>
      </div>
      <p>总人数：{{ total }} | 已提交：{{ submittedCount }} | 未提交：{{ unSubmittedCount }} | 完成率：{{ rate }}%</p>

      <div class="type-stats">
        <span>个人主页：{{ stats.homepage }} 人</span>
        <span>聊天机器人：{{ stats.chatbot }} 人</span>
        <span>其他：{{ stats.other }} 人</span>
      </div>

      <p v-if="rate === 100" class="status-text">太棒了！全员已提交！</p>
      <p v-else-if="rate > 0" class="status-text">已有同学提交，继续加油！</p>
      <p v-else class="status-text">目前还没有人提交哦。</p>

      <div v-show="submittedCount > 0" class="v-show-tip">提示：已有人提交，请抓紧时间。</div>
    </section>

    <!-- 3. 提交表单 -->
    <section class="card form-section">
      <h2>提交作业</h2>
      <form @submit.prevent="submitForm">
        <div class="form-group">
          <label>学号 *</label>
          <input v-model.trim="form.id" type="text" placeholder="请输入学号" @focus="clearError('id')" />
          <span v-if="errors.id" class="error">{{ errors.id }}</span>
        </div>
        <div class="form-group">
          <label>姓名 *</label>
          <input v-model.trim="form.name" type="text" placeholder="请输入姓名" @focus="clearError('name')" />
          <span v-if="errors.name" class="error">{{ errors.name }}</span>
        </div>
        <div class="form-group">
          <label>项目地址 *</label>
          <input v-model.trim="form.url" type="url" placeholder="https://..." @focus="clearError('url')" />
          <span v-if="errors.url" class="error">{{ errors.url }}</span>
        </div>
        <div class="form-group">
          <label>作业类型</label>
          <select v-model="form.type">
            <option value="个人主页">个人主页</option>
            <option value="聊天机器人">聊天机器人</option>
            <option value="其他">其他</option>
          </select>
        </div>
        <div class="form-group">
          <label>备注（选填）</label>
          <input v-model="form.note" type="text" maxlength="100" placeholder="备注信息" />
          <span class="char-count">{{ form.note.length }}/100</span>
        </div>
        <button type="submit" class="submit-btn">提交作业</button>
      </form>
    </section>

    <!-- 4. 记录列表 -->
    <section class="card list-section">
      <div class="list-header">
        <h2>已提交列表</h2>
        <button class="clear-btn" @click="clearAll">清空全部</button>
      </div>

      <ul v-if="records.length > 0">
        <li v-for="record in records" :key="record.id" class="record-item">
          <div class="record-info">
            <strong>{{ record.name }}</strong> ({{ record.studentId }})
            <span class="tag">{{ record.type }}</span>
            <a :href="record.url" target="_blank" class="project-link">{{ record.url }}</a>
            <p v-if="record.note" class="note">{{ record.note }}</p>
          </div>
          <button @click="removeRecord(record.id)" class="delete-btn">删除</button>
        </li>
      </ul>
      <p v-else class="empty-text">暂无提交记录</p>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, reactive } from 'vue'

const total = 40
const currentDate = new Date().toLocaleDateString('zh-CN')
const tipHtml = '请确保在 <strong>Deadline</strong> 前完成提交。'
const linkUrl = 'https://cn.vuejs.org/guide/introduction.html'

const records = ref([
  // 可以预置一条假数据测试
  // { id: 1, name: '张三', studentId: '001', url: 'https://github.com', type: '个人主页', note: '这是我的作业' }
])

const form = reactive({
  id: '',
  name: '',
  url: '',
  type: '个人主页',
  note: ''
})

const errors = reactive({
  id: '',
  name: '',
  url: ''
})

// 统计计算属性
const submittedCount = computed(() => records.value.length)
const unSubmittedCount = computed(() => Math.max(0, total - submittedCount.value))
const rate = computed(() => Math.floor((submittedCount.value / total) * 100))

const stats = computed(() => {
  const result = { homepage: 0, chatbot: 0, other: 0 }
  records.value.forEach(r => {
    if (r.type === '个人主页') result.homepage++
    else if (r.type === '聊天机器人') result.chatbot++
    else result.other++
  })
  return result
})

// 方法
const clearError = (field) => { errors[field] = '' }

const submitForm = () => {
  let isValid = true
  errors.id = ''; errors.name = ''; errors.url = ''

  if (!form.id) { errors.id = '学号不能为空'; isValid = false }
  if (!form.name) { errors.name = '姓名不能为空'; isValid = false }
  if (!form.url) { errors.url = '项目地址不能为空'; isValid = false }

  if (isValid) {
    records.value.push({
      id: Date.now(), // 唯一 ID
      studentId: form.id,
      name: form.name,
      url: form.url,
      type: form.type,
      note: form.note
    })
    // 清空表单
    form.id = ''
    form.name = ''
    form.url = ''
    form.type = '个人主页'
    form.note = ''
  }
}

const removeRecord = (id) => {
  records.value = records.value.filter(r => r.id !== id)
}

const clearAll = () => {
  if (confirm('确定要清空所有记录吗？')) {
    records.value = []
  }
}
</script>

<style scoped>
.board-container {
  max-width: 720px;
  margin: 0 auto;
  padding: 20px;
  font-family: sans-serif;
  color: #333;
}

.card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

h1 { margin-top: 0; color: #2c3e50; }
.course { color: #666; font-size: 14px; }
.date { font-size: 12px; color: #999; }

.tips {
  background: #e8f4fd;
  padding: 10px;
  border-radius: 4px;
  margin-top: 15px;
}
.ext-link { color: #3498db; text-decoration: none; margin-left: 10px; }
.ext-link:hover { text-decoration: underline; }

/* 进度条 */
.progress-bar-container {
  height: 20px;
  background: #eee;
  border-radius: 10px;
  overflow: hidden;
  margin: 10px 0;
}
.progress-bar {
  height: 100%;
  transition: width 0.3s;
  background: #f39c12; /* 默认 */
}
.progress-bar.doing { background: #3498db; }
.progress-bar.done { background: #2ecc71; }

.stats p { font-size: 14px; margin: 5px 0; }
.type-stats span { margin-right: 15px; font-weight: bold; color: #555; }
.v-show-tip { font-size: 12px; color: #e67e22; margin-top: 10px; }

/* 表单 */
.form-group { margin-bottom: 15px; display: flex; flex-direction: column; }
.form-group input, .form-group select {
  padding: 8px;
  border: 1px solid #ccc;
  border-radius: 4px;
  transition: border-color 0.2s;
}
.form-group input:focus, .form-group select:focus {
  outline: none;
  border-color: #3498db;
}
.error { color: red; font-size: 12px; margin-top: 4px; }
.char-count { font-size: 12px; color: #999; text-align: right; margin-top: 4px; }

.submit-btn {
  background: #3498db;
  color: white;
  border: none;
  padding: 10px 20px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.2s;
}
.submit-btn:hover { background: #2980b9; }

/* 列表 */
.list-header { display: flex; justify-content: space-between; align-items: center; }
.clear-btn { background: #e74c3c; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer; }
.clear-btn:hover { background: #c0392b; }

ul { list-style: none; padding: 0; }
.record-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px;
  border-bottom: 1px solid #eee;
}
.record-info { display: flex; flex-direction: column; gap: 4px; }
.tag { background: #ecf0f1; padding: 2px 6px; border-radius: 4px; font-size: 12px; }
.project-link { font-size: 12px; color: #3498db; }
.note { font-size: 12px; color: #666; margin: 0; }

.delete-btn { background: #e74c3c; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer; }
.delete-btn:hover { background: #c0392b; }
.empty-text { text-align: center; color: #999; padding: 20px; }
</style>
