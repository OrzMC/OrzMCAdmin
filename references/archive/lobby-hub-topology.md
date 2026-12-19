# 大厅（Hub）拓扑：先落大厅、再从大厅进各子服

> ⚠️ **2026-12-14 起本方案已退役**：测试服入口改为 **OrzMCLobby 1.5.0 + LimboAPI 等待屋**（跑在 velocity 里，自动唤醒/自动停服），Hub 实例（`39f8c190…`/NanoLimbo）已删除、`velocity.toml` 的 `try` 只剩 `["paper"]`。本文仅作**历史方案对照与成本口径**保留；现行架构见 `on-demand-sleep-wake`（orzmc 技能 `references/`）。

老板问「能不能先进大厅再进子服」「大厅要最小成本/最小占用、能用代理插件更好」时用本文。
**先出方案、不改动**：这类问题默认只读盘点 + 方案 + 拍板点，不动配置（老板会说「先出方案」）。
**A 方案（NanoLimbo）已在本机测试服落地并实测通过**，§7 是可直接照抄的执行清单。

## 1. 先判定现状（只读，四步够了）

```bash
# ① 代理的 servers / try（决定「落地进哪个服」的唯一真源）
#    $V = E:/orzmc/mcsmanager/daemon/data/InstanceData/e09d92431092412b940e1e77f307e946
grep -A12 '^\[servers\]' "$V/velocity.toml"; grep -nE '^try|^forced-hosts|^player-info-forwarding-mode' "$V/velocity.toml"
# ② 每个实例的真实开销：堆在 start.sh，限额在 InstanceConfig
cat <instance>/start.sh            # 认 -Xms/-Xmx，这才是「这个服吃多少」的真值
grep -oE '"memory"[^,]*|"docker"[^}]*' InstanceConfig/<uuid>.json
# ③ 实测占用（容器限额常远大于堆）
wsl -e docker stats --no-stream --format '{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}'
wsl -e free -m                     # WSL 侧可用量 = 加新服前唯一的容量依据
# ④ 世界体积（大厅要不要吃磁盘看这个）
du -sh <instance>/world
```

判定口径：**`[servers]` 里有几个后端 ≠ 有几个大厅**。名字叫 `lobby` 的条目常常就是主玩法服本体
（`try=["lobby"]` 让玩家直接落地主世界），此时「大厅」不存在，缺的是一个真大厅。

## 2. 换乘机制：一律用代理的 `/server`

- Velocity 内置 `/server <名字>`，**这就是现成的换乘链**，加大厅不需要任何新插件。
- ✅ **`velocity.command.server` 默认对所有人放行，不用装权限插件、不用配 LP**
  （本节原先写「只给最小权限」是多余的，实测非 OP 玩家直接可用）。
- 🔴 **别用 Paper 的 `transfer`/`/portal` 做大厅选服**：Paper `transfer` 只能指定 `host:port`，
  在单端口代理拓扑下它拿到的是代理公网地址而不是代理后面的子服名 → 要么绕开 Velocity 的
  MODERN forwarding 被子服拒绝，要么直接回环。玩家入口统一是代理，选服就走 `/server`
  （牌子/NPC/菜单最终也只是替玩家发这条命令）。
- 基岩（Geyser）与网页端（EaglercraftXServer）玩家同样吃 `/server`——命令在代理侧执行，与客户端无关。
- 新实例**不发布宿主端口**（只走 `orzmc_default` 内网、按容器名回源），对外暴露面仍是 25565 + 19132。

## 3. 三条路线的成本对照（选型的全部依据）

| | 新增进程 | 内存增量（实测） | 磁盘 | 能力边界 |
|:--|:--|:--|:--|:--|
| **A. NanoLimbo**（Netty 极轻 limbo 服务端） | +1 容器 | **实测 100 MiB**（`-Xms64M -Xmx160M` 限额 256M） | jar 5.2MB | 虚空落点 + 标题/actionbar/bossbar/tab/可点按钮；无方块、无实体、无插件；后端挂了可当兜底 |
| **B. Paper 虚空大厅实例** | +1 容器（Paper） | **+0.8~1.0GB** | <100MB（`level-type=flat` + `generate-structures=false`） | 完整世界：牌子/NPC/箱子 GUI/9×9 小平台，能看见别人走动 |
| **C. LimboAPI 纯代理插件** | **0** | +50~150MB（挤在 velocity 限额里） | 几 MB | 同 A 的静态平台；需要自研拦截/送回逻辑 → **已实现并跑通大部分链路，配方见 §9** |
| D. LOOHP/Limbo（支持 `.schem` 小岛建筑） | +1 容器 | +150~250MB | 小 | **单客户端版本**：26.3/26.4 各需对应 jar，会把「多版本进服」断在大厅 |

选型口径：
- 老板只要「先落大厅再选服」→ **A**；C 省下的那点内存不值得多一层插件 + 首次连接拦截的不确定性。
- 要「大厅像个场景、能点菜单/能站方块」→ **B**，那 1GB 是必须付的；静态 limbo 给不了。
- 🔴 **NanoLimbo 无法做建筑**（README 原文：`The limbo is empty; there is no ability to set a schematic building`）。
  老板追问「能不能有个最小停留建筑」时不要含糊，直接把 A/B/D 的代价摆出来让他拍板。
- 挑 limbo 服务端时**先看 release notes 有没有明确写当前协议号**（如 `26.3 / protocol 777`）。
- 现服靠 ViaVersion + ViaBackwards + ViaRewind 支持老客户端，**D 会把这条能力截断**，这是它被否的主因。

## 4. 落地执行清单（A 方案，已实测）

1. **面板建实例**：`processType=docker`、`docker.image=eclipse-temurin:25-jre`（NanoLimbo 要 JRE21+）、
   `networkMode=orzmc_default`、`containerName=orzmc-hub`、`workingDir=/server`、
   `startCommand=java -Xms64M -Xmx160M -jar /server/NanoLimbo.jar`、`ports=[]`（不发布宿主端口）。
2. **NanoLimbo jar 提到实例目录根**（= 容器 `/server`，放 `server/` 子目录会 `Unable to access jarfile`）。
3. **写 `settings.yml`**：
   ```yaml
   bind: { ip: "", port: 65535 }        # "" = 0.0.0.0，端口随便选、只要不与宿主冲突（不发布）
   maxPlayers: 200
   dimension: OVERWORLD                 # 关键：OVERWORLD = 站在天光下，不是压抑的末地虚空
   gameMode: 3                          # 观察者：无血条/饥饿条，落点观感最干净
   secureProfile: false
   infoForwarding: { type: MODERN, secret: "<抄 velocity 实例的 forwarding.secret>" }
   ```
   `infoForwarding` 必须与代理一致（MODERN + 同一个 secret），否则 Velocity 连上来会被拒。
4. **`velocity.toml` 加 `hub` 条目**：`hub = "orzmc-hub:65535"`（按容器名走 Docker DNS），`try = ["hub","lobby"]`。
5. 🔴 **同步改 `$DATA_ROOT/.env`**：见 §5 第一条，否则下次 `up` 会覆盖。
6. **面板 stop→open 重启 Velocity**（面板托管容器禁止 `docker restart`，见主 SKILL）。
7. **验收**：见 §6；三端（Java/基岩/网页）各进一次才算完。

**为什么加 `hub` 而不把现有 `lobby` 改名 `main`**：不动现有名字 = 回滚只需删 `try` 里的 `hub`；
`try=["hub","lobby"]` 还顺手拿到双兜底（大厅挂了自动落主世界，不会把玩家挡在门外）。

## 4b. 大厅文案与观感（MiniMessage）

老板说「引导文字/样式不太好看」时，默认问题是**元素多 + 色板杂 + 层级平**，不是配色不够花。顺序永远是
**先减元素、再统色板、最后加层级**，一次只往一个方向调一档。

- **三色体系就够**：品牌天蓝 `#0EA5E9` / 主世界绿 `#16A34A` / 生存琥珀 `#D97706`，其余全用灰阶。
- **正文颜色按背景选**：`dimension: OVERWORLD` 是亮天空，灰白正文会糊；用深靛 `#1E293B` 压住。
- **按钮不做 2013 服宣**：不要 `[ 进入 XX 服 ]` 这种方括号高亮，改 `» 主世界` 紧凑排布，说明放进 `hover`：
  ```
  <click:run_command:'/server paper'><hover:show_text:'<gray>Paper 服 <dark_gray>· <gray>主世界'><color:#16a34a><bold>» 主世界</bold></color></hover></click>
  ```
  hover 文本里可嵌套 MiniMessage 标签；`<click:run_command:...>` 与 `<gradient:#a:#b>` 可同串混用。
- **同一句话只说一遍**：标题 / bossBar / actionBar / joinMessage 四处很容易都在讲「点按钮选服」→
  关掉 `actionBar.enable: false`，bossBar 收成一行，正文只留「分隔线 + 一句提示 + 两个按钮 + 一行纯文本兜底命令」。
- **留纯文本兜底**：按钮点不动时（无 hover 支持的客户端 / 老版本）玩家还能照抄 `/server paper`。

**验证（没客户端时唯一手段）**：用 §6 的协议探针解开下发的 `joinMessage` JSON，确认 `click_event`、`hover_event`
与十六进制色值**真在包里**（别只说「应该能点」）。

**给老板看预览**：无客户端实拍时，用 PIL 按 MC 实际布局渲一张近似图（聊天区左下、标题居中、bossbar 顶部），
聊天框宽度按内容收窄（画成整条宽会显得空），渲完用 `MEDIA:` 发给老板，比描述颜色有效得多。

⚠️ 本文件曾误写「改 `settings.yml` 文案可以用正则批量替换」——**改 YAML 值禁用跨行贪婪正则**：
`re.sub(r'text:".*"', ..., flags=re.S)` 会从该键一直吃到**文件最后一个引号**，把 bossBar / actionBar / title /
infoForwarding 整段吞掉，重启必崩。要么整份重写，要么按块精确匹配；改完必须 `yaml.safe_load` 并把关键键回读一遍。

**排查纪律**：老板截图里「Welcome / 请输入 /login / ViaVersion 提示」那一大串不是大厅发的，是 Paper
侧 Essentials 等插件的历史聊天记录（客户端保留），只有 joinMessage 里的几行是本大厅下发的——别去改错文件。

## 5. 三个必须知道的坑

- 🔴 **`velocity.toml` 是渲染产物，不是真源**：`/e/deploy/orzmc/lib/common.sh` 从 `$DATA_ROOT/.env` 的
  `VELOCITY_SERVERS` / `VELOCITY_TRY` 重新生成 `[servers]` 与 `try`。**只改 toml，下次 `orzmc.sh up` 会把大厅整条抹掉。**
  两处都要改，且改前各 `.bak`：`.env.bak-hub-<ts>`、`velocity.toml.bak-<ts>`。
- 🔴 **面板托管实例一律 stop→open，不许 `docker restart/stop/rm`**：daemon 会"纠正"状态并可能删容器，入口全 502。
- ⚠️ **NanoLimbo 的 `/server` 命令能执行但 tab 不补全**（只注册 root 命令节点）→ 大厅文案要把「输入什么」教清楚
  （joinMessage 里直接给可点按钮最省事）。

## 6. 怎么证明「真进得去」（不要只看容器 Up）

容器 Up + 端口监听只能证明进程活着，**证明不了 Velocity 把玩家交给了大厅**。三个层次的证据，逐层加码：

1. **协议探针（自写最小 Java 客户端）**：`handshake(0x00)` + `login start(0x00)` 打 25565，离线 UUID v3，
   处理 zlib 压缩阈值，读到 `Login Success(0x02)` + `Join Game(0x29/0x2B)` = 全链路通。
   用当时服务端的协议号（如 777 = 26.3）发，探针玩家的上线会同时打在两侧日志上。
2. **两侧日志对齐**（最省事的判定，一条 grep 就够）：
   - `orzmc-velocity`：`[server connection] <玩家> -> hub has connected`
   - `orzmc-hub`：`Player <玩家> connected [V26_3]` ← 带版本号说明 MODERN 转发密钥校验通过
3. **解包验证 UI**：把服务端发下来的包解开，确认 title / actionbar / bossbar / tab header-footer 真存在，
   尤其 `click_event: {action: run_command}` 在包里存在 = 按钮真能点（别只凭「应该能点」汇报）。

报告里必须把「实测到的」和「没测的」分开列：基岩（Geyser）与网页（EaglercraftXServer）通道
**没有对应客户端就永远写「未实测」，不得写成「应该没问题」**。

## 7. 回滚（约 30 秒）

`try` 改回 `["lobby"]`（`.env` 与 `velocity.toml` 同时改）→ 面板停 Hub 实例。大厅容器留着不耗资源（停止态 0 内存）。

## 8. 汇报形状（老板要的）

- **结论一句话先行**（能不能、缺什么），再上「现状事实（带命令证据）」。
- 方案给**对照表 + 一句推荐 + 为什么另外两条不选**，不要三条并列让人自己挑。
- 方案阶段结尾只留**需要拍板的 1~2 件事**（大厅要不要能逛 / 内存预算），这一轮不改任何东西。
- 执行阶段报告要给**实测数值**（内存、CPU、日志原话）而不是形容词；未实测项单独列，别混进结论。

## 9. C 方案实操：代理内虚拟等待屋 + 就绪自动送回（Exaroton offline lobby 复刻）

老板要「离线等待大厅：服务没起就把玩家放进小屋等，服起来了自动送进去」时用这节。
**一个 jar 一个配置搞定两件事**（等待屋 + 自动送回），工程在本机 `E:/dev/orzmclobby`，无需新增实例/容器。

### 9.1 两种事件，别用错

| 需求 | 事件 / 机制 | 说明 |
|:--|:--|:--|
| 目标服离线时拦住登录 | `LoginLimboRegisterEvent`（LimboAPI 提供） | 在 login 阶段把玩家塞进内存世界；**必须先让玩家进 play 状态**，否则客户端 login timeout |
| 目标服就绪后送回 | `createConnectionRequest(player, server).connect()` | 由自己的轮询任务调用，不用等代理内部事件 |

🔴 **不要用 `ServerPostConnectEvent` 武装「每玩家一个 watcher」**：该事件触发时 `player.getCurrentServer()` 还没切到新服，
拿到的仍是旧服 → 判定恒不成立，watcher 永远不动作（本轮就是这么静的）。要么用**单个全局轮询任务**（推荐，见 9.3），
要么在 `ServerConnectedEvent` 里再取一次当前服。

### 9.2 等待屋用代码生成，不用 `.schematic`

`createVirtualWorld` + 循环 `createSimpleBlock` 铺一间固定半径的屋子（地板/墙体/玻璃/海晶灯）：
免掉文件分发与版本兼容问题，参数（`roomRadius`/`roomWallHeight`/方块种类）走配置。

🔴 **`setReadTimeout` 默认 10s，等待屋会踢人**：玩家在屋里安静站着超过 10s 就断开（表现为「进小屋十秒后被踢」，
日志里只有 disconnect 没有异常）。建房时显式 `.setReadTimeout(60_000)`。

### 9.3 「目标服活了吗」——本机唯一正确的判定

三种写法按顺序都被推翻过，最终形态是三段式：

1. ❌ `server.ping().get(1500ms)`：NanoLimbo **不响应 status ping**；且刚起服的 Velocity 内部 ping 结果滞后。
2. ❌ 直接 `new Socket().connect(server.getServerInfo().getAddress())`：Velocity 里该地址是 **unresolved**，抛异常。
3. ✅ `InetAddress.getAllByName(host)` → **过滤 `198.18.0.0/15`（Clash fake-ip）** → 对剩余地址 `connect(addr, 1000)`。

🔴 **为什么必须过滤 fake-ip（这是本节最贵的一课）**：目标容器**停着**时，Docker 内建 DNS 查不到就上抛给宿主 DNS（Clash），
返回 `198.18.x.x`，而该地址**接受任意 TCP 连接**（握手由 TUN 本地代答）→ 「TCP 连上就算活着」恒为真，
玩家永远送不出去且日志全绿。任何**在容器内/宿主里**做的后端存活探测都要先过滤这个网段，别只在对外端口探测时记得。

代价：JVM 有 10~18s 的负缓存（查不到的域名短期内仍返回旧结果），目标服起来后玩家要多等十几秒才被送进去——可接受，别当 bug 修。

### 9.4 防死循环：按会话计次放弃

「送回目标服 → 被白名单/未就绪拒 → 回落 fallback」天然成环。配置 `autoReturnMaxAttempts`（如 3），
按会话累计，超限打一条 warn 后放弃并停手；玩家离开 fallback 时清零。**没有这个闸，一条错误配置就能把玩家踢成永动机。**

### 9.5 构建与部署（本机固定姿势）

```bash
wsl.exe -e bash /mnt/e/dev/orzmclobby/build.sh          # JDK25 + Gradle 9.2（velocity-api 4.3.1 需 options.release=25）
cp build/libs/orzmclobby-1.0.0.jar <Velocity实例>/plugins/   # 依赖 libs/limboapi-<ver>.jar 打进去或单放 plugins/
# 然后面板 stop → 轮询 status==0 → open，等日志出现 "Listening on /0.0.0.0:25565"
```

- Velocity 实例**无 python3**，容器内只能用 bash `/dev/tcp` 做探测；写脚本别假设有 python。
- 面板托管实例一律 stop→open（禁止 `docker restart`），jar 覆盖前实例必须停。
- `config.json` 的 `debug` 开关：给 `[debug] login event for X (limbo=…, target=…)`、`[debug] still waiting for X (Ns)`、
  解析到的地址列表；**收尾必须改回 `false`**，否则日志刷屏。

### 9.6 验收到哪算哪（无头探针的天花板）

自写的最小协议客户端能干：offline 登录（UUID=`md5("OfflinePlayer:"+name)` 置 v3 与 RFC4122 variant）→ login →
`start_configuration` → 收 JoinGame + chunk 包 → 逐包打印 id/长度/时间戳，用来证明「玩家真站在有方块的世界里」。

⚠️ **它做不到「最后一跳」**：新版协议切服后要求回 `configuration_acknowledged`，无头探针不发就停在 configuration 阶段，
代理侧日志只会出现 `is being moved from the waiting room to X`，**不会**出现 `X has connected`。
所以结论必须写成「代理侧已发出移交，客户端侧需真人验证」，不能报成「端到端已通」。

同理，基岩（Geyser）与网页端（EaglercraftXServer）进等待屋**没有实测就写「未实测」**——
LimboAPI 上游对 Eaglercraft 有单独分支，master 未必兼容，这是启用后最大的已知风险，要先说清楚。

### 9.7 回滚

`waitingRoomEnabled=false` + `autoReturnEnabled=false`（或直接删 jar）+ 面板 stop→open。
代理 `try` 顺序不受影响，玩家退回「优先进 paper、hub 兜底」的原行为。
