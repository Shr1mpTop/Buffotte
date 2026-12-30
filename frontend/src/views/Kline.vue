<template>
  <div class="market-page">
    <!-- 主读数：最新指数 / 日变动 / 昨日 同组，量额振幅单行 -->
    <section class="mk-read" aria-label="大盘读数">
      <template v-for="s in statsCards" :key="s.key">
        <div v-if="s.key === 'price'" class="mk-main">
          <span class="mk-label">{{ s.label }}</span>
          <span class="mk-price" :class="s.class">{{ s.value }}</span>
        </div>
        <div v-else-if="s.key === 'change'" class="mk-changewrap">
          <span class="mk-label">{{ s.label }}</span>
          <span class="mk-change" :class="s.class">{{ s.value }}</span>
          <span class="mk-prev" v-if="s.sub">{{ s.sub }}</span>
        </div>
      </template>
      <div class="mk-side">
        <template v-for="s in statsCards" :key="s.key">
          <span
            v-if="s.key === 'volume' || s.key === 'turnover' || s.key === 'amplitude'"
            class="mk-side-item"
          >
            <span class="mk-side-k">{{ s.label }}</span>
            <span class="mk-side-v">{{ s.value }}</span>
          </span>
        </template>
      </div>
    </section>

    <!-- K线主图：标题独行，开关整块热区 -->
    <section class="kline-panel" aria-label="CS2 大盘指数主图">
      <div class="kline-head">
        <h2 class="kh-title">CS2 大盘指数</h2>
        <div class="kline-controls">
          <label class="switch" for="kline-pred">
            <input
              type="checkbox"
              id="kline-pred"
              v-model="showPrediction"
              @change="updateChart"
            >
            <span class="slider round" aria-hidden="true"></span>
            <span class="sw-txt">预测</span>
          </label>
          <label class="switch" for="kline-conf">
            <input
              type="checkbox"
              id="kline-conf"
              v-model="showConfidence"
              @change="updateChart"
              :disabled="!showPrediction"
            >
            <span class="slider round" aria-hidden="true"></span>
            <span class="sw-txt">置信区间</span>
          </label>
        </div>
      </div>
      <div ref="chart" class="chart"></div>
    </section>

    <!-- 底部三列看板 -->
    <div ref="bottomPanel" class="bottom-grid">
      <!-- 迷你趋势图 -->
      <div class="panel-card">
        <div class="pc-hd"><span class="pc-dot"></span>7日走势</div>
        <div ref="miniChart" class="mini-chart"></div>
      </div>

      <!-- LLM 大盘分析 -->
      <div class="panel-card analysis-card">
        <div class="pc-hd">
          <span class="pc-dot"></span>AI 大盘分析
          <span class="analysis-date" v-if="analysisDate">{{ analysisDate }}</span>
        </div>
        <div class="analysis-body" v-if="marketAnalysis">
          <div class="analysis-text" v-html="renderedAnalysis"></div>
        </div>
        <div class="analysis-empty" v-else>
          <div class="empty-icon">🤖</div>
          <div>暂无AI分析数据</div>
        </div>
      </div>

      <!-- 数据分析看板 -->
      <div class="panel-card">
        <div class="pc-hd"><span class="pc-dot"></span>数据分析</div>
        <div class="data-rows" v-if="dataMetrics">
          <div class="dr" v-for="m in dataMetrics" :key="m.label">
            <span class="dr-k">{{ m.label }}</span>
            <span class="dr-v" :class="m.class">{{ m.value }}</span>
          </div>
        </div>
        <div class="analysis-empty" v-else>
          <div class="empty-icon">📊</div>
          <div>等待数据加载</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, shallowRef, reactive, computed, onMounted, onUnmounted, nextTick, watch } from 'vue';
import * as echarts from 'echarts/core';
import {
  TitleComponent, TooltipComponent, LegendComponent, GridComponent,
  DataZoomComponent, MarkPointComponent, MarkLineComponent
} from 'echarts/components';
import { CandlestickChart, LineChart, BarChart } from 'echarts/charts';
import { CanvasRenderer } from 'echarts/renderers';
import { client } from '../services/api.js';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

echarts.use([
  TitleComponent, TooltipComponent, LegendComponent, GridComponent,
  DataZoomComponent, MarkPointComponent, MarkLineComponent,
  CandlestickChart, LineChart, BarChart, CanvasRenderer
]);

// Refs
const chart = ref(null);
const miniChart = ref(null);
const myChart = shallowRef(null);
const myMiniChart = shallowRef(null);

// State
const showPrediction = ref(true);
const showConfidence = ref(true);
const marketAnalysis = ref('');
const analysisDate = ref(null);
const allData = ref({ historical: [], prediction: [] });
let pollTimer = null;

// Colors
const upColor = '#00ff00';
const downColor = '#ff0000';

// --- Core metrics ---
const latestData = ref(null);
const prevData = ref(null);

const statsCards = computed(() => {
  const ld = latestData.value;
  if (!ld) return [
    { label: '最新指数', value: '--', key: 'price' },
    { label: '日涨跌幅', value: '--', key: 'change' },
    { label: '成交量', value: '--', key: 'volume' },
    { label: '成交额', value: '--', key: 'turnover' },
    { label: '振幅', value: '--', key: 'amplitude' },
  ];
  const pd = prevData.value;
  const change = pd ? ((ld.close - pd.close) / pd.close * 100) : 0;
  const amplitude = ld.open > 0 ? ((ld.high - ld.low) / ld.open * 100) : 0;
  const cls = change >= 0 ? 'up' : 'down';
  return [
    { label: '最新指数', value: ld.close.toFixed(2), key: 'price', class: cls },
    { label: '日涨跌幅', value: `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`, key: 'change', class: cls, sub: pd ? `昨日 ${pd.close.toFixed(2)}` : '' },
    { label: '成交量', value: ld.volume.toLocaleString(), key: 'volume' },
    { label: '成交额', value: formatTurnover(ld.turnover), key: 'turnover' },
    { label: '振幅', value: `${amplitude.toFixed(2)}%`, key: 'amplitude' },
  ];
});

const dataMetrics = computed(() => {
  const hist = allData.value.historical;
  if (!hist || hist.length < 2) return null;
  const closes = hist.map(h => h.close);
  const volumes = hist.map(h => h.volume);
  const last30 = hist.slice(-30);
  const last30closes = last30.map(h => h.close);
  const avg30 = last30closes.reduce((a, b) => a + b, 0) / last30closes.length;
  const avgVol = volumes.slice(-30).reduce((a, b) => a + b, 0) / 30;
  const high = Math.max(...closes);
  const low = Math.min(...closes);

  const pred = allData.value.prediction;
  let predInfo = '--';
  let predClass = '';
  if (pred && pred.length > 0) {
    const nextP = pred[0].predicted_close_price;
    const currentClose = closes[closes.length - 1];
    const pct = ((nextP - currentClose) / currentClose * 100);
    predInfo = `${nextP.toFixed(2)} (${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%)`;
    predClass = pct >= 0 ? 'up' : 'down';
  }

  return [
    { label: '30日均价', value: avg30.toFixed(2) },
    { label: '历史最高', value: high.toFixed(2) },
    { label: '历史最低', value: low.toFixed(2) },
    { label: '30日均量', value: Math.round(avgVol).toLocaleString() },
    { label: '数据点数', value: hist.length.toLocaleString() },
    { label: '预测明日', value: predInfo, class: predClass },
  ];
});

const renderedAnalysis = computed(() => {
  if (!marketAnalysis.value) return '';
  return DOMPurify.sanitize(marked(marketAnalysis.value));
});

// --- Helpers ---
function formatTurnover(val) {
  if (val >= 1e8) return (val / 1e8).toFixed(2) + '亿';
  if (val >= 1e4) return (val / 1e4).toFixed(2) + '万';
  return val.toFixed(2);
}

// --- Chart functions ---
function splitData(rawData) {
  let categoryData = [], values = [], volumes = [];
  for (let i = 0; i < rawData.length; i++) {
    categoryData.push(new Date(rawData[i].timestamp * 1000).toLocaleDateString());
    values.push([rawData[i].open, rawData[i].close, rawData[i].low, rawData[i].high]);
    volumes.push([i, rawData[i].volume, rawData[i].open > rawData[i].close ? 1 : -1]);
  }
  return { categoryData, values, volumes };
}

function calculateMA(dayCount, data) {
  let result = [];
  for (let i = 0; i < data.length; i++) {
    if (i < dayCount) { result.push('-'); continue; }
    let sum = 0;
    for (let j = 0; j < dayCount; j++) sum += data[i - j][1];
    result.push((sum / dayCount).toFixed(2));
  }
  return result;
}

function processPredictionData(predictionRaw) {
  const predictionLine = [], confidenceArea = [];
  predictionRaw.forEach(p => {
    const date = new Date(p.timestamp * 1000).toLocaleDateString();
    const price = p.predicted_close_price;
    const std = p.rolling_std_7;
    predictionLine.push([date, price]);
    if (std !== null) confidenceArea.push([date, price - 1.96 * std, price + 1.96 * std]);
  });
  return { predictionLine, confidenceArea };
}

function updateChart() {
  if (!myChart.value || !allData.value.historical) return;
  const { categoryData, values } = splitData(allData.value.historical);
  const { predictionLine, confidenceArea } = processPredictionData(allData.value.prediction || []);

  const combinedCategoryData = [...categoryData];
  predictionLine.forEach(p => {
    if (!combinedCategoryData.includes(p[0])) combinedCategoryData.push(p[0]);
  });

  const series = [
    {
      name: 'Daily K', type: 'candlestick', data: values,
      itemStyle: { color: upColor, color0: downColor, borderColor: upColor, borderColor0: downColor }
    },
    { name: 'MA5', type: 'line', data: calculateMA(5, values), smooth: true, lineStyle: { opacity: 0.5 } },
    { name: 'MA10', type: 'line', data: calculateMA(10, values), smooth: true, lineStyle: { opacity: 0.5 } }
  ];

  if (showPrediction.value) {
    series.push({
      name: 'Prediction', type: 'line', data: predictionLine, smooth: true, symbol: 'none',
      lineStyle: { color: '#00ffff', width: 2, type: 'dashed' }
    });
    if (showConfidence.value) {
      series.push({
        name: 'Confidence Interval', type: 'line',
        data: confidenceArea.map(d => [d[0], d[1]]),
        lineStyle: { opacity: 0 }, stack: 'confidence', symbol: 'none'
      });
      series.push({
        name: 'Confidence Interval', type: 'line',
        data: confidenceArea.map(d => [d[0], d[2] - d[1]]),
        lineStyle: { opacity: 0 }, areaStyle: { color: 'rgba(0,255,255,0.2)' },
        stack: 'confidence', symbol: 'none'
      });
    }
  }

  myChart.value.setOption({
    backgroundColor: 'transparent',
    title: { text: '', show: false },
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' }, backgroundColor: 'rgba(0,0,0,0.9)', borderColor: '#00ff41', textStyle: { color: '#00ff41' } },
    legend: {
      data: ['Daily K', 'MA5', 'MA10', 'Prediction', 'Confidence Interval'],
      top: '4%', textStyle: { color: '#aaa', fontSize: 11 }, inactiveColor: '#444',
      selected: { 'Prediction': showPrediction.value, 'Confidence Interval': showPrediction.value && showConfidence.value }
    },
    grid: { left: '8%', right: '8%', bottom: '18%', top: '12%' },
    xAxis: {
      type: 'category', data: combinedCategoryData, scale: true, boundaryGap: false,
      axisLine: { lineStyle: { color: '#333' } }, splitLine: { show: false },
      axisLabel: { color: '#666', fontSize: 10 }
    },
    yAxis: {
      scale: true,
      splitArea: { show: true, areaStyle: { color: ['rgba(0,255,65,0.02)', 'rgba(0,255,65,0.04)'] } },
      axisLine: { lineStyle: { color: '#333' } }, axisLabel: { color: '#00ff41', fontSize: 10 },
      splitLine: { lineStyle: { color: 'rgba(0,255,65,0.08)' } }
    },
    dataZoom: [
      { type: 'inside', start: 70, end: 100 },
      { show: true, type: 'slider', top: '92%', start: 70, end: 100, height: 20,
        borderColor: '#333', fillerColor: 'rgba(0,255,65,0.1)', handleStyle: { color: '#00ff41' } }
    ],
    series
  });

  // Update mini chart
  updateMiniChart(allData.value.historical);
}

function updateMiniChart(hist) {
  if (!myMiniChart.value || !hist || hist.length < 2) return;
  const last7 = hist.slice(-7);
  const dates = last7.map(h => new Date(h.timestamp * 1000).toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' }));
  const closes = last7.map(h => h.close);

  myMiniChart.value.setOption({
    backgroundColor: 'transparent',
    grid: { left: 0, right: 0, top: 10, bottom: 20 },
    xAxis: { type: 'category', data: dates, axisLine: { show: false }, axisLabel: { color: '#555', fontSize: 9 }, axisTick: { show: false } },
    yAxis: { show: false, scale: true },
    series: [{
      type: 'line', data: closes, smooth: true, symbol: 'circle', symbolSize: 4,
      lineStyle: { color: '#00ff41', width: 2 },
      itemStyle: { color: '#00ff41' },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [
        { offset: 0, color: 'rgba(0,255,65,0.3)' }, { offset: 1, color: 'rgba(0,255,65,0)' }
      ]}}
    }]
  });
}

// --- Polling ---
async function fetchLatest() {
  try {
    const { data } = await client.get('/kline/latest', { timeout: 3000 });
    if (data.success && data.data) {
      const newLatest = data.data;
      if (!latestData.value || newLatest.timestamp !== latestData.value.timestamp) {
        prevData.value = latestData.value ? { ...latestData.value } : null;
        latestData.value = newLatest;
      }
    }
  } catch (e) { /* silent */ }
}

function startPolling() {
  pollTimer = setInterval(fetchLatest, 3000);
}

function stopPolling() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
}

// --- Lifecycle ---
onMounted(async () => {
  // Init main chart
  await nextTick();
  if (chart.value) {
    myChart.value = echarts.init(chart.value, 'dark');
    myChart.value.showLoading({ text: '加载数据...', color: '#00ff41', textColor: '#00ff41' });
  }
  if (miniChart.value) {
    myMiniChart.value = echarts.init(miniChart.value, 'dark');
  }

  // Fetch all data in parallel
  const [chartRes, analysisRes] = await Promise.all([
    client.get('/kline/chart-data'),
    client.get('/kline/market-analysis')
  ]);

  allData.value = chartRes.data;
  if (myChart.value) { myChart.value.hideLoading(); }
  updateChart();

  // Set latest/prev from historical
  if (allData.value.historical && allData.value.historical.length >= 2) {
    const hist = allData.value.historical;
    latestData.value = hist[hist.length - 1];
    prevData.value = hist[hist.length - 2];
  }

  // Market analysis
  if (analysisRes.data?.success) {
    marketAnalysis.value = analysisRes.data.analysis || '';
    analysisDate.value = analysisRes.data.date || null;
  }

  // Start polling
  fetchLatest();
  startPolling();

  // Visibility change
  document.addEventListener('visibilitychange', handleVisibility);
  window.addEventListener('resize', handleResize);
});

onUnmounted(() => {
  stopPolling();
  if (myChart.value) myChart.value.dispose();
  if (myMiniChart.value) myMiniChart.value.dispose();
  document.removeEventListener('visibilitychange', handleVisibility);
  window.removeEventListener('resize', handleResize);
});

function handleVisibility() {
  if (document.hidden) stopPolling();
  else startPolling();
}

function handleResize() {
  myChart.value?.resize();
  myMiniChart.value?.resize();
}

watch([showPrediction, showConfidence], () => {
  if (!showPrediction.value) showConfidence.value = false;
  updateChart();
});
</script>

<style scoped>
/* === Base === */
.market-page {
  width: 100%; min-height: 100vh;
  color: var(--ink, #edf4f7);
  font-family: system-ui, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  position: relative; overflow-x: hidden;
  padding: 24px; box-sizing: border-box;
  max-width: 1240px;
}

/* === 主读数 === */
.mk-read {
  display: flex; flex-wrap: wrap; align-items: flex-end;
  gap: 8px 28px; margin-bottom: 20px;
}
.mk-main { display: flex; align-items: baseline; gap: 12px; }
.mk-label {
  font-size: 12px; color: var(--muted, #88a1af);
}
.mk-price {
  font-size: 40px; line-height: 1.1; font-weight: 700;
  font-variant-numeric: tabular-nums;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
  color: var(--ink, #edf4f7);
}
.mk-changewrap { display: flex; align-items: baseline; gap: 8px; }
.mk-change {
  font-size: 20px; font-weight: 700;
  font-variant-numeric: tabular-nums;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
}
.mk-prev {
  font-size: 12px; color: var(--muted, #88a1af);
  font-variant-numeric: tabular-nums;
}
.mk-side {
  display: flex; flex-wrap: wrap; align-items: baseline;
  gap: 6px 20px; margin-left: auto;
}
.mk-side-item { display: flex; align-items: baseline; gap: 6px; }
.mk-side-k { font-size: 12px; color: var(--muted, #88a1af); }
.mk-side-v {
  font-size: 14px; font-weight: 600; color: var(--ink, #edf4f7);
  font-variant-numeric: tabular-nums;
  font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
}
.mk-price.up, .mk-change.up { color: var(--accent, #72dfb1); }
.mk-price.down, .mk-change.down { color: var(--danger, #ff8f91); }

/* === K-line Panel === */
.kline-panel {
  background: var(--surface, #151d25);
  border: 1px solid var(--control-line, #698391); border-radius: 12px;
  padding: 16px; margin-bottom: 16px;
}
.kline-head {
  display: flex; justify-content: space-between; align-items: center;
  gap: 8px 16px; flex-wrap: wrap; margin-bottom: 8px;
}
.kh-title {
  margin: 0; color: var(--ink, #edf4f7); font-size: 18px; font-weight: 700;
}
.kline-controls { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
.switch {
  position: relative; display: inline-flex; align-items: center; gap: 10px;
  min-height: 44px; min-width: 44px; padding: 0 4px; cursor: pointer;
  color: var(--secondary, #adbdca); font-size: 14px;
}
.switch input {
  position: absolute; inset: 0; width: 100%; height: 100%;
  opacity: 0; margin: 0; cursor: pointer;
}
.switch input:disabled { cursor: not-allowed; }
.slider {
  position: relative; flex-shrink: 0; width: 40px; height: 20px;
  background-color: var(--raised, #1c2933); border: 1px solid var(--control-line, #698391);
  border-radius: 20px; transition: background-color 0.15s; box-sizing: border-box;
}
.slider:before {
  position: absolute; content: ""; height: 14px; width: 14px; left: 2px; top: 2px;
  background-color: var(--secondary, #adbdca); border-radius: 50%; transition: transform 0.15s;
}
input:checked + .slider { background-color: var(--accent, #72dfb1); border-color: var(--accent, #72dfb1); }
input:checked + .slider:before { transform: translateX(20px); background-color: var(--bg, #0f151b); }
input:disabled + .slider { background-color: var(--raised, #1c2933); border-color: var(--control-line, #698391); opacity: 0.5; cursor: not-allowed; }
.switch input:focus-visible + .slider {
  outline: 2px solid var(--focus, #72dfb1); outline-offset: 2px;
}
.slider.round { border-radius: 20px; }
.slider.round:before { border-radius: 50%; }
.chart { width: 100%; height: 420px; }

/* === Bottom Grid === */
.bottom-grid {
  display: grid; grid-template-columns: 1fr 1.5fr 1fr; gap: 12px;
}
.panel-card {
  background: var(--surface, #151d25); border: 1px solid var(--control-line, #698391); border-radius: 12px;
  padding: 16px; display: flex; flex-direction: column;
}
.pc-hd {
  font-size: 13px; color: var(--ink, #edf4f7); margin-bottom: 12px;
  padding-bottom: 8px; border-bottom: 1px solid var(--control-line, #698391);
  display: flex; align-items: center; gap: 8px; font-weight: 600;
}
.pc-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent, #72dfb1); display: inline-block; }
.analysis-date { margin-left: auto; font-size: 11px; color: var(--muted, #88a1af); font-weight: 400; }
.mini-chart { width: 100%; height: 120px; flex: 1; }

/* Analysis card */
.analysis-body { flex: 1; overflow-y: auto; }
.analysis-text { font-size: 13px; line-height: 1.8; color: var(--secondary, #adbdca); }
.analysis-text :deep(h1), .analysis-text :deep(h2), .analysis-text :deep(h3) { color: var(--ink, #edf4f7); font-size: 14px; margin: 8px 0 4px; }
.analysis-text :deep(p) { margin: 4px 0; }
.analysis-text :deep(strong) { color: var(--ink, #edf4f7); }
.analysis-empty { flex: 1; display: flex; flex-direction: column; justify-content: center; align-items: center; color: var(--muted, #88a1af); gap: 8px; }
.empty-icon { font-size: 32px; opacity: 0.5; }

/* Data metrics */
.data-rows { display: flex; flex-direction: column; gap: 8px; }
.dr { display: flex; justify-content: space-between; align-items: center; padding: 6px 0; border-bottom: 1px solid var(--control-line, #698391); }
.dr:last-child { border-bottom: none; }
.dr-k { color: var(--muted, #88a1af); font-size: 12px; }
.dr-v { color: var(--ink, #edf4f7); font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums; }
.dr-v.up { color: var(--accent, #72dfb1); }
.dr-v.down { color: var(--danger, #ff8f91); }

/* === Responsive === */
@media (max-width: 900px) {
  .market-page { padding: 16px; }
  .bottom-grid { grid-template-columns: 1fr; }
}
@media (max-width: 600px) {
  .kline-head { flex-direction: column; align-items: flex-start; }
  .kline-controls { width: 100%; }
  .chart { height: 300px; }
  .mk-side { margin-left: 0; }
}
</style>
