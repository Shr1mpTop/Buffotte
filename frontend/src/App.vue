<template>
  <router-view v-slot="{ Component }">
    <transition name="page" mode="out-in">
      <component :is="Component" />
    </transition>
  </router-view>
  <Toast :key="toastKey" :message="toastMessage" :type="toastType" />
</template>

<script>
import Toast from './components/Toast.vue'
import { useToast } from './composables/useToast'

export default { 
  name: 'App', 
  components: { Toast },
  setup() {
    const { toastMessage, toastType, toastKey } = useToast()
    return { toastMessage, toastType, toastKey }
  }
}
</script>

<style>
/* 根层仅保留挂载尺寸与滚动约束；token 定义统一在 style.css */
html,
body {
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--bg);
  color: var(--ink);
}
#app {
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: var(--bg);
}

/* 路由切换：一次轻淡入淡出，位移不超过 4px（§4.2） */
.page-enter-active,
.page-leave-active {
  transition: opacity 0.18s ease;
}

.page-enter-from {
  opacity: 0;
  transform: translateY(4px);
}

.page-leave-to {
  opacity: 0;
}
</style>
