# Buffotte 项目归档说明

> **状态：已终止归档（不再开发、不再部署、不再维护）**
> 归档日期：2026-12-30　归档人：初级程序员（zai-coding-cn/glm-5.3-flash，Orca worker）
> 决策：owner 于 2026-12-30 决定终止 buffotte 项目（维护价值低）。本文件为最终归档记录，本仓库此后只读保存。

## 1. 归档原因

owner 2026-12-30 决定终止 Buffotte（CS2 饰品市场分析平台）项目，判定继续投入价值低。本次归档仅做「最新源码入库 + 归档说明」，**不部署、不改手机生产、不做任何功能改动**；第一批改进（A1/A2/B1/B2+B1a）的成果以源码形式存档，未上线。

## 2. 当前线上版本（归档时点，只读核对）

- 位置：小米11Pro 手机 `192.168.0.104:4000`（公网 `buffotte.zhili-he.top` → CF → apex cloudflared → 手机 nginx-buffotte → FastAPI :8000）；前端 dist 在手机 `/root/Buffotte/frontend/dist`，代码 `/root/Buffotte`，数据库 MariaDB `buffotte`。
- 线上前端 dist = **2026-10-18 22:35 基线构建**（assets：`index-D5gjSBsa.js`、`index-DfI9idse.css`、`Tracking-D5Zn3clU.js`、`Tracking-CvnSRGW3.css`、`TradeNotes-Fj2Q2zJ-.js`、`TradeNotes-CH2KO7Rs.css`、`favicon-C5HjWzXh.ico` 共 7 件；index.html 仍引用 Google Fonts 外链，apple-touch-icon 已上线）。
- 归档时只读核验：`GET http://192.168.0.104:4000/` → HTTP 200，dist/index.html 引用上述旧资产（证据 `E:\github\.frontend-taste\stage-6\evidence\buffotte-archive\phone\`）。
- **线上未切到 merge-01/merge-02**：第一批改进全部停留在隔离构建与验证阶段，从未部署到手机。

## 3. 最新源码 = merge-02（本次归档入库）

第一批 UI 改进合片结果 **merge-02 = A1 + A2 + B1 + B2 + B1a**，全部前端源码已落仓库 `frontend/`（本次提交），源码 SHA-256 与证据区 `measure\merged-file-hashes.json` / merge-02 REPORT §2 逐字一致：

| 文件 | 归属 | 内容 |
|---|---|---|
| `src/style.css`、`src/App.vue`、`src/components/Toast.vue`、`src/views/Login.vue`、`src/views/Register.vue`、`index.html` | A1 | 全局设计 token 重写、登录/注册页改造、删除 H9 字体外链 |
| `src/components/Sidebar.vue`、`src/layouts/MainLayout.vue` | A2 | 侧栏/顶栏响应式重构（≤900px 收进汉堡菜单） |
| `src/views/Home.vue` | B1+B1a | 首页重写（含配额展示）；B1a = fetchQuota 收到 200 且 `success=false` 时置 `quotaFailed=true`（+2 行，不再「一直读取中」） |
| `src/views/Kline.vue` | B2 | 市场页图表/控件触控改造 |

- 合片验证：merge-01/merge-02 全套合成夹具通过（auth-proof 四档、playback 22 组 readsSame、extra 定向、merge-extra A+B 同屏，write=0），构建 686 模块退出码 0。见证据区 REPORT。
- 其余文件（Items/NewsView/SkinsView/Tracking/TradeNotes、BootAnimation 等）与上一版一致未动；`BootAnimation.vue` 文件保留但已不被导入（B1 装项）。

## 4. 构建方式（若将来需要重建）

```bash
cd frontend
npm run build        # vite build → dist/
```

- `node_modules` 已归档在证据区 `E:\github\.frontend-taste\stage-6\evidence\next-pages\buffotte-merge-02\work\node_modules\`，复制回 `frontend/` 即可**离线构建**（merge-01/02 即用它构建，无需 npm install）。
- `frontend/dist/` 被 `.gitignore` 忽略，不入库。

## 5. 恢复/部署（仅档案记录，不安排执行）

若将来真要上线本源码：按 merge-02 REPORT §6 口径发布 dist 到手机 `/root/Buffotte/frontend/dist`——新哈希五件（index.html、index-yTXGamtu.js、index-DPeVG7Wy.css、Tracking-DDmy-apa.js、TradeNotes-BPu0sw68.js）资源先行，旧懒加载块保留覆盖旧会话，HTML 最后原子替换，失败整组恢复。手机运维细节见 skill `m11p-server` 与 `E:\github\运维手册.md`。**项目已终止，此节仅为档案。**

## 6. 已废止的第二批项（全部未做，随归档废止）

- **A3/B01**：物品清单 `/items` 与 `/tracking` 选择/取消追踪触控分离（旧按钮 ~23×23 过小）
- **B3/B02**：NewsView/SkinsView 字体去外链 + 详情页键盘路径
- **B4/B03**：TradeNotes 账本行内删除/买卖方向触控边界
- **B04**：市场初读 503 中断初始化的恢复处理
- **V05**：merge 后 4000/公网/真机三端集成核验

## 7. 证据位置

- 改进过程全证据：`E:\github\.frontend-taste\stage-6\evidence\next-pages\`（`buffotte-design-*`、`buffotte-impl-A/B`、`buffotte-merge-01/02`、`buffotte-review-01`、`design-05-BACKLOG`）
- 本次归档过程证据：`E:\github\.frontend-taste\stage-6\evidence\buffotte-archive\`（改动前备份 before\、源码对比、落库清单、手机线上对比、推送输出）
- 归档总记录（仓库外）：`E:\github\buffotte-归档记录.md`

## 8. 归档时工作树处置说明

- `frontend/index.html` 的 `apple-touch-icon` 链接行（2026-10-22 iOS 主屏图标修复，当时未提交）随本次归档一并入库。
- `scripts/*.sh` 5 个文件仅 exec 位变化（100755→100644，内容与 HEAD 逐字节相同，系 Windows 文件复制所致），不提交；本机以 `core.filemode=false` 忽略模式噪音。
- `frontend/public/apple-touch-icon.png` 原为未跟踪文件，随本次归档入库。

## 9. 服务拓扑备忘（归档时点）

- 手机 supervisord 程序：`mariadb` / `buffotte` / `bufftracker` / `nginx-buffotte`（conf：`/etc/supervisor/conf.d/buffotte-stack.conf`）；采集入口为 buff-tracker collector v2.2（:8001，快照 02/08/14/20:10、SteamDT 批量 08:10、指数结算 23:50、周一 base 同步）。
- 后端 `.env` 在手机 `/root/Buffotte/.env`（密钥未动）。

## 10. GitHub 远端状态与本地保存（归档时点实测）

- **GitHub 远端仓库 `Shr1mpTop/Buffotte` 已由 owner 于 2026-11-18 归档为 read-only**（仓库页横幅原文：`This repository was archived by the owner on Nov 18, 2026. It is now read-only.`）。因此本次归档的源码提交**无法推送**：`git push origin main` 返回 `remote: This repository was archived so it is read-only.` + `fatal: ... 403`（远端停留在 `dbc7c28`）。
- 最新源码（merge-02）在本地保存于：
  - 本仓库本地 commit（main 分支，见 `git log`，本次归档提交及其补记）；
  - git bundle 完整备份：`E:\github\.frontend-taste\stage-6\evidence\buffotte-archive\buffotte-main-*.bundle`（含完整历史，`git clone <bundle>` 或 `git fetch <bundle> main` 可恢复）。
- `gh` CLI token 已失效（HTTP 401 Bad credentials），无法做任何远端仓库操作；远端归档/解除归档均为 owner 决定，本次归档不绕过、不改动远端状态。
