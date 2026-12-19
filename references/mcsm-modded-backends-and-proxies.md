# 往代理后面挂「插件 + 模组」服务端：选型与硬约束

被问「有没有同时支持插件和模组的服务端」「模组服能不能挂在 Velocity 后面」时，先给这张判断表，别直接开装。

## 1. Velocity 官方口径（docs.papermc.io/velocity）

- **Fabric 是一等公民**：*Velocity works with Fabric out of the box*；转发靠 mod **FabricProxy-Lite**（`config/FabricProxy-Lite.toml` 里填与 `forwarding.secret` 相同的 secret）。加内容的 mod 还要 **CrossStitch**（Velocity 项目官方维护）。
- **Forge 后端**：`ProxyCompatibleForge` / `SpongeForge` / `Ambassador`（按版本挑）。
- **跑原版服时官方推荐 Fabric + FabricProxy-Lite**，而不是 Vanilla / Spigot。
- **Velocity 明确不支持 Forge-Bukkit 混合端**（"they have caused several issues"）。用户如果问 hybrid，先把这句摆出来。

## 2. hybrid（同一进程跑插件 + 模组）现状

| 方案 | 基底 | 插件 API | 状态 |
|:--|:--|:--|:--|
| **Youer** | NeoForge | Paper/Purpur（Bukkit 系） | 跟版本最快，当前首选 |
| **Arclight** | Forge / NeoForge / Fabric 三选一 | Bukkit/Spigot | 维护中，稳定版常落后主线（新 MC 版本只有实验分支） |
| **Cardboard** | Fabric | Bukkit/Spigot/Paper API | 活跃，同样滞后主线 |
| **Sponge** | SpongeVanilla / Forge / NeoForge | **自有 SpongeAPI**（不是 Bukkit 插件） | 活跃但生态独立 |
| ~~Mohist~~ | Forge | Bukkit | **EOL**，新项目别碰 |

共同代价（谈选型时必须一起说）：

- 插件 API 只是「大部分实现」，同一插件在纯 Paper 正常、在 hybrid 崩很常见；Youer 甚至把插件/模组兼容支持放进付费档。
- 模组与插件抢同一处逻辑：官方文档自己的例子是 Lithium 用 `@Overwrite` 覆写 `getBlockState`，把 Bukkit 树木生成补丁盖掉（骨粉不长树）。
- 新 MC 版本永远滞后数周；**没有任何 hybrid 支持 Folia 的区域化多线程**。

## 3. 纯模组服（真要 mod 时的正解）

- 现代版本只有两条路：**NeoForge**（有正式版）与 **Fabric**。**Forge 停在 1.21.x**（官方 `promotions_slim.json` 的最新 key 就是最后一版），Quilt 事实死亡。
- 生态规模用 Modrinth 直接量，别凭印象：
  - 各加载器覆盖量：`/v2/search?limit=1&facets=[["categories:neoforge"],["versions:<MC>"]]` 的 `total_hits`（Fabric 通常约为 NeoForge 的两倍）。
  - 单个 mod 是否跟上：`/v2/project/<slug>/version?game_versions=["<MC>"]`。
  - `forge` 分类的命中数不可信（老 mod 常把新版本号一起标上）。
- 加载器版本查 maven 元数据（`maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml`），**别照「最后 10 条」判**：最新几条通常是下一个 MC 版本的 `-beta`，目标版本其实已有几十个正式构建。
- 运维功能用 mod 顶：LuckPerms（有 Fabric/NeoForge 版）、Auth Me / Simple Login、WorldEdit、Chunky、spark、Lithium + FerriteCore + Krypton、Carpet。**Essentials/CMI/PlaceholderAPI/ItemsAdder 没有等价物**。

## 4. 硬约束（决定「要不要做」，比选型更重要）

- 加内容的 mod ⇒ 客户端必须装同一套；**网页端（Eaglercraft）与基岩端（Geyser）完全进不去**；ViaVersion 的多版本能力失效。
- 挂代理时的协议坑：Velocity 加 `-Dvelocity.max-known-packs=512`，Paper/原版大厅加 `-Dpaper.disableChannelLimit=true`；客户端还要 Be Quiet Negotiator、后端加 ModPacketFix（Youer 文档给出的组合）。缺 CrossStitch 兜底时 registry / 自定义参数类型差异会让客户端报协议错误。
- **CrossStitch 跟版本慢**：官方推荐装它，但要现查有没有目标 MC 版本的构建（Modrinth `game_versions`），没有就得自己扛上面那些参数。
- 只跑服务端优化类 mod（Lithium/Carpet/spark/Chunky）时客户端无感，可以正常挂在现有代理后面——这类需求不要被「模组服不能挂代理」的结论劝退。

## 5. 给用户的话术

先分流三句：①只是想要内容多 → 留在 Paper 用内容插件（零安装、多版本、网页/基岩全可用）；②真的要 mod → 单开一台纯模组服、**不塞进现有代理**，玩家用整合包进；③必须与现有主服共用玩家/经济 → 才考虑 hybrid，并接受它的全部代价。
