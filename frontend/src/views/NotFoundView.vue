<template>
  <div class="not-found">
    <h1>404</h1>
    <p>页面不存在。</p>
    <router-link to="/chat">返回聊天</router-link>
  </div>
</template>

<style scoped>
.not-found {
  max-width: 720px;
  margin: 0 auto;
  padding: 48px 16px;
  text-align: center;
}

.not-found h1 {
  font-size: 40px;
  margin: 0 0 8px;
}

.not-found a {
  color: #2563eb;
}
</style>
