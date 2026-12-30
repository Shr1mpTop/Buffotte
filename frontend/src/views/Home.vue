<template>
  <div class="hq">
    <h1 class="bh-page-title">首页</h1>

    <!-- 首行：我的追踪 + 查询配额 -->
    <div class="bh-hero">
      <section class="bh-card bh-track" aria-labelledby="bh-track-title">
        <div class="bh-hd">
          <h2 id="bh-track-title" class="bh-title">我的追踪</h2>
          <router-link to="/tracking" class="bh-manage">管理追踪</router-link>
        </div>
        <div class="bh-bd">
          <template v-if="userDetails">
            <div class="bh-track-nums">
              <span class="bh-num-main">{{ userDetails.tracked_count }}</span>
              <span class="bh-num-sep" aria-hidden="true">/</span>
              <span class="bh-num-sub">{{ userDetails.track_permit }}</span>
            </div>
            <div class="bh-cap">已追踪 / 可追踪许可</div>
            <div
              v-if="userDetails.track_permit > 0"
              class="bh-scale"
              aria-hidden="true"
            >
              <div
                class="bh-scale-fill"
                :style="{ width: trackPct + '%' }"
              ></div>
            </div>
            <div v-else-if="userDetails.track_permit === 0" class="bh-cap">
              可追踪许可为 0，无法显示比例
            </div>
            <div v-else class="bh-cap">许可数据缺失，无法显示比例</div>
          </template>
          <div v-else-if="loadingDetails" class="bh-ph">读取中</div>
          <div v-else-if="detailsFailed" class="bh-ph bh-ph-warn">
            追踪数据读取失败
          </div>
          <div v-else class="bh-ph">登录后可查看追踪配额</div>
        </div>
      </section>

      <section class="bh-card bh-quota" aria-labelledby="bh-quota-title">
        <div class="bh-hd">
          <h2 id="bh-quota-title" class="bh-title">查询配额</h2>
          <span v-if="quotaData" class="bh-ts"
            >数据时间 {{ quotaData.timestamp }}</span
          >
        </div>
        <div class="bh-bd">
          <div v-if="quotaData" class="bh-quota-body">
            <div class="bh-cap bh-cap-row">
              各项为 剩余 / 总量<span
                v-if="quotaFailed"
                class="bh-stale"
                >上次结果</span
              >
            </div>
            <div class="bh-qrow" v-for="q in quotaBars" :key="q.label">
              <span class="bh-q-label">{{ q.label }}</span>
              <span class="bh-q-val" :class="q.warn"
                >{{ q.remaining ?? "—" }}<span class="bh-q-dim"> / {{ q.total ?? "—" }}</span></span
              >
              <span v-if="q.hasScale" class="bh-q-track" aria-hidden="true">
                <span
                  class="bh-q-fill"
                  :class="q.warn"
                  :style="{ width: q.pct + '%' }"
                ></span>
              </span>
              <span v-else class="bh-q-noscale">{{ q.total === 0 ? "总量为 0，无法显示比例" : "总量缺失，无法显示比例" }}</span>
            </div>
          </div>
          <div v-else-if="quotaFailed" class="bh-ph bh-ph-warn">
            配额读取失败，等待自动刷新
          </div>
          <div v-else class="bh-ph">读取中</div>
        </div>
      </section>
    </div>

    <!-- 其余三项原入口 -->
    <nav class="bh-links" aria-label="快捷入口">
      <router-link
        v-for="a in quickLinks"
        :key="a.to"
        :to="a.to"
        class="bh-link"
      >
        <span class="bh-link-txt">{{ a.label }}</span>
        <span class="bh-link-arr" aria-hidden="true">→</span>
      </router-link>
    </nav>

    <!-- 次要信息：档案 + 机器状态 -->
    <div class="bh-lower">
      <section class="bh-card" aria-labelledby="bh-profile-title">
        <div class="bh-hd">
          <h2 id="bh-profile-title" class="bh-title">用户档案</h2>
        </div>
        <div class="bh-bd">
          <div v-if="user" class="bh-pi">
            <div class="bh-pi-row" v-for="r in pRows" :key="r.k">
              <span class="bh-pi-k">{{ r.k }}</span>
              <span class="bh-pi-v">{{ r.v }}</span>
            </div>
          </div>
          <div v-else class="bh-ph">未登录 · 仍可浏览行情与资讯</div>
        </div>
      </section>

      <section class="bh-card" aria-labelledby="bh-sys-title">
        <div class="bh-hd">
          <h2 id="bh-sys-title" class="bh-title">机器状态</h2>
        </div>
        <div class="bh-bd">
          <dl class="bh-sys">
            <div class="bh-sys-cell">
              <dt>CPU</dt>
              <dd class="bh-sys-val">
                {{ sysReady ? sysStats.cpu + "%" : "—" }}
              </dd>
            </div>
            <div class="bh-sys-cell">
              <dt>内存</dt>
              <dd class="bh-sys-val">
                {{ sysReady ? sysStats.mem + "%" : "—" }}
              </dd>
            </div>
            <div class="bh-sys-cell">
              <dt>1 分钟负载</dt>
              <dd class="bh-sys-val">{{ sysReady ? sysStats.load1 : "—" }}</dd>
            </div>
            <div class="bh-sys-cell bh-sys-wide">
              <dt>已运行</dt>
              <dd class="bh-sys-val">{{ sysReady ? sysStats.uptime : "—" }}</dd>
            </div>
            <div class="bh-sys-cell bh-sys-wide">
              <dt>本页会话</dt>
              <dd class="bh-sys-val">{{ sessionTime }}</dd>
            </div>
          </dl>
          <div v-if="!sysReady && sysFailed" class="bh-cap bh-cap-warn">
            系统读数读取失败，等待自动刷新
          </div>
          <div
            v-else-if="sysReady && sysFailed"
            class="bh-cap bh-cap-warn"
          >
            自动刷新中断，当前为上次读数
          </div>
          <div v-else-if="!sysReady" class="bh-cap">等待系统读数</div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from "vue";
import { client } from "../services/api";

// state
// 用户仅在确实有本地登录记录时才显示档案，访客任何时刻不渲染虚构档案
const readUser = () => {
  try {
    return JSON.parse(localStorage.getItem("user"));
  } catch {
    return null;
  }
};
const user = ref(readUser());
const sessionTime = ref("00:00:00");
const userDetails = ref(null);
const loadingDetails = ref(false);
const detailsFailed = ref(false);
const sysReady = ref(false);
const sysFailed = ref(false);
const quotaFailed = ref(false);
const sysStats = reactive({ cpu: 0, mem: 0, load1: '0.00', uptime: '--' });
let _sysTimer = null;
let _quotaTimer = null;

// Quota data（阈值与原始数值不变，比例仅作可视范围限制）
const quotaData = ref(null);
const quotaBars = computed(() => {
  if (!quotaData.value) return [];
  const d = quotaData.value;
  return [
    { label: "单品查询", remaining: d.single_remaining, total: d.single_total },
    { label: "批量查询", remaining: d.batch_remaining, total: d.batch_total },
    { label: "基础查询", remaining: d.base_remaining, total: d.base_total },
  ].map(q => {
    const pct = q.total > 0 ? (q.remaining / q.total) * 100 : 0;
    return { ...q, pct, hasScale: q.total > 0, warn: pct < 20 ? "crit" : pct < 50 ? "warn" : "" };
  });
});

const fetchQuota = async () => {
  try {
    const r = await client.get('/bufftracker/quota', { timeout: 5000 });
    if (r.data?.success) {
      quotaData.value = r.data;
      quotaFailed.value = false;
    } else {
      quotaFailed.value = true;
    }
  } catch {
    quotaFailed.value = true;
  }
};

const ACTIONS = [
  { to: "/kline", ic: "K", label: "K线数据" },
  { to: "/news", ic: "N", label: "最新资讯" },
  { to: "/tracking", ic: "T", label: "管理追踪" },
  { to: "/skins", ic: "S", label: "热点皮肤" },
];
const quickLinks = computed(() => ACTIONS.filter(a => a.to !== "/tracking"));

const trackPct = computed(() => {
  if (!userDetails.value || !(userDetails.value.track_permit > 0)) return 0;
  return Math.min(
    userDetails.value.tracked_count / userDetails.value.track_permit,
    1,
  ) * 100;
});

const pRows = computed(() => {
  const rows = [
    { k: "用户名", v: user.value?.username || "未设置" },
    { k: "邮箱", v: user.value?.email || "未设置" },
    { k: "注册", v: formatReg(user.value?.created_at) },
  ];
  if (userDetails.value) {
    rows.push({
      k: "等级",
      v: `Lv.${userDetails.value.level} · ${userDetails.value.level_name}`,
    });
    rows.push({ k: "可追踪", v: `${userDetails.value.track_permit} 件` });
  }
  return rows;
});

const formatReg = (ts) => {
  if (!ts) return "未设置";
  return `注册 ${Math.ceil((Date.now() - new Date(ts)) / 86400000)} 天`;
};

let _startTime = Date.now();
let _timer = null;
const _tick = () => {
  const s = Math.floor((Date.now() - _startTime) / 1000);
  sessionTime.value = [
    String(Math.floor(s / 3600)).padStart(2, "0"),
    String(Math.floor((s % 3600) / 60)).padStart(2, "0"),
    String(s % 60).padStart(2, "0"),
  ].join(":");
};

onMounted(async () => {
  // 首次标记：保留原读取与一次消费，不再显示开机遮罩
  if (sessionStorage.getItem("firstLogin") === "true") {
    sessionStorage.removeItem("firstLogin");
  }
  _timer = setInterval(_tick, 1000);

  // System stats polling（3 秒，参数不变）
  const fetchSysStats = async () => {
    try {
      const r = await client.get('/system/stats', { timeout: 3000 });
      if (r.data?.success) {
        const d = r.data.data;
        sysStats.cpu = d.cpu_percent;
        sysStats.mem = d.mem_percent;
        sysStats.load1 = d.load_1m;
        sysStats.uptime = d.uptime;
        sysReady.value = true;
        sysFailed.value = false;
      }
    } catch {
      sysFailed.value = true;
    }
  };
  fetchSysStats();
  _sysTimer = setInterval(fetchSysStats, 3000);

  // Quota polling（10 秒，参数不变）
  fetchQuota();
  _quotaTimer = setInterval(fetchQuota, 10000);

  if (user.value?.email) {
    loadingDetails.value = true;
    try {
      const r = await client.get(`/user/details/${user.value.email}`);
      userDetails.value = r.data;
      detailsFailed.value = false;
    } catch {
      detailsFailed.value = true;
    } finally {
      loadingDetails.value = false;
    }
  }
});

onUnmounted(() => {
  if (_timer) clearInterval(_timer);
  if (_sysTimer) clearInterval(_sysTimer);
  if (_quotaTimer) clearInterval(_quotaTimer);
});
</script>

<style scoped>
.hq {
  padding: 24px;
  max-width: 1240px;
  font-family: system-ui, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  color: var(--ink, #edf4f7);
}

.bh-page-title {
  margin: 0 0 20px;
  font-size: 24px;
  line-height: 1.2;
  font-weight: 600;
  color: var(--ink, #edf4f7);
}

/* 首行 7:5 */
.bh-hero {
  display: grid;
  grid-template-columns: 7fr 5fr;
  gap: 24px;
  margin-bottom: 24px;
}

.bh-card {
  background: var(--surface, #151d25);
  border: 1px solid var(--control-line, #698391);
  border-radius: 12px;
}

.bh-hd {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--control-line, #698391);
}

.bh-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--ink, #edf4f7);
}

.bh-bd {
  padding: 16px 20px 20px;
}

/* 我的追踪 */
.bh-manage {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  padding: 0 16px;
  border: 1px solid var(--accent, #72dfb1);
  border-radius: 8px;
  color: var(--accent, #72dfb1);
  font-size: 14px;
  font-weight: 600;
  text-decoration: none;
}
.bh-manage:hover {
  background: var(--raised, #1c2933);
}
.bh-manage:focus-visible {
  outline: 2px solid var(--focus, #72dfb1);
  outline-offset: 2px;
}

.bh-track-nums {
  display: flex;
  align-items: baseline;
  gap: 10px;
  font-variant-numeric: tabular-nums;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
}
.bh-num-main {
  font-size: 44px;
  line-height: 1.1;
  font-weight: 700;
  color: var(--ink, #edf4f7);
}
.bh-num-sep {
  font-size: 26px;
  color: var(--muted, #88a1af);
}
.bh-num-sub {
  font-size: 26px;
  line-height: 1.1;
  font-weight: 600;
  color: var(--secondary, #adbdca);
}
.bh-cap {
  margin-top: 8px;
  font-size: 12px;
  color: var(--muted, #88a1af);
}
.bh-cap-warn {
  color: var(--warning, #ffcb79);
}

.bh-scale {
  margin-top: 14px;
  height: 10px;
  border-radius: 5px;
  background: var(--raised, #1c2933);
  overflow: hidden;
}
.bh-scale-fill {
  height: 100%;
  border-radius: 5px;
  background: var(--accent, #72dfb1);
}

/* 查询配额 */
.bh-ts {
  font-size: 12px;
  color: var(--muted, #88a1af);
  font-variant-numeric: tabular-nums;
}
.bh-cap-row {
  margin: 0 0 12px;
}
.bh-stale {
  display: inline-block;
  margin-left: 8px;
  padding: 1px 8px;
  border: 1px solid var(--warning, #ffcb79);
  border-radius: 6px;
  color: var(--warning, #ffcb79);
  font-size: 11px;
}
.bh-qrow {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid var(--control-line, #698391);
}
.bh-qrow:last-child {
  border-bottom: none;
}
.bh-q-label {
  width: 72px;
  flex-shrink: 0;
  font-size: 13px;
  color: var(--secondary, #adbdca);
}
.bh-q-val {
  width: 96px;
  flex-shrink: 0;
  font-size: 16px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
  color: var(--ink, #edf4f7);
}
.bh-q-dim {
  font-size: 12px;
  font-weight: 400;
  color: var(--muted, #88a1af);
}
.bh-q-track {
  flex: 1;
  height: 6px;
  border-radius: 3px;
  background: var(--raised, #1c2933);
  overflow: hidden;
}
.bh-q-fill {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: var(--accent, #72dfb1);
}
.bh-q-fill.warn {
  background: var(--warning, #ffcb79);
}
.bh-q-fill.crit {
  background: var(--danger, #ff8f91);
}
.bh-q-val.warn {
  color: var(--warning, #ffcb79);
}
.bh-q-val.crit {
  color: var(--danger, #ff8f91);
}
.bh-q-noscale {
  flex: 1;
  font-size: 12px;
  color: var(--muted, #88a1af);
}

/* 快捷入口 */
.bh-links {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}
.bh-link {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 44px;
  padding: 0 16px;
  background: var(--surface, #151d25);
  border: 1px solid var(--control-line, #698391);
  border-radius: 8px;
  color: var(--ink, #edf4f7);
  font-size: 14px;
  text-decoration: none;
}
.bh-link:hover {
  background: var(--raised, #1c2933);
}
.bh-link:focus-visible {
  outline: 2px solid var(--focus, #72dfb1);
  outline-offset: 2px;
}
.bh-link-arr {
  color: var(--accent, #72dfb1);
}

/* 次要信息 */
.bh-lower {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}
.bh-pi-row {
  display: flex;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid var(--control-line, #698391);
  font-size: 14px;
  line-height: 1.55;
}
.bh-pi-row:last-child {
  border-bottom: none;
}
.bh-pi-k {
  width: 52px;
  flex-shrink: 0;
  color: var(--muted, #88a1af);
}
.bh-pi-v {
  color: var(--ink, #edf4f7);
  word-break: break-all;
  font-variant-numeric: tabular-nums;
}

.bh-sys {
  margin: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 20px;
}
.bh-sys-wide {
  grid-column: 1 / -1;
}
.bh-sys-cell {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid var(--control-line, #698391);
}
.bh-sys-cell dt {
  font-size: 13px;
  color: var(--secondary, #adbdca);
}
.bh-sys-val {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
  color: var(--ink, #edf4f7);
  text-align: right;
  word-break: break-all;
}

.bh-ph {
  padding: 12px 0;
  font-size: 13px;
  color: var(--muted, #88a1af);
}
.bh-ph-warn {
  color: var(--warning, #ffcb79);
}

/* 一次性短入场；减动直接到终态 */
@media (prefers-reduced-motion: no-preference) {
  .bh-card,
  .bh-link {
    animation: bh-in 0.24s ease-out both;
  }
  @keyframes bh-in {
    from {
      opacity: 0;
      transform: translateY(4px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }
}

@media (max-width: 900px) {
  .hq {
    padding: 16px;
  }
  .bh-page-title {
    margin-bottom: 16px;
    font-size: 20px;
  }
  .bh-hero,
  .bh-lower {
    grid-template-columns: 1fr;
    gap: 16px;
    margin-bottom: 16px;
  }
  .bh-hero {
    margin-bottom: 16px;
  }
  .bh-links {
    flex-direction: column;
    gap: 8px;
    margin-bottom: 16px;
  }
  .bh-hd {
    padding: 12px 16px;
  }
  .bh-bd {
    padding: 12px 16px 16px;
  }
  .bh-num-main {
    font-size: 36px;
  }
  .bh-num-sub,
  .bh-num-sep {
    font-size: 22px;
  }
  .bh-q-label {
    width: 64px;
  }
  .bh-q-val {
    width: auto;
    min-width: 84px;
  }
}
</style>
