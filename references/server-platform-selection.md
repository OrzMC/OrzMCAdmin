# 服务端选型：插件 / 模组 / 混合（插件+模组）

触发：老板问「有没有能同时支持插件和模组的服务端」「单独支持模组的服务端调研一下」「要不要换核心」。
**这类问题默认只调研 + 出对照表 + 一句推荐，不动配置**（换核心＝重开一个服，必须老板拍板）。

## 0. 先给结论（老板要的是一句能决策的话）

- **没有可上线的「插件+模组双修」**：现存的 hybrid 全是妥协品，且会把本服最值钱的三项能力
  （多版本客户端 1.7–26.3、网页端 Eaglercraft、基岩 Geyser）**同时切断**。
- 想要「内容多」→ 留在 Paper 系用插件做内容，这是零安装、三端全通的唯一路径。
- 想要「真 MOD」→ 单独开一台纯模组服（NeoForge 或 Fabric），**不要挂到现有 Velocity 后面**，
  玩家用整合包进。混进同一个代理会引入 known-packs/通道类的协议补丁需求。

## 1. 三类方案 × 加载器现状（数字每轮现查，别抄本文）

| 方案 | 基底 | 插件 API | 状态判定 |
|:--|:--|:--|:--|
| **Youer** | NeoForge | Paper/Purpur（Bukkit 系） | 分支最全（跟到最新大版本），CN 站出包；部分兼容性支持放在付费档 |
| **Arclight** | Forge/NeoForge/Fabric 三选一 | Bukkit/Spigot | 稳定版常落后主线一两个大版本，新版只有实验分支 |
| **Cardboard** | Fabric | Bukkit/Spigot/Paper API | 活跃，最新版分支常标 WIP |
| **Sponge** | SpongeVanilla/Forge/NeoForge | **自有 SpongeAPI**（Bukkit 插件全不通用） | 活跃但生态独立，对本服无用 |
| ~~Mohist~~ | Forge | Bukkit | **EOL，新项目别碰** |

纯模组侧（本服目标版本上）：
- **NeoForge / Fabric** 是仅有的两条现实路径。
- **Forge 在 26.x 已没有正式版**（官方 promotions 停在 1.21.8）—— 结论要写「Forge 出局」，不是「落后」。
- Quilt 事实死亡。

## 2. 怎么自己核实「某版本某加载器到底行不行」（这套端点每轮都要跑一遍）

「我记得支持」是这类调研最常见的错误源。四条命令即可拿到硬事实：

```python
# ① MOD 数量（Modrinth facets；换成 26.3/26.2/1.21.x 逐版跑）
f = json.dumps([["categories:neoforge"],["versions:26.3"]])          # 也换 fabric / forge / quilt
u = "https://api.modrinth.com/v2/search?limit=1&facets=" + urllib.parse.quote(f)   # → total_hits

# ② NeoForge 有没有该版本的**非 beta** 构建（唯一权威）
#    https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml
#    过滤 version 里不含 beta/alpha 的，再看前缀 26.3.* / 26.4.*

# ③ Forge 停在哪：https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json
#    promos 的 key 最大到哪个 MC 版本，就是 Forge 的上限（没有 26.x 就是出局）

# ④ Fabric 支持哪些游戏版本：https://meta.fabricmc.net/v2/versions/game

# ⑤ 具体运维 mod 在目标版本有没有：
#    https://api.modrinth.com/v2/project/<slug>/version?game_versions=%5B%2226.3%22%5D
```

判读纪律：
- **官方文档站会滞后于 GitHub 分支**（文档写「只提供旧版本」，GitHub 已有新分支 + 发布）→ 以 **maven 元数据 / 分支 / 发布页**为准，docs 只当线索。
- **`maven-metadata` 的「最新几条」不等于最新稳定版**：末尾常是一堆 `-beta` 的下一版本号，必须整体过滤 beta/alpha 再取最大。
- Modrinth 的 `forge` 计数在 Forge 已无该版本时会返回非零（多版本标签残留），**不能拿计数证明 Forge 可用**。
- docs/站点若是 SPA，`web_extract` 抓不到正文时用 `curl` 直取 HTML 剥标签，或改抓 GitHub raw / 各站 API。

## 3. hybrid 的六类坑（回答「能不能用」时必须提）

1. **加载器版本比 MOD 低**：MOD 要求 `21.1.233+`，hybrid 内置 `21.1.228` → 直接起不来。
2. **插件 API 只是「大部分实现」**：同一插件纯 Paper 正常、hybrid 崩，很常见。
3. **MOD 与插件抢同一处逻辑**：MOD 用 `@Overwrite` 覆写 `getBlockState`，把插件的世界生成补丁盖掉，表现为「骨粉催树失效」这类怪症。
4. **新版永远滞后**一到数个版本。
5. **没有任何 hybrid 支持 Folia 的区域化多线程** → 现有 folia 实例的优势清零。
6. 兼容性/构建支持常被放在**付费档**。

## 4. 挂到 Velocity 后面才暴露的协议坑（关键，且与 hybrid 无关，纯模组服也一样）

模组后端与 Paper 大厅/代理混跑时的官方处置（Youer 文档实测口径）：

- 客户端进 **Paper 大厅/子服**需装 `Be Quiet Negotiator` 模组；大厅/子服装 `ModPacketFix` 插件。
- 出现网络协议错误（known-packs 长度超限）时：Velocity 加 `-Dvelocity.max-known-packs=512`，Paper 侧加 `-Dpaper.disableChannelLimit=true`。

⇒ 换个说法就是：**只要后端有一个 modded 服，玩家就必须装模组**，而网页端（Eaglercraft）与基岩端（Geyser）无法加载 Forge/Fabric 模组，等于这两个入口对 modded 服永久失效。

## 5. 纯模组服的运维替代清单（回答「没插件怎么运维」）

| Paper 插件 | 模组侧替代 | 备注 |
|:--|:--|:--|
| LuckPerms | LuckPerms 自带 Fabric/NeoForge 构建 | 权限体系可平移 |
| AuthMe（离线服登录） | Auth Me / 同类登录 mod | 需自行核实目标版本 |
| WorldEdit / Chunky / spark | 三者都有官方 Fabric/NeoForge 版 | 建筑/预生成/性能排查不缺 |
| Paper 自带优化 | Lithium + FerriteCore + Krypton（Fabric 原生）/ ModernFix（两边都有） | 优化能凑齐 |
| Carpet（规则/调试） | Carpet | Fabric 侧 |
| Essentials/CMI（经济·家园·传送·商店） | ❌ 无等价物，只能 FTB 系列或 KubeJS 自己写 | 工作量转嫁到脚本 |
| PlaceholderAPI / MythicMobs / ItemsAdder | ❌ 完全没有 | 内容生态缺席 |

口径：**基础运维约 80% 可补齐，内容生态类插件全缺**。

## 6. 迁移代价（换核心前必须摆给老板）

- 客户端必须装同一套 MOD（唯一例外是纯服务端 MOD，但那也就失去了换 core 的意义）。
- 网页端 + 基岩端对 modded 服全部失效。
- 现有 Paper 存档可搬（world 目录直接拷），但**插件数据/权限组/经济全作废**，等于重开服。
- 内存基线更高（NeoForge 空服经验值 1.2–1.5G vs Paper ~0.9G）——**这是估计值，报给老板时要标「未实测」**，除非当场起了实例。

## 7. 汇报形状（老板要的）

- 第一句给结论（有/没有、能用/不能用），第二句给「对你意味着什么」。
- 证据必须是**表格式 + 带端点**（哪个 API 查到的），不要写成「据说/一般认为」。
- 结尾给 1~2 个可选下一步，默认推荐「起一个空实例实测（启动内存 / 插件与模组共存 / 作为现有代理后端是否报 known-packs），跑完就停」，并给出预计耗时与内存占用。
- 未实测的数值（内存、兼容性）显式标注「估计/未实测」，不混进结论。
