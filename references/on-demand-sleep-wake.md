# 按需睡醒：OrzMCLobby 等待屋（测试服当前入口架构，2026-12-14 权威）

老板的原话：**「玩家在没有服务器启动时会进入等待屋，服务器启动后会自动加入，并在无玩家在线时自动停服」**。
本文是这套机制的真源说明：拓扑、真值位置、日志口径、排障顺序、以及「哪些旧结论已失效」。
旧的大厅（Hub / NanoLimbo 实例）方案已于 2026-12-14 退役 —— 见 `lobby-hub-topology.md` 顶部横幅。

## 1. 拓扑（当前实测形状）

```
玩家（Java / 基岩 Geyser / 网页 Eaglercraft）
        │ 25565/tcp · 19132/tcp+udp
        ▼
orzmc-velocity（容器，常驻；autoStart=true autoRestart=true）
   ├─ OrzMCLobby 1.5.0  ← 等待屋 + 启停决策（本文主角）
   ├─ LimboAPI 1.2.0-lightfix  ← 等待屋的虚拟世界底座（缺它就没有等待屋）
   ├─ Geyser-Velocity · EaglerXServer · ViaVersion/ViaBackwards/ViaRewind
   │
   ├─ [servers] paper  → MCSM 实例 PaperMC（716c2f…，无宿主端口）
   └─ [servers] folia  → MCSM 实例 FoliaMC（8A932D…，无宿主端口）
```

- **只有 velocity 常驻**；paper/folia 平时是 `status=0`（睡着的容器），由等待屋按需 `open`。
- `velocity.toml` 的 `try = ["paper"]`（只一个）：进服先按 paper 判定是否醒着。
- 后端实例**不发布宿主端口**（`docker.ports` 里 paper 只有 `24454/udp` 语音、folia 为空），换乘只走代理 `/server`。
- 三实例 `eventTask`：`autoStart=true`（daemon/宿主重启后会被拉起一次）、`autoRestart=false`（不回魂掩盖故障）、velocity `autoRestart=true`。

## 2. 三个真值位置（改配置只改这三处）

| 位置 | 内容 |
|:--|:--|
| `InstanceData/e09d9243…/plugins/orzmclobby/config.yml` | 等待屋外观、目标服列表、空载阈值、唤醒/休眠动作、并发参数 |
| 同目录 `plugins/orzmclobby/secrets.yml` | `panelKey`（面板 apikey，供 `${secret:panelKey}` 展开；**永不进聊天/日志**） |
| `InstanceData/<uuid>/InstanceConfig` → 面板 API | 实例本身的启停由面板管，lobby 只发 HTTP |

当前配置要点（`config.yml` 非注释原文，2026-12-14）：

```yaml
enabled: true
targetServer: paper          # 登录先按 paper 判定
waitingRoomEnabled: true
waitingRoomMaxWaitSeconds: 900     # 最多等 15 分钟，超时踢出并提示「请稍后再试」
handoverNoticeMs: 1500             # 就绪→传送的预告延迟
handoverSound: "minecraft:block.note_block.bell"
handoverTitle: true
roomRadius: 16 / roomBaseY: 64 / roomWallHeight: 7   # 35×35×9 的石砖厅
targets:
  - server: paper   # 同样一份给 folia
    idle: { enabled: true, emptyMinutes: 5, minUptimeMinutes: 10, crashWake: true }
    wake:  { mode: http, method: POST, timeoutMs: 20000, url: "…/api/protected_instance/open?daemonId=…&apikey=${secret:panelKey}" }
    sleep: { mode: http, method: POST, timeoutMs: 20000, url: "…/api/protected_instance/stop?…" }
concurrency:
  handoverPerSecond: 2 / maxPendingPerTarget: 60
  wakeBackoffSeconds: [20, 40, 80] / wakeGraceSeconds: 30 / sleepCooldownSeconds: 60
  crashWakeWindowSeconds: 300 / crashWakeMaxPerWindow: 2
  tickMs: 250 / pingIntervalMs: 2000
```

**睡/醒的判据**：每 `pingIntervalMs` 探一次后端（`ServerPing`），`players` 为 0 且持续 `emptyMinutes`、
且启动已满 `minUptimeMinutes`、且距上次 sleep 超过 `sleepCooldownSeconds` → 发 sleep HTTP。
`minUptimeMinutes` 是防抖关键：面板 `open` 到玩家真进服之间没人，没有它就会「起来就睡」死循环。

## 3. 玩家看到的流程

| 时刻 | 玩家视角 | 日志（velocity `logs/latest.log`） |
|:--|:--|:--|
| 服睡着时进服 | 进石砖等待厅，BossBar 进度条「服务器还没上线，先在这里等一会儿」 | `[orzmclobby]: {} is waiting in the virtual waiting room for {}.` |
| 唤醒中 | ActionBar「正在唤醒 …（约 1–2 分钟）」；超过 3 次退避后提示「服务器唤醒超时，请稍后再试」 | `[paper] 唤醒目标服（第 {} 次尝试）：…` |
| 就绪 | 标题「服务器已就绪」+ 铃声，1.5s 后传送 | `[paper] 目标服已就绪，开始交接排队玩家（等待屋 {} / 切服 {}）` |
| 已在别的服，想切到睡着的服 | 拦下并提示「想切到 X，但它处于休眠：已拦下并请求唤醒」 | `{} 想切到 {}，但它处于休眠：已拦下并请求唤醒` |
| 服崩了被踢 | 提示「请重新连接：你会先进入等待厅」 | `[debug] {} kicked from {} (duringConnect={}), wake requested` |
| 空载 | — | `[paper] 空载 5 分钟，进入休眠：http POST …/protected_instance/stop…` |

## 4. 排障顺序（先看日志，再看配置，最后看面板）

1. `grep -E "orzmclobby|目标服|空载|唤醒" velocity/logs/latest.log | tail -30`
   —— 「空载 5 分钟，进入休眠」是**正常**，不要当故障；连续「唤醒失败/被拒绝」才是问题。
2. `[paper] 缺少密钥 panelKey：请写入 plugins/orzmclobby/secrets.yml` → secrets 丢了或键名不对（键名 = 占位里的名字，不带 `secret:` 前缀）。
3. `target 'x' 不在 velocity.toml 的 [servers] 里，跳过其启停策略` → 改名/删服后没同步 `[servers]`。
4. `[paper] 动作被拒绝（60 秒内只记一次）` / `动作暂未成功（可重试）` → 面板 4xx（apikey 失效 / daemonId 写错）或容器起不来；
   先验 apikey 可用（面板 `GET /api/instance` 200），再看 `docker ps -a` 里容器是否存在。
5. `崩溃唤醒熔断中（{} 秒内已唤醒 {} 次）` → 后端反复崩，熔断保护已生效；**别急着清熔断，先查后端 `latest.log` 的崩溃原因**。
6. 等待屋「建不起来」：日志出现 `limboapi plugin not found: waiting room disabled (auto-return still works).`
   或 `Failed to build the waiting room, falling back to auto-return only.` → LimboAPI 没装/版本不兼容/加载失败。
   **1.5.0 起已移除 `autoReturnEnabled/autoReturnPoll`（常驻大厅/自动回送）**，所以此时只剩「启停后端」能力，
   玩家进来会看到 `大厅暂时不可用，请稍后再试` —— 症状像「玩家连不上」，实质是 LimboAPI 挂了，先修插件依赖。

玩家侧核对：`/orzmclobby status`（权限 `orzmclobby.admin`）打印每个目标的 `players= / waiting= / pending= / wake= / sleep=` 与阶段（`SLEEPING / STARTING / AWAITING / DRAINING / READY`）；`/orzmclobby reload` 热读 config/secrets（会迁移排队中的玩家）。

## 5. 硬规则与坑

- **重启实例只走面板 `stop`/`open`**，禁 `docker restart`（daemon 会「纠正」并删容器）。
- **别为了让服常驻去关 idle**：`idle.enabled=false` 会让 24h 空跑，与老板要的「无人在线自动停服」相反。
- **别把 `emptyMinutes` 调到 0/1**：玩家在子服之间切换、退到菜单的几十秒会被判空载 → 反复睡醒抖动（有 `sleepCooldownSeconds` 但体验差）。
- `minUptimeMinutes` 必须 ≥ 面板启动耗时（本机 paper 冷启约 40–60s，含插件加载）；调小到 1 会出现「起→睡→起」。
- **巡检/报告里的 `status=0` 不算故障**；只有「运行中却长时间 0 人」才是休眠失效（`orzmc_selfcheck.py` §4 已按此判定）。
- 等待屋是 **LimboAPI 虚拟世界**，不落地磁盘、不占额外实例；hub 实例（`39f8c190…`）已删除，别再去找它。
- Eaglercraft/基岩玩家同样进等待屋（LimboAPI 在代理侧，与客户端无关）；基岩手柄无 BossBar 时只有 ActionBar 文案。

## 6. 历史：为什么淘汰 Hub 实例

| | Hub 实例（NanoLimbo，2026-11 前） | OrzMCLobby 等待屋（现在） |
|:--|:--|:--|
| 进程 | 多一个常驻 JVM（~100MB+） | 0（跑在 velocity 里） |
| 子服睡着时 | 玩家落大厅后**卡住，需要人手动点选** | 自动排队 + 自动唤醒 + 自动传送 |
| 空闲停服 | 需要外部脚本（没实现） | 插件内置判据 + 面板 HTTP |
| 配置面 | 大厅实例 + `[servers]` + 权限 | 一个 `config.yml` |
