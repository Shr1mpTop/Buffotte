<template>
  <div ref="sidebarEl" class="nav-root" :class="{ collapsed, 'mobile-open': mobileOpen }">
    <!-- 桌面侧栏（≤900 隐藏，由顶栏与内联菜单替代） -->
    <aside class="sidebar">
      <button
        class="toggle-btn"
        @click="collapsed = !collapsed"
        :title="collapsed ? '展开' : '折叠'"
        :aria-label="collapsed ? '展开侧栏' : '折叠侧栏'"
        :aria-expanded="String(!collapsed)"
        aria-controls="sidebar-nav"
      >
        <svg class="toggle-icon" :class="{ rotated: collapsed }" viewBox="0 0 20 20" aria-hidden="true"><path d="M12 4.5 L6.5 10 L12 15.5" /></svg>
      </button>

      <div class="sidebar-header">
        <div class="logo-row">
          <span class="logo">BUFFOTTE</span>
        </div>
      </div>

      <nav id="sidebar-nav" class="sidebar-nav" aria-label="页面导航">
        <router-link
          v-for="(item, idx) in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item) }"
          :title="collapsed ? item.label : ''"
          :aria-current="isActive(item) ? 'page' : undefined"
          :ref="(el) => setNavRef(el, idx)"
        >
          <svg class="nav-icon" viewBox="0 0 20 20" aria-hidden="true"><path :d="icons[item.icon]" /></svg>
          <span class="nav-text" v-if="!collapsed">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <template v-if="!collapsed">
          <div class="user-info" v-if="user">
            <div class="ui-row"><span class="ui-v">{{ user.username }}</span></div>
            <div class="ui-row"><span class="ui-v ui-dim">已连接 {{ sessionTime }}</span></div>
          </div>
        </template>
        <button class="logout-btn" @click="logout" :title="collapsed ? '登出' : ''">
          <svg class="logout-icon" viewBox="0 0 20 20" aria-hidden="true"><path d="M7.5 3.5 H4 V16.5 H7.5 M11 6.5 L14.5 10 L11 13.5 M14.5 10 H6.5" /></svg>
          <span class="nav-text" v-if="!collapsed">登出</span>
        </button>
      </div>
    </aside>

    <!-- 移动端顶栏：菜单按钮 + 当前页名 -->
    <header class="mobile-bar">
      <button
        ref="menuBtn"
        class="menu-btn"
        @click="toggleMobileMenu"
        @keydown="onMenuKeydown"
        :aria-expanded="String(mobileOpen)"
        aria-controls="mobile-menu"
        :aria-label="mobileOpen ? '关闭菜单' : '打开菜单'"
      >
        <svg class="menu-icon" viewBox="0 0 20 20" aria-hidden="true"><path d="M3.5 5.5 H16.5 M3.5 10 H16.5 M3.5 14.5 H16.5" /></svg>
        <span>菜单</span>
      </button>
      <span ref="currentPageEl" class="current-page" tabindex="-1">{{ currentLabel }}</span>
      <span class="bar-brand" aria-hidden="true">BUFFOTTE</span>
    </header>

    <!-- 移动端内联菜单：两列七个文字入口，底部独立退出 -->
    <div id="mobile-menu" v-show="mobileOpen" class="mobile-menu" @keydown="onMenuKeydown">
      <nav class="mobile-nav" aria-label="页面导航">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item) }"
          :aria-current="isActive(item) ? 'page' : undefined"
        >
          <svg class="nav-icon" viewBox="0 0 20 20" aria-hidden="true"><path :d="icons[item.icon]" /></svg>
          <span class="nav-text">{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="mobile-foot">
        <div class="user-info" v-if="user">
          <span class="ui-v">{{ user.username }}</span>
          <span class="ui-v ui-dim">已连接 {{ sessionTime }}</span>
        </div>
        <button class="logout-btn" @click="logout">
          <svg class="logout-icon" viewBox="0 0 20 20" aria-hidden="true"><path d="M7.5 3.5 H4 V16.5 H7.5 M11 6.5 L14.5 10 L11 13.5 M14.5 10 H6.5" /></svg>
          <span class="nav-text">退出登录</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, computed, nextTick, onMounted, onUnmounted, watch } from 'vue';
import { useRouter, useRoute } from 'vue-router';

export default {
  name: 'Sidebar',
  emits: ['collapse-change'],
  setup(props, { emit }) {
    const router = useRouter();
    const route = useRoute();
    const sidebarEl = ref(null);
    const navRefs = reactive({});
    const collapsed = ref(false);
    const mobileOpen = ref(false);
    const menuBtn = ref(null);
    const currentPageEl = ref(null);
    const user = ref(JSON.parse(localStorage.getItem('user')));
    const sessionTime = ref('00:00:00');

    const navItems = [
      { to: '/dashboard', icon: 'home',     label: '首页' },
      { to: '/kline',     icon: 'market',   label: '市场' },
      { to: '/items',     icon: 'items',    label: '饰品' },
      { to: '/news',      icon: 'news',     label: '资讯' },
      { to: '/skins',     icon: 'skins',    label: '热点' },
      { to: '/tracking',  icon: 'tracking', label: '追踪' },
      { to: '/trade-notes', icon: 'ledger', label: '账本' },
    ];

    // 功能图标：18–20px、约 1.7px 线宽、currentColor，装饰语义不进读屏树
    const icons = {
      home: 'M4 9.5 L10 4 L16 9.5 M5.5 8.5 V16 H8.5 V11.5 H11.5 V16 H14.5 V8.5',
      market: 'M3.5 16.5 H16.5 M4.5 13.5 L8.5 8.5 L11 11 L14.5 5.5 M11.5 5.5 H14.5 V8.5',
      items: 'M10 3.5 L16 6.75 V13.25 L10 16.5 L4 13.25 V6.75 Z M4 6.75 L10 10 L16 6.75 M10 10 V16.5',
      news: 'M6 3.5 H12.5 L14.5 5.5 V16.5 H6 Z M14.5 5.5 H12.5 V3.5 M8 8 H12.5 M8 10.5 H12.5 M8 13 H10.5',
      skins: 'M10 3 L11.8 7.3 L16.5 7.8 L13 11 L14 15.7 L10 13.3 L6 15.7 L7 11 L3.5 7.8 L8.2 7.3 Z',
      tracking: 'M10 2.75 V6.25 M10 13.75 V17.25 M2.75 10 H6.25 M13.75 10 H17.25 M13.5 10 A3.5 3.5 0 1 1 6.5 10 A3.5 3.5 0 1 1 13.5 10',
      ledger: 'M4.5 4.5 A1.5 1.5 0 0 1 6 3 H15.5 V15.5 H6 A1.5 1.5 0 0 0 4.5 17 Z M4.5 17 A1.5 1.5 0 0 1 6 15.5 H15.5 M7.5 7 H12',
    };

    const isActive = (item) => route.path === item.to || (item.to === '/dashboard' && route.path === '/home');
    const currentLabel = computed(() => navItems.find(isActive)?.label || 'BUFFOTTE');

    const setNavRef = (el, idx) => {
      const target = el?.$el || el;
      if (target?.nodeType === 1) {
        navRefs[idx] = target;
      } else {
        delete navRefs[idx];
      }
    };

    // --- Session timer ---
    let _startTime = Date.now();
    let _timer = null;
    const tick = () => {
      const s = Math.floor((Date.now() - _startTime) / 1000);
      sessionTime.value = [
        String(Math.floor(s / 3600)).padStart(2, '0'),
        String(Math.floor((s % 3600) / 60)).padStart(2, '0'),
        String(s % 60).padStart(2, '0'),
      ].join(':');
    };

    // --- Collapse sync ---
    watch(collapsed, (val) => {
      emit('collapse-change', val);
    });

    // --- 移动端菜单（替代窄屏字符栏；与桌面折叠互不覆写） ---
    const mobileMq = window.matchMedia('(max-width: 900px)');
    const onMobileMq = (e) => { if (!e.matches) mobileOpen.value = false; };
    const toggleMobileMenu = () => { mobileOpen.value = !mobileOpen.value; };
    const closeMobileMenu = () => { mobileOpen.value = false; };
    const onMenuKeydown = (e) => {
      if (e.key === 'Escape' && mobileOpen.value) {
        mobileOpen.value = false;
        nextTick(() => menuBtn.value?.focus());
      }
    };

    // 路由变化即收起菜单，焦点交给顶栏当前页名
    watch(() => route.path, () => {
      if (mobileOpen.value) {
        mobileOpen.value = false;
        nextTick(() => currentPageEl.value?.focus());
      }
    });

    // --- Logout ---
    const logout = () => {
      localStorage.removeItem('user');
      router.push('/login');
    };

    onMounted(() => {
      mobileMq.addEventListener('change', onMobileMq);
      _timer = setInterval(tick, 1000);
      tick();
    });

    onUnmounted(() => {
      mobileMq.removeEventListener('change', onMobileMq);
      if (_timer) clearInterval(_timer);
    });

    return {
      sidebarEl, navRefs, collapsed, mobileOpen, menuBtn, currentPageEl,
      user, sessionTime, navItems, icons, setNavRef, logout,
      isActive, currentLabel, toggleMobileMenu, closeMobileMenu, onMenuKeydown,
    };
  },
};
</script>

<style scoped>
/* ── 桌面侧栏 ─────────────────────────────────
   宽度来源：MainLayout 的 --sb-w / --sb-mini（侧栏宽与内容边距同源） */
.sidebar {
  width: var(--sb-w);
  height: 100vh;
  background: var(--surface);
  border-right: 1px solid var(--control-line);
  display: flex;
  flex-direction: column;
  position: fixed;
  left: 0;
  top: 0;
  z-index: 100;
  transition: width 0.15s ease-out;
  overflow: hidden;
}
.sidebar.collapsed {
  width: var(--sb-mini);
}

/* 折叠按钮 44px 可命中 */
.toggle-btn {
  position: absolute;
  top: 10px;
  right: 6px;
  z-index: 10;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: 8px;
  color: var(--secondary);
  cursor: pointer;
  font-family: inherit;
  transition: background 0.12s ease-out, color 0.12s ease-out;
}
.toggle-btn:hover {
  background: var(--raised);
  color: var(--ink);
}
.toggle-btn:active {
  background: var(--tap);
}
.toggle-icon {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: transform 0.15s ease-out;
}
.toggle-icon.rotated {
  transform: rotate(180deg);
}

/* 头部：仅品牌字标 */
.sidebar-header {
  position: relative;
  padding: 26px 20px 16px;
  border-bottom: 1px solid var(--control-line);
}
.collapsed .sidebar-header {
  padding: 26px 6px 16px;
}
.logo {
  color: var(--ink);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.14em;
  white-space: nowrap;
}
.collapsed .logo {
  display: none;
}

/* 导航 */
.sidebar-nav {
  flex: 1;
  padding: 12px 0;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: var(--control-line) transparent;
}
.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 44px;
  padding: 10px 20px;
  color: var(--secondary);
  text-decoration: none;
  border-left: 2px solid transparent;
  white-space: nowrap;
  transition: background 0.12s ease-out, color 0.12s ease-out;
}
.nav-item:hover {
  background: var(--raised);
  color: var(--ink);
}
.nav-item:active {
  background: var(--tap);
}
.nav-item.active {
  color: var(--accent);
  background: var(--raised);
  border-left-color: var(--accent);
  font-weight: 600;
}
.nav-icon {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.nav-text {
  font-size: 14px;
}
.collapsed .nav-item {
  padding: 10px 0;
  justify-content: center;
  gap: 0;
}
.collapsed .nav-text {
  display: none;
}

/* 底部：用户与退出 */
.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--control-line);
}
.collapsed .sidebar-footer {
  padding: 12px 6px;
}
.user-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  margin-bottom: 8px;
  background: var(--raised);
  border-radius: 8px;
}
.ui-row {
  font-size: 12px;
  color: var(--ink);
}
.ui-v {
  color: var(--ink);
}
.ui-dim {
  color: var(--muted);
  font-size: 11px;
}
.logout-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  min-height: 44px;
  padding: 10px 14px;
  background: transparent;
  border: 1px solid var(--control-line);
  color: var(--danger);
  cursor: pointer;
  border-radius: 8px;
  transition: background 0.12s ease-out;
  font-family: inherit;
  font-size: 13px;
  white-space: nowrap;
}
.logout-btn:hover {
  background: rgb(255 143 145 / 10%);
}
.logout-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.collapsed .logout-btn {
  padding: 10px 0;
}
.collapsed .logout-btn .nav-text {
  display: none;
}

/* ── 移动端顶栏与内联菜单 ─────────────────── */
.mobile-bar {
  display: none;
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--topbar-h);
  align-items: center;
  gap: 10px;
  padding: 0 12px 0 8px;
  background: var(--surface);
  border-bottom: 1px solid var(--control-line);
  z-index: 200;
}
.menu-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  min-width: 44px;
  padding: 0 12px;
  background: transparent;
  border: none;
  border-radius: 8px;
  color: var(--ink);
  font-size: 14px;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: background 0.12s ease-out;
}
.menu-btn:hover {
  background: var(--raised);
}
.menu-btn:active {
  background: var(--tap);
}
.menu-icon {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
  stroke-linecap: round;
}
.current-page {
  font-size: 16px;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bar-brand {
  margin-left: auto;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  color: var(--muted);
}

.mobile-menu {
  position: fixed;
  top: var(--topbar-h);
  left: 0;
  right: 0;
  max-height: calc(100vh - var(--topbar-h));
  max-height: calc(100dvh - var(--topbar-h));
  overflow-y: auto;
  background: var(--surface);
  border-bottom: 1px solid var(--control-line);
  box-shadow: 0 12px 36px rgb(0 0 0 / 28%);
  z-index: 190;
  padding: 12px 16px 16px;
}
.mobile-nav {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.mobile-nav .nav-item {
  border: 1px solid var(--control-line);
  border-left-width: 2px;
  border-radius: 8px;
  padding: 10px 12px;
  min-height: 44px;
}
.mobile-nav .nav-item.active {
  border-left-color: var(--accent);
}
.mobile-foot {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--control-line);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.mobile-foot .user-info {
  margin: 0;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
}
.mobile-foot .logout-btn {
  width: 100%;
}

@media (max-width: 900px) {
  .sidebar {
    display: none;
  }
  .mobile-bar {
    display: flex;
  }
}
@media (min-width: 901px) {
  .mobile-bar,
  .mobile-menu {
    display: none !important;
  }
}
</style>
