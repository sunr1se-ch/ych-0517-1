<template>
  <div id="app">
    <header class="header">
      <div class="container">
        <h1 class="logo">🍵 滇红茶初制所</h1>
        <p class="subtitle">萎凋叶含水率梯度与揉捻批次放行系统</p>
      </div>
    </header>

    <nav class="nav">
      <div class="container">
        <router-link to="/" class="nav-link" :class="{ active: $route.path === '/' }">
          批次列表
        </router-link>
        <router-link to="/equalization" class="nav-link" :class="{ active: $route.path === '/equalization' }">
          匀叶待办
          <span v-if="pendingCount > 0" class="badge">{{ pendingCount }}</span>
        </router-link>
        <router-link to="/batch/new" class="nav-link nav-link-primary" :class="{ active: $route.path === '/batch/new' }">
          + 新增批次
        </router-link>
      </div>
    </nav>

    <main class="main">
      <div class="container">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" @update-pending="fetchPendingCount" />
          </transition>
        </router-view>
      </div>
    </main>

    <footer class="footer">
      <div class="container">
        <p>© 2026 滇红茶初制所 · 单机版</p>
        <p class="footer-note">
          判定规则：已达目标萎凋时长 + 上下层含水率差 &gt; 7% + 连续2次叶缘卷曲度 &lt; 58% → 待匀叶
        </p>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getPendingEqualizations } from './api'

const pendingCount = ref(0)

const fetchPendingCount = async () => {
  try {
    const res = await getPendingEqualizations()
    pendingCount.value = res.data.length
  } catch (e) {
    console.error('获取待办数量失败', e)
  }
}

onMounted(() => {
  fetchPendingCount()
})
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
