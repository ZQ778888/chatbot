<template>
  <div class="app">
    <nav class="top-nav">
      <router-link to="/chat">聊天</router-link>
      <router-link to="/sessions">会话列表</router-link>
    </nav>
    <router-view />
  </div>
</template>

<script setup>
// 根组件：顶部导航 + 路由出口
</script>

<style scoped>
.top-nav {
  display: flex;
  gap: 16px;
  padding: 12px 16px;
  border-bottom: 1px solid #e5e7eb;
}

.top-nav a {
  color: #374151;
  text-decoration: none;
}

.top-nav a.router-link-active {
  color: #2563eb;
  font-weight: 600;
}
</style>
