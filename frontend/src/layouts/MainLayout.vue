<template>
  <div class="main-layout">
    <Sidebar @collapse-change="onCollapseChange" />
    <div class="content-area" :class="{ collapsed }">
      <router-view />
    </div>
  </div>
</template>

<script>
import Sidebar from '../components/Sidebar.vue'
import { ref } from 'vue'

export default {
  name: 'MainLayout',
  components: { Sidebar },
  setup() {
    const collapsed = ref(false)
    const onCollapseChange = (val) => { collapsed.value = val }
    return { collapsed, onCollapseChange }
  }
}
</script>

<style scoped>
/* 布局尺寸同源：侧栏宽 / 折叠宽 / 顶栏高由这里统一定义 */
.main-layout {
  --sb-w: 220px;
  --sb-mini: 56px;
  --topbar-h: 52px;
  display: flex;
  min-height: 100vh;
  background: var(--bg);
}

/* 唯一主滚动区仍是 .content-area（NewsView 等依赖其 scroll 事件） */
.content-area {
  flex: 1;
  margin: 0 0 0 var(--sb-w);
  height: 100vh;
  overflow-y: auto;
  overflow-x: hidden;
  background: var(--bg);
  transition: margin-left 0.15s ease-out;
  scrollbar-width: thin;
  scrollbar-color: var(--control-line) transparent;
}

.content-area::-webkit-scrollbar {
  width: 6px;
}
.content-area::-webkit-scrollbar-track {
  background: transparent;
}
.content-area::-webkit-scrollbar-thumb {
  background: var(--control-line);
  border-radius: 3px;
}

.content-area.collapsed {
  margin-left: var(--sb-mini);
}

@media (max-width: 900px) {
  /* 窄屏取消常驻左栏；顶栏覆盖区域用 padding 让位 */
  .content-area,
  .content-area.collapsed {
    margin-left: 0;
    padding-top: var(--topbar-h);
  }
}
</style>
