# mc_version_check.py 已知坑（版本巡检脚本）

> 从 SKILL.md 外置。脚本：`~/.hermes/scripts/mc_version_check.py`。
> 纪律：**凡出现「未识别 jar」告警必须当场补映射**，否则静默漏报升级项；补完当场跑一次确认告警消失。

1. Geyser jar 内 plugin.yml 固定显示 `2.11.1-SNAPSHOT`，版本以文件名构建号为准（正则 `-(\d+)\.jar$`）；**已修复：脚本按 build 号比较部署 vs 最新（同 build 即 ✅，不再假阳性）**。⚠️ 另：Geyser 启动日志自报的版本串（形如 `Geyser version 2.12.2-b1347`）是它 git build 号，与下载 API 的 build 号（1348）本来就会差一 —— 日志行不能用来判定「jar 没换成功」，比对已落盘 jar 的 sha256 才算验收。
2. OrzMC 用 `paper-plugin.yml`（非 plugin.yml）
3. Modrinth SkinsRestorer 需 loaders 过滤（否则返回 neoforge 假阳性）
4. WorldEdit/WorldGuard 版本带构建后缀（`7.4.4+7546-...`）需 strip
5. **CustomWorldHeight 只在 Modrinth（slug: customworldheight），Hangar 无此插件**
6. LuckPerms 官方渠道是 metadata.luckperms.net，Modrinth 滞后。取法：`data → downloads → bukkit`，**该字段直接就是 URL 字符串（不是含 url 子键的 dict）**；版本号取同响应的 `version`
7. Geyser build 号频繁更新（一天内多轮），升级前必须现查最新
8. **packetevents 多平台发布（fabric/velocity/sponge/spigot/bungeecord），须 loaders=["paper","spigot","bukkit","folia"] 过滤，否则返回第一个 fabric 版（version_number 形如 `2.13.0+spigot`，strip_build 剥离 `+...` 后比较）**
9. **自带版本号文件名变更**：升级后精确映射表 `FNAME_NAME` 未命中 → 该行显示「未部署」+ 未识别 jar 告警（假阴性）。已加 `PREFIX_NAME` 前缀兜底 + `resolve_name()`（精确表优先→最长前缀匹配），Geyser build 号改用扫描到的真实文件名解析——**带版本号文件名的插件升级后无需再改脚本**。
10. **`PREFIX_NAME` 自身也会漏**：`GriefPrevention3D-18.4.8.jar` / `SkinsRestorer-15.12.6.jar` 这类改名后仍报「未识别 jar」→ 已补 `GriefPrevention3D-`/`GriefPrevention-`/`SkinsRestorer-`/`deathchest-`/`BackOnDeath-`/`Vault-` 前缀。⚠️ **纪律：凡出现「未识别 jar」告警必须当场补映射**；补完当场跑一次脚本确认告警消失。
11. **Modrinth 同一个 `version_number` 会有多条 version 对象（每 loader/渠道一条）**：Geyser 的 `2.12.1-b1316` 下同时挂着 `Geyser-Velocity.jar` 与 `Geyser-Spigot.jar` 两条独立记录。按「取第一条 version_number 匹配的」写脚本，只会拿到 Velocity 那条，后端 jar 静默缺失。→ **匹配到 version_number 后要遍历该 number 的 ALL 条 version，按 `files[].filename` 选件**。
11.1 **但 Modrinth 并非每个 build 都挂全平台件**：实测新版 Geyser 的 `version` 数组里可能只有 `Geyser-Velocity.jar` 一条、**没有 `Geyser-Spigot.jar`** → 想拿 Spigot/后端件就不能走 Modrinth，改走 GeyserMC 官方下载 API `https://download.geysermc.org/v2/projects/geyser/versions/latest/builds/latest`（`version`/`build` + `downloads.{spigot,velocity,...}` 各平台文件名）。⚠️ 连带坑：升级段把「渠道根本没提供的平台件版本」写成硬验收 needle → 该段必然 ❌ → 整段判「无有效结果」rc=1，且脚本里 `if ok_all:` 之后的所有下游动作（Exaroton 同步、交接包上传）被一起短路，线上生产这轮什么都没拿到 —— 这才是要报给对方的问题。门禁式验收要写成「只有真的下载/替换了该件才纳入 needle」，或按 `got.get(<key>)` 条件拼接。
11.2 **`❓查询失败` 行的排查顺序**：先看 `CHANNEL` 有没有这个插件、再看 slug 是否对（GP3D 是 `griefprevention-3d`，见坑 14），最后才是网络/限流；`❓` 不代表服务器有问题，汇报时别把它算成故障项。
12. **Geyser 没有 `release` 类型**：其所有 build 都是 `version_type=beta`（渠道就这样），按「只收 release」过滤会把 Geyser 整项判成「无新版」。→ Geyser 例外处理：取最新 build（无论 beta/alpha），用 build 号比对；其余插件仍严守 release。
13. **Modrinth `loaders` 查询参数必须 URL 编码**：`json.dumps` 产生带空格的 `["paper", "spigot"]` → `http.client.InvalidURL`。用 `urllib.parse.urlencode({"loaders": json.dumps(loaders)})`。
14. **常用 slug 速查**：`chunky`、`decentholograms`、`placeholderapi`、`toolstats`、`score`(SCore)、`executableevents`、`axgraves`、`voicechat`、`simple-login`、`griefprevention-3d`（GP3D；`griefprevention-3d-subdivisions` / `griefprevention3d` 均 404）。**改 slug 前先 `GET https://api.modrinth.com/v2/project/<slug>` 验证**：404 = 该 slug 不存在（巡检里表现为 `❓ 查不到渠道`），200 才算数；不要凭印象拼 slug。LuckPerms 不在 Modrinth 常规分发，走 `metadata.luckperms.net/data/all`（见第 6 条）。

## 升级插件后必做：同步 `FNAME_FALLBACK_VER` 静态表

文件名里不带版本号的 jar（`SkinsRestorer.jar`、`Geyser-Spigot.jar`、`VaultUnlocked.jar` 这类）部署侧版本靠脚本里的**静态兜底表** `FNAME_FALLBACK_VER` 提供。表不跟升级改，次日巡检就会把这些插件报成「有更新」（甚至「部署高于正式版」的荒谬结论）——看起来像上游又发了新版。

- 规则：**任何一次插件升级，收尾前把被升的那些插件的兜底表条目改成新版本号**，与替换 jar 同一轮完成；改完实跑一次脚本，确认这些行变回 `✅`。
- Geyser 兜底表写的是 `x.y.z-SNAPSHOT` 形态（来自 plugin.yml 自报），不是 build 号 —— 按上游带出的 SNAPSHOT 串填，别填 build 号。
- 同一轮还要看的两个相邻表：`FNAME_NAME`（精确文件名，带版本号的插件走它）、`PREFIX_NAME`（前缀兜底）。升级导致「未识别 jar」告警即说明前缀表缺项。
- 兜底表只是「部署侧来源」的补丁，**不要改 `CHANNEL`**（Channel 是渠道归属，改错会把已跟官方的插件永久钉在「不提示升级」档）。

## 覆盖范围缺口

本脚本**只扫 MCSM 侧 jar**，Exaroton 端 jar 版本不在这里检查（已用 `exa_sync_plugins.py` + 周巡检第③部分补位；已发现过 Exa 落后一大截）。

有差异时 cron agent 发飞书询问用户是否升级；升级顺序 = MCSM（测试）→ Exaroton（生产），无玩家窗口。

## 「本地构建」的计数口径（被问「哪几项是本地构建版」时必读）

`orzmc_monday_report.py` 的 `parse_version()` 把**判定列以 `➖` 开头的所有行**累加进 `local`，而判定列实际有三种 `➖`：

| 判定 | 含义 | 算不算本地构建 |
|:--|:--|:--|
| `➖本地` | `CHANNEL` 标 `local`，本地打包 | ✅ 算 |
| `➖稳定` | `CHANNEL` 标 `stable`，第三方原版、无上游渠道 | ❌ 不算 |
| `➖` | 该项在该实例里未部署 | ❌ 不算 |

所以报告正文里的「N 项为本地构建版」是**混合计数、必然虚高**。回答这类问题：

1. 不复述报告数字 —— 先重跑 `mc_version_check.py` 取当前真值（报告可能已过期）。
2. 只把 `➖本地` 的行列为本地构建，`➖稳定` / 未部署 各单列一档并说明性质。
3. 通道归属以脚本 `CHANNEL` 为准：`local` = 本地打包（LoginSecurity / DeathChest / GetMeHome；**EzShops 已回官方版，归 `github`**），`stable` = 无渠道第三方（BackOnDeath / Vault）—— 后者绝不是本地构建。

## 插件从自建 fork 换回官方版：`CHANNEL` 必须同步改（否则静默漏报升级）

一个插件从「自建 jar / 本地打包」改回跟上游 Release 时，脚本里有两处硬编码会把它永久钉在「不提示升级」档：

- `CHANNEL["<Plugin>"] = "local"` → 该行永远输出 `➖本地`，**上游发新版本也不会出现在 ⚠️ 里**；改为对应渠道（GitHub Release 用 `github` 并补 `latest["<Plugin>"] = api.github.com/repos/<owner>/<repo>/releases/latest` 的 `tag_name`）。
- `FNAME_NAME["<Plugin>"] = "<Plugin>-<旧版本>.jar"` → 升级后文件名不匹配会变成「未部署」+ 未识别 jar 告警；改成当前文件名（前缀兜底 `PREFIX_NAME` 也能挡，但精确表优先）。

验收 = 实跑一次脚本看到 `2.6.1  2.6.1  ✅` 这一行（部署侧与渠道侧都对上），不是只看 diff。同一轮改的还有技能/仓库侧引用：见 `plugin-fork-upstream-pr.md` §10。

### 回答「哪些是本地构建」时还要补的两类盲区

- **映射表缺名 = 不进任何计数**：`FNAME_NAME`/`PREFIX_NAME` 没登记的自研或本地修补 jar 不会出现在表里，也不计入任何档（`RealTime` 是自研；`toolstats-*-fix` **不是本地修补**——`-fix` 是 Modrinth 官方发布的后缀，我方 jar 与官方 `2.0.8-fix` 的 sha256 逐字节一致，只删了 3 条 debug 日志；`Chunky`/`DecentHolograms`/`PlaceholderAPI` 是第三方原版。这 5 只 2026-12-27 已补进 `PREFIX_NAME`/`CHANNEL`/`latest`）。见坑 9/10：**「未识别 jar」告警本身就是漏报信号**。
- **Velocity 实例整个不在扫描范围**：脚本只扫 paper/folia，代理侧的自研与本地修补（`OrzMCLobby`、`limboapi-*-lightfix` 这类）永不出现在表里。

结论形状：先给「真·本地构建」清单，再单列「报告合并计入的 `➖稳定`/未部署」，最后补一句本次扫描盲区 —— 直接报一个总数会被追问到底哪几项。
