# mc_version_check.py 已知坑（版本巡检脚本）

> 从 SKILL.md 外置（2026-11-10 整理）。脚本：`~/.hermes/scripts/mc_version_check.py`。
> 纪律：**凡出现「未识别 jar」告警必须当场补映射**，否则静默漏报升级项；补完当场跑一次确认告警消失。

1. Geyser jar 内 plugin.yml 固定显示 `2.11.1-SNAPSHOT`，版本以文件名构建号为准（正则 `-(\d+)\.jar$`）；**2026-08-12 已修复：脚本按 build 号比较部署 vs 最新（同 build 即 ✅，不再假阳性）**
2. OrzMC 用 `paper-plugin.yml`（非 plugin.yml）
3. Modrinth SkinsRestorer 需 loaders 过滤（否则返回 neoforge 假阳性）
4. WorldEdit/WorldGuard 版本带构建后缀（`7.4.4+7546-...`）需 strip
5. **CustomWorldHeight 只在 Modrinth（slug: customworldheight），Hangar 无此插件**（2026-08-15 实测：Hangar 查询失败 → Modrinth 正常 2.2.0）
6. LuckPerms 官方渠道是 metadata.luckperms.net（`downloads.bukkit` 直链），Modrinth 滞后（5.5.76 时 Modrinth 只有 5.5.71-bukkit）
7. Geyser build 号频繁更新（1222→1223 一天内），升级前必须查最新
8. **packetevents 多平台发布（fabric/velocity/sponge/spigot/bungeecord），须 loaders=["paper","spigot","bukkit","folia"] 过滤，否则返回第一个 fabric 版（version_number 形如 `2.13.0+spigot`，strip_build 剥离 `+...` 后比较）**
9. **自带版本号文件名变更（2026-09-14 修复）**：OrzMC 升到 `OrzMC-1.0.27-dev.422.jar` 后精确映射表 FNAME_NAME 未命中 → 该行显示「未部署」+ 未识别 jar 告警（假阴性）。已加 `PREFIX_NAME` 前缀兜底 + `resolve_name()`（精确表优先→最长前缀匹配），Geyser build 号改用扫描到的真实文件名（`RAW_FNAME`）解析——**升级插件后无需再改脚本**；**
10. 2026-10-12 补｜`PREFIX_NAME` 自身也会漏**：`GriefPrevention3D-18.4.8.jar` / `SkinsRestorer-15.12.6.jar` 改名后仍报「未识别 jar」（SkinsRestorer 因此误报「未部署」；**GriefPrevention3D 的 18.4.8→18.4.12 升级项被整条吞掉**）→ 已补 `GriefPrevention3D-`/`GriefPrevention-`/`SkinsRestorer-`/`deathchest-`/`BackOnDeath-`/`Vault-` 前缀。⚠️ **纪律：凡出现「未识别 jar」告警必须当场补映射**，否则静默漏报升级项；补完当场跑一次脚本确认告警消失。**另：本脚本只扫 MCSM 侧 jar，Exaroton 端 jar 版本从不检查**（2026-10-12 才发现 Exa 落后一大截）→ 待补 Exa 侧盘点；有差异时 cron agent 发飞书询问用户是否升级，升级走两端顺序：MCSM（测试）→ Exaroton（生产）（无玩家窗口）

11. **Modrinth 同一个 `version_number` 会有多条 version 对象（每 loader/渠道一条）**：Geyser 的 `2.12.1-b1316` 下同时挂着 `Geyser-Velocity.jar` 与 `Geyser-Spigot.jar` 两条独立记录。按「取第一条 version_number 匹配的」写脚本，只会拿到 Velocity 那条，后端 jar 静默缺失（下载脚本打印里少一行就能发现）。→ **匹配到 version_number 后要遍历该 number 的 ALL 条 version，按 `files[].filename` 选件**。
12. **Geyser 没有 `release` 类型**：其所有 build 都是 `version_type=beta`（渠道就这样），按「只收 release」过滤会把 Geyser 整项判成「无新版」。→ Geyser 例外处理：取最新 build（无论 beta/alpha），用 build 号比对；其余插件仍严守 release。
13. **Modrinth `loaders` 查询参数必须 URL 编码**：`f"...?loaders={json.dumps(['paper','spigot'])}"` 里 `json.dumps` 产生 `["paper", "spigot"]`（带空格）→ `http.client.InvalidURL: URL can't contain control characters`。用 `urllib.parse.urlencode({"loaders": json.dumps(loaders)})`。
14. **常用 slug 速查**（脚本映射表没覆盖时手动查）：`chunky`、`decentholograms`、`placeholderapi`、`toolstats`、`score`(SCore)、`executableevents`、`axgraves`、`voicechat`、`simple-login`、`griefprevention-3d-subdivisions`（GP3D，**不是** `griefprevention3d`——后者是无关老项目）。LuckPerms 不在 Modrinth 常规分发，走 `metadata.luckperms.net/data/all` 的 `downloads.bukkit`。

## 覆盖范围缺口

本脚本**只扫 MCSM 侧 jar**，**Exaroton 端 jar 版本从不检查**（2026-10-12 才发现 Exa 落后一大截）→ 已用 `exa_sync_plugins.py` + 周巡检第③部分补位。

有差异时 cron agent 发飞书询问是否升级；升级顺序 = MCSM（测试）→ Exaroton（生产），无玩家窗口。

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

一个插件从「自建 jar / 本地打包」改回跟上游 Release 时，`mc_version_check.py` 里有两处硬编码会把它永久钉在「不提示升级」档：

- `CHANNEL["<Plugin>"] = "local"` → 该行永远输出 `➖本地`，**上游发新版本也不会出现在 ⚠️ 里**；改为对应渠道（GitHub Release 用 `github` 并补 `latest["<Plugin>"] = api.github.com/repos/<owner>/<repo>/releases/latest` 的 `tag_name`）。
- `FNAME_NAME["<Plugin>"] = "<Plugin>-<旧版本>.jar"` → 升级后文件名不匹配会变成「未部署」+ 未识别 jar 告警；改成当前文件名（前缀兜底 `PREFIX_NAME` 也能挡，但精确表优先）。

验收 = 实跑一次脚本看到 `2.6.1  2.6.1  ✅` 这一行（部署侧与渠道侧都对上），不是只看 diff。
同一轮改的还有技能/仓库侧引用：见 `plugin-fork-upstream-pr.md` §10。

### 回答「哪些是本地构建」时还要补的两类盲区

- **映射表缺名 = 不进任何计数**：`FNAME_NAME`/`PREFIX_NAME` 没登记的自研或本地修补 jar 不会出现在表里，也不计入任何档（`RealTime` 是自研、`toolstats-*-fix` 是本地修补；`Chunky`/`DecentHolograms`/`PlaceholderAPI` 是第三方原版）。见坑 9/10：**「未识别 jar」告警本身就是漏报信号**。
- **Velocity 实例整个不在扫描范围**：脚本只扫 paper/folia，代理侧的自研与本地修补（`OrzMCLobby`、`limboapi-*-lightfix` 这类）永不出现在表里。

结论形状：先给「真·本地构建」清单，再单列「报告合并计入的 `➖稳定`/未部署」，最后补一句本次扫描盲区 —— 直接报一个总数会被追问到底哪几项。
