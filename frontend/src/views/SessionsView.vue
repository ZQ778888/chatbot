<template>
  <div class="sessions-view">
    <header class="sessions-header">
      <h2>会话列表</h2>
      <router-link class="new-chat" to="/chat">新建对话</router-link>
    </header>

    <p v-if="loading" class="hint">加载中…</p>
    <p v-if="error" class="error">{{ error }}</p>

    <ul v-if="sessions.length" class="session-list">
      <li v-for="sid in sessions" :key="sid">
        <router-link class="session-link" :to="`/chat/${sid}`">{{ sid }}</router-link>
        <button class="del" @click="onDelete(sid)">删除</button>
      </li>
    </ul>
    <p v-else-if="!loading" class="empty">暂无会话。</p>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useChatStore } from '../stores/chat'

const store = useChatStore()
const { sessions, loading, error } = storeToRefs(store)

onMounted(() => store.loadSessions())

async function onDelete(sid) {
  await store.removeSession(sid)
}
</script>

<style scoped>
.sessions-view {
  max-width: 720px;
  margin: 0 auto;
  padding: 16px;
}

.sessions-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.new-chat {
  color: #2563eb;
  text-decoration: none;
}

.session-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.session-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  background: #fff;
}

.session-link {
  color: #111827;
  text-decoration: none;
}

.del {
  border: none;
  background: transparent;
  color: #dc2626;
  cursor: pointer;
}

.empty,
.hint,
.error {
  color: #6b7280;
}

.error {
  color: #dc2626;
}
</style>
