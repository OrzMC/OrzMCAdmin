---
name: orzmc
description: "MC 运维唯一入口：三端服务器运维、升级、巡检与基岩支持。"
version: 2.8.14
author: Hermes Agent
tags: [minecraft, papermc, server, maintenance, upgrade, plugin, exaroton, mcsm, luckperms, testing]
platforms: [macos, linux, windows]
required_commands: [java, curl, tar]
---


# OrzMC Minecraft 运维（统一技能）

> **技能治理（2026-08-11 用户决策）**：与 MC 运维强相关的知识一律落本技能（`references/` + `scripts/`），不再单独立技能。2026-12-19 已收编 `mcsm-instance-ops` / `velocity-plugin-dev` / `bedrock-raknet-diagnosis` / `orzmc-deploy-patterns` 四个独立技能。规则与发布流见 `references/skill-governance.md`、`references/skill-publish-flow.md`。
>
> **本 SKILL.md 只留决策路径**（速查 → 操作步骤 → Pitfalls → 验证）；专题知识一律在 `references/`，按下面的**主题分区索引**找。

## 知识索引（按主题分区）

> 每行 = 一篇正文档：**加粗行先看**。`references/` 根下的所有文档都必须在下方某区出现（自检项 ②）。

### 1. 入口与拓扑（代理 / 等待屋 / 基岩 / 网页 / 展示）

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/on-demand-sleep-wake.md` | **测试服当前入口（权威）**：OrzMCLobby 1.5.0 等待屋 + 按需睡醒 |
| `references/server-list-motd.md` | 服务器列表展示：MOTD / 人数 / 图标 + 文案口径 |
| `references/server-platform-selection.md` | 服务端选型：插件 / 模组 / 混合 |
| `references/client-version-range.md` | 「客户端能进哪些版本」判定法（三通道真值） |
| `references/velocity-panel-instance.md` | 面板实例运维：MCSM REST + Velocity 启动日志分诊 + 升级 |
| `references/velocity-plugin-dev.md` | 自研 Velocity 插件：开发 / 部署 / 验证 |
| `references/velocity-headless-client-probe.md` | headless 客户端探测（协议层验证） |
| `references/geyser-floodgate.md` | Geyser 基岩支持（当前 offline 直连） |
| `references/nethernet.md` | 基岩 NetherNet 新传输层迁移知识库 |
| `references/nethernet-port-matrix.md` | NetherNet 端口分工 / 映射示例 / 传输判定 |
| `references/bedrock-raknet.md` | 基岩 RakNet UDP 连不上的分层诊断（脚本在 `scripts/bedrock/`） |
| `references/eagler-client-access.md` | Eaglercraft 网页客户端接入（无代理层路线） |
| `references/eaglerxpaper.md` | 网页接入第二形态：EaglerXPaper（Paper 插件） |
| `references/eagler-build-from-source.md` | Eaglercraft 服务端 / 客户端源码自建（JDK 17 构建、新 MC 版本要不要重编、客户端来源） |
| `references/instance-ports.md` | 实例端口模型与审计（非默认端口 / 多实例并存） |
| `references/external-port-exposure.md` | 对外端口暴露面最小化 |
| `references/public-ingress-clash-tun.md` | 公网入口排障：配都对但连不上（Clash TUN 劫持） |
| `references/mcsm-instance-jar-restart.md` | 换插件 jar 并重启测试服实例 |

### 2. 后端与面板（Local / Exaroton / MCSM / Docker）

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/local-backend.md` | Local 后端：本机服务器操作 |
| `references/exaroton-backend.md` | Exaroton 云端后端（API 端点表 + 平台要点） |
| `references/mcsm-backend.md` | MCSM 面板 API 端点表 / 调用三坑 / 实例删除 |
| `references/mcsm-instance-ops.md` | **MCSM 实例级运维总入口**：改配置 / 端口 / 连通性 / 建实例 |
| `references/mcsm-instance-create-api.md` | 面板 API 建实例（端点 / 最小 payload / 迁移顺序） |
| `references/mcsm-proxy-entry-mode.md` | 实例在代理后面时的入口模式与回退 |
| `references/mcsm-modded-backends-and-proxies.md` | 模组服 / 混合服与代理的硬约束 |
| `references/mcsm-plugin-fresh-install.md` | 插件全新安装三阶段 + fork 退役审计 |
| `references/domestic-mcsm-log-runbook.md` | 国内服 MCSM（线上）启动日志判读手册 |
| `references/docker-service-lifecycle.md` | Docker 服务清单 / 重启自愈 / 手动启停 |
| `references/docker-log-rotation.md` | Docker 容器日志轮转（host daemon.json） |

### 3. 部署、升级与备份

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/deploy-layer-boundaries.md` | 部署分层：deploy 子模块管什么、什么必须手工做 |
| `references/orzmc-deploy-patterns.md` | 容器化部署编排套路（单 profile / 免克隆分发 / 引擎后端） |
| `references/deploy-backup-restore-drill.md` | 备份恢复演练（Release 树升级前后） |
| `references/deploy-version-audit.md` | 部署版本审计（运行树与 Release 对齐） |
| `references/deploy-service-data-migration.md` | 服务数据迁移（跨主机 / 跨引擎） |
| `references/deploy-windows-engine-backend.md` | Windows 引擎后端（WSL dockerd / 真实源 IP） |
| `references/upgrade-playbook.md` | OrzMCDeploy 版本升级规程 |
| `references/upgrade-package-layout.md` | 升级包分类布局（三端核心 + 代理插件） |
| `references/test-server-upgrade-sop.md` | 测试服 jar 升级 + 配置迁移 SOP |
| `references/backup-restore.md` | 备份 / 还原 / 自检 / 证书检查（`orzmc.sh` 命令） |
| `references/site-tls.md` | 站点层 TLS 供给（`orzmc.sh site`） |
| `references/site-manual.md` | 玩家手册（OrzMCSite） |
| `references/ezshops-official-2.6.md` | EzShops 官方版 2.6.x 换装与升级 |
| `references/ezshops-maven-build.md` | EzShops 本地构建与部署 |
| `references/plugin-mgmt.md` | 插件升级与配置迁移 |
| `references/dependency-upgrade-audit.md` | 插件依赖升级核查（发版前审计） |
| `references/shop-economy.md` | 商店经济防刷（EzShops 实例） |

### 4. 插件、构建与权限

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/plugin-build.md` | 插件源码构建与开发（Paper） |
| `references/plugin-debugging.md` | 插件 Bug 排查 |
| `references/plugin-fork-upstream-pr.md` | 第三方插件 fork 维护与上游 PR（含 §12 上游不活跃时：催 PR / 要维护权 / fork 自发布的判据） |
| `references/upstream-tracking.md` | **上游 PR/issue 台账**（2026-12-27 起；季度复查，渠道/token 现状） |
| `references/plugin-eol-audit.md` | 插件维护状态调研 |
| `references/plugin-sources.md` | 插件发布渠道清单（Modrinth / Hangar 覆盖） |
| `references/plugin-inventory.md` | 插件权限 / 指令清单（按插件分组） |
| `references/orzmc-plugin-features.md` | OrzMC 插件功能事实库（源码实证） |
| `references/orzmc-plugin-hangar.md` | OrzMC 插件版本渠道与升级 |
| `references/permission.md` | LuckPerms 权限体系（总览） |
| `references/permission-system.md` | OrzMC 权限系统设计（4 组方案） |
| `references/permission-impl.md` | 权限体系实现细节（集成 / Rank 模块 / 组配置） |
| `references/login-auth-plugins.md` | 登录认证插件选型（落盘 / ProtocolLib / Folia 风险） |
| `references/loginsecurity-build.md` | LoginSecurity 构建与事件排查 |
| `references/grimac-tuning.md` | GrimAC 反作弊配置调优 |
| `references/worldedit-safety.md` | WorldEdit 防崩服（投影调研 + 方案） |
| `references/world-height.md` | 世界高度调整 |
| `references/mca-toolchain.md` | MCA 级世界工具链（扫描 / 高度分析 / 槽位合并） |

### 5. 运维巡检、定时任务与技能治理

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/hermes-ops-endpoint.md` | 运维端职责边界 / cron 清单 / 脚本手术纪律 |
| `references/cron-script-layout.md` | 巡检脚本存放与 cron 入口（单真源 + stub） |
| `references/entry-monitoring.md` | 入口探针 / 周巡检手册（分层判定 / 退出码） |
| `references/three-end-config-drift.md` | 配置差异审计（两端模型 + 历史时间线） |
| `references/version-check-pitfalls.md` | mc_version_check.py 已知坑 |
| `references/skill-governance.md` | **技能治理决策**：版本纪律 / 真源与编辑纪律 / 测试归属 / 改口径同步面 |
| `references/skill-publish-flow.md` | 技能发布流（B → 技能仓 → monorepo 子模块）+ **OrzMCDeploy 同构发版流**（源码/CHANGELOG → PR → tag/Release → 回填运行树 → 指针 PR） |
| `references/skill-selfcheck-hygiene.md` | 每日自检怎么判绿 + 写文档硬约束 |
| `references/easybot-gateway.md` | EasyBot IM 网关运维 |
| `references/easybot-delivery-verify.md` | 验证 EasyBot 通知发送 |
| `references/group-message-style.md` | 群消息样式规范 |
| `references/changelog-archive.md` | 技能变更记录存档（更早版本） |
| `references/upstream-issue-filing.md` | 把问题整理成上游 issue（短 issue 纪律 + **「是上游还是我们用错」五步取证链**） |
| `references/upstream-issues.md` | 上游问题清单（交上游用） |
| `references/review-framework.md` | 审核框架与 PR 审查清单 |

### 6. 性能、实体与世界

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/performance.md` | 服务器性能诊断 |
| `references/spark-analysis.md` | Spark 性能分析（命令 / JSON / 判断 / 踩坑） |
| `references/entity-statistics.md` | 快速实体统计 |
| `references/entity-diagnostics.md` | 服务器侧实体统计与卡顿定位 |
| `references/entity-portal.md` | 实体 / 传送门行为 |
| `references/orzmc-entity-teleport-tnt.md` | OrzMC 实体传送可配置化 + TNT 通知聚合 |
| `references/teleport-bow-chunk-analysis.md` | 传送弓「未加载区块无法传送」根因（案例） |
| `references/command-block-inventory.md` | 命令方块全量梳理（世界扫描） |

### 7. 测试与排障工具

| 文档 | 什么时候看 / 讲什么 |
|:--|:--|
| `references/testing.md` | 插件测试体系（总览） |
| `references/plugin-e2e-testing.md` | PaperMC 插件端到端测试方案调研 |
| `references/java-test-pitfalls.md` | Java 测试编译与单测运行时陷阱 |
| `references/papermc-tabcomplete-testing.md` | mineflayer 协议层验证 Tab 补全 |
| `references/mineflayer-bot.md` | 机器人玩家（Mineflayer）运维视角 |
| `references/coding-agents.md` | AI 编码智能体协作（Claude Code） |

### 8. 历史归档（`references/archive/`，22 篇）

> 自标「已退役 / 快照 / 一次性案例」的文档移到这里：仍可 `read_file` 追溯，但**不占上面的索引、不再维护**；查证历史结论时再看。
> `config-drift-report-20261019`、`config-drift-report-20261026`、`config-drift-report-20261026-0942-degraded`、`config-drift-report-20261102`、`config-drift-report-20261109`、`config-drift-report-20261116`、`config-sync`、`context-trap-case-study`、`cross-carrier-networking`、`deathchest-fix`、`deathchest-regression`、`ezshops-build-test`、`folia-experiment`、`git-submodule-sync`、`lobby-hub-retired`、`lobby-hub-topology`、`mcsm-start-rcon`、`orzmc-acceptance-20260806`、`orzmc-repo`、`platform-migration`、`plugin-baseline-legacy`、`version-baseline-history`

## 停复起与还原的硬约束

- **`stop` → `up` 不拉起 MCSManager 实例**（2026-12-14 起 `autoStart=true`，但 `stop` 后由 **OrzMCLobby** 在玩家进服时才 `open`；人别手动去拉，也别改 idle 让它常驻）。
  实例「睡着」是正常态：**巡检看到 `status=0` 不要报警、更不要自动拉起**（详见「按需睡醒」节）。
  容器 5/5 Up + 面板 200 + TLS 200 + `doctor` 全绿只说明**平台在跑**；`docker exec orzmc-mcsmanager-daemon sh -c 'ps aux | grep -c "[j]ava"'` 为 0 就是**世界没在跑**。
  任何停复起/升级/还原的汇报都必须显式写「实例需人工在面板启动」。
- **面板凭据永不进聊天**：要面板交互就给「你去点」或「开 API Key 后我脚本化」两条路，绝不索要密码；
  MCSM v4 daemon 直连没有公开的 `POST /api/instance/start`（实测 `Not Found`），别据此写自动化。
- **恢复验收分两级**：文件级（不停机，另起同名兄弟目录）与启动级（占端口，要窗口）。只做完前级时汇报必须写「启动未验」。recipe 见 `references/backup-restore.md`。

## 最近变更（v2.x）

| 版本 | 日期 | 变更 |
|:--|:--|:--|
| 2.8.14 | 2026-12-29 | **Geyser 广播地址 fake-ip 根治落到 OrzMCDeploy 0.8.6**：生成器 `lib/eagler.sh` 新增 `eagler_resolve_public_ipv4`（经 1.1.1.1/8.8.8.8 DoH JSON 端点、`--noproxy`）+ `eagler_is_public_ipv4`（拒私网/环回/CGNAT/198.18.0.0/15 等特殊网段），`advertise-addresses` 改写字面 `<IPv4>:<端口>`，`up` 打印 `Geyser 广播地址: <域名> → x.x.x.x:19132`；DoH 全失败 warn 回落域名写法。与 watchdog 的 `nethernet_advertise_sync.py` 段结论一致，不再互相覆盖（此前 up 写域名 → 守护写 IP → 每 5m 反复）。同步 `docs/eaglercraft-deploy.md` §9/§10（删掉「compose.site.yaml 给代理容器指 dns」的失效做法，ADR-040 后代理是面板实例改不了容器 DNS）+ `tests/windows_ci.sh` 4 组用例 |
| 2.8.13 | 2026-12-29 | **`orzmc.sh up` 会重写 Geyser 的 `advertise-addresses` 成域名 → 基岩信令瘫**（SKILL.md Pitfalls Clash/TUN 条 + `references/upgrade-playbook.md` 验收节）：容器内解 `dev.{SERVER_NAME}.cn` 得 Clash fake-ip `198.18.x.x`，Geyser 报 `Built-in signaling could not start … special purpose`，Java 入口照常所以易漏检。规则：每次 `up` 后必查该字段，改成 `["<LAN_HOST_IP>", "<DoH 查到的公网IP>:19132"]` 并经面板 `stop`→`open` 重启 velocity；根治要落在 Clash `fake-ip-filter` 或 deploy 生成器用外部 DoH 解析。并补：`dev.{SERVER_NAME}.cn` 回 404 是网页入口正常现象（WS 握手才 101）、`status --probe` 的「经 LAN IP」WARN 是 TUN 环境基线 |
| 2.8.12 | 2026-12-29 | **OrzMCDeploy 发版流入档**（`references/skill-publish-flow.md`）：改生成器不改产物（运行树 `E:/deploy/orzmc` 会被下个 Release 原地覆盖，站点生成物改前先 `.bak`）；完整下沉 = 源码+`CHANGELOG`+`docs` 同一笔 → PR → squash → annotated tag 触发 Release → `gh release view/download` + `sha256sum -c` + diff/grep 回读 → 回填运行副本；技能指针与 deploy 指针各走一条 PR，`git add` 点名路径（工作区常带别的脏子模块）；本地 `windows_ci.sh` 在 MSYS 下的既有失败以 CI 为准并如实汇报；并记「别把改动直接 cp 进子模块工作区」的脏树处置 |
| 2.8.11 | 2026-12-29 | **Caddy DNS-01 `timed out waiting for record to fully propagate` 根因 + 修法**（`references/site-tls.md` 坑 10）：不是因为 token 权限 —— CF zone SOA minimum 1800s，传播检查第一次查在 TXT 可见前拿到 NXDOMAIN 就被负缓存 30 分钟，默认 2 分钟超时里反复命中。`deploy/lib/site.sh` 生成的 tls 块加 `resolvers 1.1.1.1 8.8.8.8` + `propagation_timeout 5m` + `propagation_delay 15s`（`tls` 子指令，不是 `dns` 块选项），已 `site apply` 热重载，4 张证书均 43–89 天正常 |
| 2.8.10 | 2026-12-28 | **周报流水线三处修补**：① `mc_ping_probe.py` 全文收进 `main()` + `__main__` 守卫（此前被 `import` 时拿 `sys.argv` 当 host 打全网探测，且 Windows `ping` GBK 输出导致 UnicodeDecodeError），`players_online()` 改按 `(ok,rtt,info)` 三元组取值（此前 `st.get` 抛异常 → `--require-idle` 保护形同虚设）；② Geyser-Spigot 改从 GeyserMC 官方 API 的 `spigot` 平台取（Modrinth 的 geyser 版本只挂 Velocity jar），验收 needle 仅在实装时加；③ 周报：Paper 落后与升级段结果交叉核对、配置漂移只算两端都有的文件（单端独有另计）、`⚠️ 有更新可用` 入表入待办、GriefPrevention3D Modrinth slug 改 `griefprevention-3d`、巡检 RCON 端口未发布不再当 🔴 |
| 2.8.9 | 2026-12-27 | **上游台账落盘**（`references/upstream-tracking.md`）：DeathChest #102（已 ping + 问 collaborator）、LoginSecurity PR #379（fork 3.4.0 已发版）、LimboAPI issue #285 追评 + #286/#287 无评论被关（master 仍用 `this.mask` → 继续 lightfix）、GetMeHome/ToolStats 无需跟进；记了「本机无 Modrinth/Hangar token，项目页待人工建」与季度复查节奏（下次 2027-03-27）|
| 2.8.7 | 2026-12-27 | **「-fix 后缀 ≠ 本地修补」口径纠正**：`toolstats-2.0.8-fix` 与 Modrinth 官方资产 sha256 逐字节一致 → 是上游作者自己发的 hotfix（删 3 条遗留 `logger.info`），不是本地修补，也不是我们改的；判定法（sha256 对官方资产 → 解包 diff + `javap` 比常量 → releases+commits 判上游是否已收尾）入 `references/plugin-fork-upstream-pr.md` §9.0，归类表在 `references/plugin-sources.md` 已改；同时 `mc_version_check.py` 补登 `ToolStats`/`Chunky`/`DecentHolograms`(slug `decentholograms` 无连字符)/`PlaceholderAPI`→modrinth、`RealTime`→local，消除它们长期落在「未识别 jar」告警里的假盲区；`version-check-pitfalls.md` 同步纠正 |
| 2.8.6 | 2026-12-27 | **Eaglercraft 服务端 / 客户端自建入档**（`references/eagler-build-from-source.md`）：① 上游 `lax1dude/eaglerxserver` 自建实测 —— **必须用 JDK 17 启 Gradle**（默认 java 25 → `Unsupported class file major version 69`，Gradle 8.5 读不了），`JAVA_HOME=~/.gradle/jdks/eclipse_adoptium-17-amd64-windows.2` + `./gradlew core:shadowJar --no-daemon` 2~3 分钟出 `core/build/libs/EaglerXServer.jar`，单 jar 含 plugin.yml/bungee.yml/velocity-plugin.json 三平台；② **MC 出新版本不需要重编该 jar** —— 它跟 Eaglercraft 协议不跟 MC 版本（`max_minecraft_protocol_v5=-1`，26.3 客户端 protocol 777 由 1.1.1 承载），新版靠后端 Paper + ViaVersion；③ 客户端来源与自建：1.8 workspace `src/game/java` 1463 文件、gradle 任务 `makeMainOfflineDownload` / `makeMainWasmClientBundle`；追新 MC 版本 = 重做平台移植，社区 26.x 仓未验证、1.12.2 workspace 与 mil1dude/source-code 已 DMCA(451)；④ `references/plugin-sources.md` 新增「非市场官方版三分类判据」（自研 / tools fork 自构建 / 本地修补 fix·lightfix）+ 盘点盲区（脚本不扫 Velocity 实例；未登记的 jar 落「未识别」告警，后已补登，见 2.8.7） |
| 2.8.5 | 2026-12-26 | **LimboAPI 自编译与灰度三条硬规则**（`references/velocity-plugin-dev.md` §4/§4.1/§5）：① **协议门槛由 base 决定** —— `LimboAPI.java` 的 `SUPPORTED_MAXIMUM_PROTOCOL_VERSION_NUMBER` 是硬编码常量，启动时与代理协议上限比对，不满足就 `Please update Velocity` 并自调 `shutdown()` → 代理掉线、依赖 `limboapi` 的插件全报 not found（`autoRestart=true` 时崩溃循环）；含 26.4 支持的提交把它抬到 778，只能在 Velocity 4.4.x 上跑 → 编前先 grep 该常量并对照在用 Velocity；往旧代理回滚/灰度的 base 只能是正式 tag `1.2.0`，灰度 dev-build 的前提是先把代理升到匹配版本。② **Windows datagen 挂起根因 = gradle 没消费子进程 stdout**（`commandLine.execute([], parent).waitFor()`，4KB 管道写满即阻塞，`jstack` 见线程停在 `ProcessImpl.waitFor`）→ 改 `p.consumeProcessOutput(); p.waitFor();`；`plugin/build/` 缓存跳分支共享，逆着 base 重编前清 `generated/minecraft/mapping` 与 `resources/main/mapping`。③ **覆盖 jar 前必须先用 `cp` 拷出独立 `.bak-*`** —— 运行中 JVM 不让 rename（`WinError 32`）却能 `open(wb)` 覆盖，就地覆盖会把唯一可用包销毁，新包起不来只能重编 |
| 2.8.4 | 2026-12-26 | **LimboAPI 本地补丁重放到上游 dev-build 的重编流程入档**（`references/velocity-plugin-dev.md` §4.1）：`git checkout -b devbuild-<sha>-light <sha>` + cherry-pick 光照补丁（gson 补丁上游已吸收，**重放时丢掉**）；`:plugin:build -x test` 要**后台跑**——它按 20+ 个 MC 版本逐个下载 server.jar 做 datagen，十几分钟起步，**前台超时不会杀子进程**，残留构建与新构建同时 datagen 同一版本会让 datagen JVM 在打出 `All providers took … ms` 后挂死、`plugin/build/libs/` 恒空 → 重跑前先查 `java.exe` 命令行里的 `minecraft\<ver>\server.jar` 并逐个 `taskkill /F /PID`；进度看 `plugin/build/minecraft/<ver>/generated/{reports/blocks.json,data/minecraft/tags}` 是否齐，不看回显 |
| 2.8.3 | 2026-12-26 | **LimboAPI 上游跟踪与本地补丁账本入档**（`references/velocity-plugin-dev.md` §4）：本机 lightfix jar 来自 `E:/dev/LimboAPI` 本地 fork，两条补丁记账（chunk light mask 按 light section 索引对齐；保留 Gson `LinkedTreeMap`）；判定“上游已修”固定三连 —— releases → `commits?since=` → `commits?path=<源文件>` 并把 master 源码取回逐段对读，**不拿 release note / PR 状态当证据（自己关掉的 PR ≠ 已修，issue 没提但源码改了也算已修）**；升级取舍：已吸收的补丁丢掉、未吸收的重放到新 base 重编 |


> 📜 更早变更（2.3.2 – 2.8.3）→ `references/changelog-archive.md`。本体只留最近 3 条（SKILL.md 撞过 100K 字符硬限）；新增条目把表尾移入 archive。


## 巡检体系（六部分）

| 部分 | 脚本 | 关键点 |
|:--|:--|:--|
| ① 配置审查 | **Windows** `%LOCALAPPDATA%\hermes\scripts\orzmc_config_audit.py`（周一总报告第 1 段，cron `orzmc-monday-report` 周一 09:15） | **2026-11-16 迁 Windows 后改为本机直读**：基准 = `InstanceData/<paper uuid>/` 本地遍历，入口 Geyser 取代理侧 `Geyser-Velocity/config.yml`（存在即 proxy 模式），对比 = Exaroton API；报告落 `E:/orzmc/reports/` + 交付目录两处（公网 IP 自动脱敏），**交付口径 = `config-audit-latest.md` 每次无条件覆盖 + 带时间戳快照 `config-audit-<yyyyMMdd-HHmm>.md` 每次也写、滚动只留最近 3 份**（2.6.13，与 selfcheck 同策略）。旧 Mac 版 `orzmc_config_audit.sh + cmp3/fetch3_ssh.py` 已归档（`.archive-20261116/`），不再运行 |
| ② 插件质量 | **Windows** `orzmc_quality_report.py`（**按需手动，不挂 cron**） | 依赖 Windows 本机 Temurin JDK 25（`E:/orzmc/tools/jdk25`）+ 仓库克隆 `E:/orzmc/src/OrzMC/plugin`；gradle 走 `gradlew.bat`。**2026-11-16 老板决策：单测/构建不纳入周巡检**——回归由 OrzMCPlugin 仓库自身 CI（build + e2e-paper/player/lp/im + folia-smoke）保证，本脚本只在「想在本机看覆盖率/复现失败用例」时手动跑 |
| ③ 版本巡检 | **Windows** `mc_version_check.py`（周一总报告第 2 段，cron `orzmc-monday-report`） | 部署侧读**本机实例 jar 文件名**（`mcsm_env.py` 本地适配器提供 `mcsm_list`），渠道侧仍查上游 release；release-only 语义不变 |
| ④ 健康体检 | `orzmc_weekly_patrol.py`（Windows，周一总报告第 4 段，cron `orzmc-monday-report` 周一 09:15；也可单独手跑） | 日志 SEVERE/加载失败、Geyser `Started on UDP`、NetherNet 警告、备份堆积/磁盘水位、TPS/在线人数（**休眠实例没有 TPS/人数，属正常，按 💤 报**）；Mac 版 `orzmc_weekly_health.py` 未迁（与 patrol 重叠，已归档） |
| ⑤ **连通性体检** | **Windows** `connectivity_check.py` |**Java + 基岩双协议一次跑完**：DNS（自动绕本机 TUN fake-IP）/ Java 协议握手 / RakNet Pong（旧）/ NetherNet 信令 `GET /v1/join`（新）/ 基岩端口 HTTPS 信令 / 可选 `--external` 公网 TCP 外部节点。**自动识别测试服运行模式**：`proxy`（统一代理 Velocity）→ 只测入口 25565/19132 + 后端 RCON 25575/25576 可连性，**不再探测 25566/19133 旧端口**；`direct` → 旧双实例目标。`ORZMC_LAN_HOST` 在 Windows 上必须是 **127.0.0.1**（Windows 侧 Mihomo TUN 会劫持发往自身 LAN IP 的包，探测 {LAN_IP} 会全线超时） |

| ⑥ **全栈自检** | **Windows** `skills/gaming/orzmc/scripts/orzmc_selfcheck.py`（cron `orzmc-selfcheck`，每天 08:30，`ca0e89c8579d`） | 8 项一次跑完：技能版本/文件数 + `skill_self_check` 结论、cron 全量 job（挑出 disabled / last_status≠ok）、交付目录可选级 + 真写测试、容器（velocity/caddy/easybot 应 Up）+ paper/folia 应 stopped、入口 25565/19132 **TCP 实连**、jar 文件名 vs 版本基线、jdk/gradle/node/git、`E:/orzmc/reports` 新鲜度。**每次运行都无条件覆盖 `orzmc-selfcheck-latest.md`**（latest 永远 = 最近一次真实结论，全绿后也必须变回全绿，不许停在旧告警上）；带时间戳快照 `orzmc-selfcheck-<yyyyMMdd-HHmm>.md` **只在有 ⚠️/❌ 时才写**，滚动**最多留 3 份**（第 4 份起删最旧的），全绿不产生新快照；19132 **只做 TCP 实连**，UDP 侧由 `orzmc-entry-probe` 的 `GET /v1/join` 覆盖（两处不重复探测）；SSH/服务会话（Session 0）看不到 `S:` 属正常——映射盘是会话级资源，该项降级为 ℹ️，不计 ⚠️、不影响退出码，真正该报的是「交互会话里也看不到 S:」；`--json` / `--no-deliver` 可选。cron 侧只放转发 stub（`%LOCALAPPDATA%\hermes\scripts\orzmc_selfcheck.py`），真源仍在本技能目录 |

> 🖥️ **巡检端归属（2026-11-16 老板决策 #1 全量迁移）**：orzmc 的巡检 / 升级 / 配置审查 / 版本核对 / 交付打包**全部在 Windows Hermes**（%LOCALAPPDATA%\hermes）执行，Mac 端 cron 已暂停、脚本已归档（只读）。Windows 端不需要 SSH、不需要面板 files API——实例目录与代理配置都在本机。

> 🧭 **版本纪律 / 技能真源与编辑纪律 / 测试归属 / 改「运行态口径」的同步面** → 已外迁 `references/skill-governance.md`（改技能、改版本、改口径前必读）。


## 按需睡醒（等待屋，2026-12-14 起权威）

> 老板定的形态：**「玩家在没有服务器启动时会进入等待屋，服务器启动后会自动加入，并在无玩家在线时自动停服」**。
> 细节（配置原文、日志逐条口径、排障顺序、Hub 退役对照）→ `references/on-demand-sleep-wake.md`。

```
玩家(Java/基岩/网页) ──25565/tcp · 19132/tcp+udp──▶ orzmc-velocity（唯一常驻实例）
                                                   ├ OrzMCLobby 1.5.0（等待屋 + 启停决策）
                                                   ├ LimboAPI 1.2.0-lightfix（等待屋底座）
                                                   ├ [servers] paper → PaperMC 实例（睡着时 status=0）
                                                   └ [servers] folia → FoliaMC 实例（睡着时 status=0）
```

- **常驻的只有 velocity**；paper/folia 平时是睡着的容器，没有宿主端口，换乘只走代理 `/server`。
- 三处真值：`InstanceData/e09d9243…/plugins/orzmclobby/config.yml`（等待屋外观 + `targets`）、同目录 `secrets.yml`（`panelKey`，供 `${secret:panelKey}`）、面板实例配置（真正启停由面板执行）。
- **睡醒判据**：`pingIntervalMs` 探 `ServerPing` → `players=0` 持续 `emptyMinutes(5)` 且已活满 `minUptimeMinutes(10)` 且过 `sleepCooldownSeconds(60)` → 发面板 `stop`；玩家进服/logging 时发现睡着 → 退避 `[20,40,80]s` 发面板 `open`，就绪后自动送进服。
- **玩家视角**：睡着时进服 = 石砖等待厅 + BossBar 进度条（上限 `waitingRoomMaxWaitSeconds=900`）；就绪 = 标题「服务器已就绪」+ 铃声 + 自动传送。
- **巡检口径（三条，别再按老口径报红）**：
  1. paper/folia `status=0` 是**正常休眠**，给 ✅，不进告警、不进待办；
  2. 只有「运行中且长时间 0 人在线」才 ⚠️（说明休眠失效）；
  3. **巡检绝不自动拉起/停止实例**（只有 OrzMCLobby 有启停权）。
- **已失效的旧结论**：① Hub 实例（`39f8c190…`/NanoLimbo）已删除，别再找；② 「`autoStart=false` 刻意如此」不成立——三实例现为 `autoStart=true`、`autoRestart=false`（velocity true）；③ 「实例没在跑 ⇒ 玩家进不去」不成立，睡着时玩家进等待厅。

## 三端拓扑（2026-10-19 老板确认，权威）

| 端点 | 域名 | 托管方式 | 角色 / 说明 |
|:--|:--|:--|:--|
| **本地测试服** | `dev.{SERVER_NAME}.cn` | 本机 MCSM 面板（Win 宿主 `E:/orzmc`；实例 `papermc-test` + `folia-test`） | 升级/插件/基岩/NetherNet 的实测场；家宽动态 IP + DDNS；官网 `show_address=false`（地址隐藏） |
| **国内服（线上生产）** | `{SERVER_HOST}` | **MCSM 面板托管** | 国内玩家生产环境；运维走 MCSM API；基岩 **`transport: both`**（`webrtc-port: 19134`），`advertise-addresses` **必须显式写 `["<域名>:19134"]`（端口 = webrtc-port，不是 port）** —— 留空靠 STUN 会下发错地址（2026-11-02 实测的连不上真因）；放行 TCP 19132 + UDP 19132 + UDP 19134；新旧客户端都能进 |
| **海外服（线上生产）** | `paper.{SERVER_NAME}.cn` | **Exaroton 托管** | 海外玩家生产环境；核心由面板管理（不能上传核心 jar），插件走 `plugins/update/` |

⚠️ **生产服没有执行入口时怎么收尾**：`{SERVER_HOST}` 走 MCSM 面板、无 APIKey/账号拿不到，则改监听端口、切基岩传输方式这类事**无法由本机执行**。此时不要以「做不了」结束，固定给两条路让老板拍板：① 提供面板账号或临时 APIKey，我来做并逐项实测回报；② 我出一份照点即可的手册（含回滚步骤与验证命令）。同时先实测面板端口是否可达（`curl -o /dev/null -w '%{http_code}' http://<ip>:23333/`，200 = 面板活着，问题只在凭据），并顺带核对外网端口是否真封（`timeout` ≠ `refused`：refused 是无映射、timeout 是被封）。

**已下线**：腾讯云中转机 2 台（正式 + 试用，2026-10-19 老板确认销毁）→ **frps 中转链路不再运行**；`references/archive/cross-carrier-networking.md` 中的方案/工具链仍可复用，重建时按该文顶部清单执行。
**已核实（2026-10-19，本机 Windows 宿主实查）**：无 frpc 计划任务（`schtasks` 无匹配）、无 frpc 服务（`sc query` 无匹配）、无 `~/OrzMC/proxy` 目录 → **该宿主未部署 frpc 客户端，不存在指向旧中转 IP 的残留配置**。

**查询现状的可靠方法**（本机 Clash TUN 会把域名解析成 `198.18.x` fake-IP，`ping`/`nslookup` 结果不可信）：
```bash
curl -s -H 'accept: application/dns-json' \
  'https://1.1.1.1/dns-query?name=<域名>&type=A'
```

## 使用时机
- 用户要创建新的 PaperMC 服务器（本机/Exaroton/MCSM）
- 用户要升级 PaperMC 服务端版本或构建
- 用户要安装/更新/卸载插件
- 用户要备份或查看服务器状态/日志
- 用户要排查性能/卡顿（→ `references/spark-analysis.md`）
- 用户要统计实体或定位 FPS 问题（→ `references/entity-statistics.md`）
- 用户要机器人玩家/自动操作（→ `references/mineflayer-bot.md`）

## 架构：一套动作，三种后端

```
统一动作: create / status / start / stop / restart / logs
         upgrade / plugin / backup / command
              │
    ┌─────────┼──────────┐
    ▼         ▼          ▼
  local    exaroton    mcsm
  本机目录   云端API    面板API
```

后端通过环境变量 `PAPER_BACKEND` 选择（默认 `local`）：
- `local` — 本机目录操作（`PAPER_DIR`）→ `references/local-backend.md`
- `exaroton` — Exaroton 云端（`EXAROTON_API_KEY` + `EXAROTON_SERVER_ID`）→ `references/exaroton-backend.md`
- `mcsm` — MCSManager 面板（`MCSM_URL` + `MCSM_API_KEY` + `MCSM_INSTANCE_ID`）→ `references/mcsm-backend.md`

## 关键事实（当前基线 2026-12-14）

> 🔄 **本地测试服拓扑 = MCSM 本机栈（2026-09-03 全量迁移完成）**：原裸跑 `~/minecraft-server`/`~/folia-test`（start.sh/screen 启动）已删除，测试服改由本机 MCSM 面板 **mcs.{SERVER_NAME}.cn** 管理——双 Docker 实例 **`papermc-test`**（uuid `716c2fb712154c36ba5ab0f1480d3f87`，Paper 26.2）与 **`folia-test`**（uuid `8A932DD47F4D42AAAD6A6A9A5FAD2A91`，Folia 26.2），**各自独立地图，可同时运行**（2026-09-11 核实：两容器各挂自己的 `InstanceData/<uuid>`，无共享 world 卷；`world` 目录 inode 不同、各 ~2.1G；实测 Paper 25565/19132 + Folia 25566/19133 同时在线双通道均通）。实例数据在宿主 `/Users/Shared/orzmc/mcsmanager/daemon/data/InstanceData/<uuid>/`（含 server.properties/plugins/logs 完整服务端，**宿主侧直接可见可操作**）。**本 SKILL 中所有「本地测试服/本地双服/本地已改+重启」如无特别说明均指这两个实例**（jar/插件部署 = 直接 cp 实例目录 + 面板重启实例；启停 = 面板操作）。五连坑/克隆实例法/详细路径见 `references/testing.md`「MCSM 本地栈 Docker 实例」节。

> 🆕 **2026-11-12 起本地测试服入口变成「统一代理」（ADR-036，Windows 端实测形状）**：容器 **`orzmc-velocity`**（Velocity + Geyser-Velocity 2.12.1 + EaglercraftXServer）持有公网 `25565/tcp`、`19132/tcp+udp`；两个 MCSM 实例**不再发布 Java 端口**（RCON 已于 2026-11-19 关闭并移除端口映射，只剩语音 `24454/udp`），代理按容器名 `MCSM-716c2f:25565`（lobby=Paper）、`MCSM-8A932D:25565`（survival=Folia）回源，`VELOCITY_TRY=lobby`。基岩走 `transport: nethernet` + `webrtc-port: 0`（单端口，**没有 19134**），网页客户端走 `https://dev.{SERVER_NAME}.cn`（宿主 443，Caddy `orzmc-caddy` 反代，101=活）。实例内 `Geyser-Spigot` 被自动停用（日志 `Geyser is disabled due to Velocity`），基岩 advertise 只在代理侧 `eagler/proxy/plugins/Geyser-Velocity/config.yml`。开关 `.env`：`ENABLE_VELOCITY` / `ENABLE_EAGLER` / `EAGLER_GEYSER_TRANSPORT` / `EAGLER_PUBLIC_HOST`。切换记录 `eagler/CUTOVER-20261112.md`，细节见`references/mcsm-proxy-entry-mode.md`。
>
> 🆕🆕 **2026-12-14 入口再改：Hub 实例退役，入口 = velocity 内的 OrzMCLobby 等待屋** —— panel 实例从 4 个降到 3 个（`PaperMC`/`FoliaMC`/`Velocity`，Hub 已删）；`velocity.toml` 的 `try = ["paper"]`；paper/folia 平时 `status=0`（睡），玩家连 25565/19132 进 Limbo 等待厅，插件按空载 5min + 起步满 10min 打面板 `stop`、有人进服退避 `[20,40,80]s` 打 `open`。**别再按「实例必须常驻」判故障**；细节 `references/on-demand-sleep-wake.md`。

> ⚠️⚠️ **2026-09-12 拓扑更正：面板栈本体已迁 Windows（`E:/orzmc`，见 `references/archive/platform-migration.md`）** —— `mcs.{SERVER_NAME}.cn` 现指向 Windows 上的 MCSM（web `10.18.0` / daemon `4.18.0`），Mac 上 `/Users/Shared/orzmc/...` 只是**迁移前的历史副本（勿直读、勿据此判断线上状态）**；Mac 已无 docker。**操作一律走 MCSM API**（凭据 `~/.hermes/.env` 的 `MCSM_LOCAL_*`）：`instance.status` 3=运行中 / `files/list|download|mkdir|copy|move|delete` / `files/download_from_url` / `files/upload` / `protected_instance/open|stop|command`。升级实测流程 + 配置迁移 + 备份清理 → `references/test-server-upgrade-sop.md`；配置补键工具 `scripts/config_merge_defaults.py`。
> ⚠️ **面板可达性依赖 Windows 侧 `cloudflared` 隧道**：2026-09-28 / 10-12 两次 `HTTP 530 + error 1033`（Argo Tunnel error）故障 → **周巡检静默空转**（配置拉取 0 文件、版本巡检部署侧全空，脚本仍报 `ok`）。**老板已于 2026-10-12 在 Windows 侧加自愈守护**。排查法：`curl -o /dev/null -w '%{http_code}' https://mcs.{SERVER_NAME}.cn/`（同域 `orzmc.{SERVER_NAME}.cn` 200 而 mcs 530 = 仅面板隧道故障）；⚠️ **巡检报告若出现「MCSM 端 0 文件 / 全部插件未部署」= 故障信号，须先探面板再下结论**。
> 🔑 **2026-10-26 新增同类假阴性：面板 apiKey 被轮换** —— `~/.hermes/.env` 的 `MCSM_LOCAL_API_KEY` 失效时表现与隧道故障相同（`mc_version_check.py` 全部「未部署」、审计扫描 0 清单项，均不报错）。**三秒判定法**：`GET /api/auth?apikey=<key>` → `403 {"data":"密钥不正确"}` 即密钥失效（vs 隧道故障是 curl 5xx/超时）。面板侧真值在 Windows `E:\orzmc\mcsmanager\web\data\User\<uuid>.json` 的 `apiKey` 字段（`ssh win` 可读，用户 joker=实例归属者 / admin=超管）；`.env` 在 cron 模式下被安全策略禁止写入，应急可用「环境变量 + `mcsm_env._load_env` 打补丁」在内存层覆盖跑一轮，但**必须请老板更新 .env**（否则下周继续盲飞）。⚠️ 同期面板 `files/list` 单次延迟 5.7~37s、`files/download` 签发大量失败 → 全量递归扫描（~70 次 list）跑不完，改定点拉取（核心 7 件 + 关键插件配置）。
> 🆕🔑 **2026-10-26 晚巡检实证：MCSM 配置/版本数据的首选源 = SSH 直读 Windows 实例目录，不是面板 API**。面板 `files/list` 实测 3.7~135s 抖动（26 次调用中位 8.6s），`files/download` 签发+拉流 2/5 失败、单文件 111~135s → 全量（58 件）拉不完；而 `ssh win`（{LAN_IP} / User WangA）→ `E:\orzmc\mcsmanager\daemon\data\InstanceData\<uuid>\` 直接 `tar -cf - -T <清单>` 打包回传 **58/58 秒级全取**。**纪律：① 「list 超时 8s」在慢响应期不成立（会砍掉约一半数据），实际用「8s 首档 + 50s 复审」；② 需要全量配置/部署版本时先试 SSH 直读，面板 API 仅作 SSH 不可用时兜底；③ jar 版本盘点也走 SSH `Get-ChildItem`（比签名单文件快 100 倍）。** 脚本化改造（审计 + 版本巡检默认走 SSH）列入待决策。
> 🔴 **2026-11-02 周巡检：面板 `/download` 数据通道整体 502（不再是"慢/偶发失败"，而是全量失败）**。症状：`api/files/download` 签发 **200 + password 正常**，但 `GET https://mcs.{SERVER_NAME}.cn/download/<password>/<file>` **一律 502 Bad Gateway**（59/59），http 直连则 `RemoteDisconnected`；同时 `/api/overview` 200、`service/remote_services_list` `available:true`、`files/list` 正常 → **不是密钥/隧道/daemon 故障，而是该下载路由打通不到 daemon**。`orzmc_config_audit.sh` 因此每周必然 `STATUS: ❌ FAIL(MCSM 0 文件)`（静默降级，报告里全是"基准端缺失"）。**处置：SSH 直读兜底已实战有效**（`scp` 清单文件到 `C:\Users\WangA\hermes-tmp\`，`ssh win` 里 `cd /d <实例目录> && tar -cf - -T <清单>` 重定向回本机解包，66/66 秒级），待给 `fetch3_configs.fetch_mcsm` 加 SSH fallback（待决策 #1，见 `references/archive/config-drift-report-20261102.md`）。
> 🆕🆕 **2026-11-21 第九轮升级后基线（历史，已被下一条取代）**：**paper** = Paper **26.3-257（STABLE）** + Geyser-Spigot **b1306**（实例内、代理模式下检测到 Velocity 后自禁用）+ ViaRewind 4.2.0 + WG 7.0.21 + OrzMC 1.0.31-dev.435；**folia** = Folia **26.3-26（STABLE）** + Geyser-Spigot **b1306** + EE 3.26.11.15 + SCore 5.26.11.15 + WG 7.0.19；**入口代理** = Velocity **4.3.1-45（4.3.1 稳定线唯一 build，本批未动）** + Geyser-Velocity **b1306** + EaglercraftXServer 1.1.1；**Exa** = 本批同步后回填。三实例常驻（面板 status=3），启动验收实测：paper `Done (114.77s)`、folia `Done (109.54s)`、velocity `Done (6.57s)` + Geyser `Done (5.04s)`（signaling `0.0.0.0:19132`）。升级件 sha256 测试服 6/6 一致；旧件备份 `E:/orzmc-backups/pre-upgrade-20261121`；本批升级包 `E:/orzmc/packages/upgrade-20261121`。
> 🆕🆕🆕 **2026-12-14 基线（当前权威）**：paper **26.3-277** + Geyser-Spigot **1316**；folia **26.3-31** + Geyser-Spigot **1316** + EE **3.26.11.28** + SCore **5.26.11.28**；velocity **4.3.1-45** + **OrzMCLobby 1.5.0** + **LimboAPI 1.2.0-lightfix** + Geyser-Velocity + EaglercraftXServer 1.1.1。**拓扑变了：只有 velocity 常驻，paper/folia 按需睡醒**（`status=0` 正常）；旧 jar 保留作回滚件（ADR-042）。EzShops 两台实例已换自建 `2.5.9`（smp/207 items/12 分类/YAML 事务）。基线常量在 `scripts/orzmc_selfcheck.py:BASELINE`，改核心/插件版本时同步这里 + 那里。
> 📜 **2026-11-16 第八轮基线（历史）**~~当前权威~~：**paper** = Paper **26.3-253（STABLE）** + Geyser-Spigot **b1303**（实例内、被 Velocity 自动停用）+ LP 5.5.91 + WG 7.0.21 + WE 7.4.6 + OrzMC 1.0.31-dev.435（beta 通道）；**folia** = Folia **26.3-8（STABLE，26.2 线 11-15 EOL → 首次跨线）** + Geyser **b1303** + EE **3.26.11.15** + SCore **5.26.11.15** + WG 7.0.19（元数据含 26.2/26.3，刻意不跟 7.0.21）+ OrzMC 1.0.29-dev.427；**入口代理** = Velocity 1.7.2-26.3 + Geyser-Velocity **b1303**（生效 Geyser）；**Exa** = Paper 26.3(253) + Geyser **b1303** + WG **7.0.21** + OrzMC 1.0.30。**两实例按老板决策保持停止**（启动验收/世界数据升级由老板自用触发）；升级件 sha256 测试服 6/6、Exa 回读 2/2 一致；旧件备份 `upgrade-bak-20261116`（paper 2 件 / folia 4 件，已清三个跨轮旧备份）；交付包 `~/Downloads/orzmc-upgrade-20261116`（8 jar / zip 246MB）。
> 📜 **2026-11-09 第七轮基线（历史）**：~~当前权威~~ →**paper** = Paper **26.3-246（STABLE）** + Geyser **2.12.1-b1298** + LuckPerms **5.5.91** + WorldGuard **7.0.21** + voicechat 2.6.25 + GriefPrevention 16.18.8 + Via 5.12.2 + GrimAC 2.3.74 + OrzMC **1.0.30**（启动自更新）；`Done (94.1s)`。**folia** = Folia **26.2-7（按纪律不动，26.3 仍 ALPHA）** + Geyser **b1298** + LuckPerms **5.5.91** + GP3D 19.0.5 + WorldEdit 7.4.6 + WorldGuard **7.0.19（保持）** + OrzMC 1.0.30 + AxGraves **1.32.2** + ExecutableEvents **3.26.11.2** + SCore **5.26.11.2**（后三件均 release，且 **SCore↔ExecutableEvents 必须成对升**）；`Done (99.0s)`。**Exa（海外生产）** = Paper **26.3-246** + Geyser **b1298** + LuckPerms **5.5.91** + OrzMC **1.0.30**（Release）；`Done (37.4s)`。升级件 sha256 6/6 远端=本地；旧件备份 `upgrade-bak-20261109`（测试服）/ `~/.hermes/tmp/exa-bak-20261109/`（Exa）。**国内服 MCSM 因 apikey 失效仍未同步，需人工**。
>
> 📚 **历史基线（09-20 / 10-12 / 10-19 / 10-26 / 11-02 逐轮快照 + 协议生态演进结论）** → `references/archive/version-baseline-history.md`（仅演进参考，**不当口径用**）。
> 📚 **OrzMC 插件行为/配置语义（GeoIP、permission.yml reload 语义、member-threshold、维护文案模板、prison、耗时中文化、防刷阈值、权限四组、BackOnDeath/GetMeHome、Brigadier greedy）** → `references/orzmc-plugin-features.md`。
>
> ⚠️ **§ 通道纪律 + 双实例刻意差异**：核心只升 **STABLE**（现 26.3-257）；`block-versions` 的用途已从「拦 26.3 客户端」变为「堵 1.20.5–1.21.4 可利用协议」（见 Pitfalls），别照抄旧结论。paper 实例 `im.yml` = `backend: builtin` + `i18n.default_lang: en-US`；folia 实例 = `backend: easybot` + `zh-CN` —— **老板 2026-09-12 明确确认的刻意设计（paper 专测英文语言包 + 内置直连，folia 测 EasyBot 网关），两条 IM 通道并行保留：勿统一、勿改语言**。

- **旧 API `api.papermc.io/v2` 已完全废弃（410 Gone）**——用 fill-data 新机制（`parse_papermc.py` 封装）
- ⚠️ **PaperMC 通道判定（新）**：fill API 的 build 对象带 `channel` 字段（STABLE/BETA/ALPHA）——「最新版」不等于「可上线版」，升级前先看 channel；本会话脚本查询：`https://fill.papermc.io/v3/projects/paper/versions/26.2/builds/latest`
- **插件基线（历史快照 2026-08~09，完整版已外置）**：OrzMC 1.0.17→1.0.24 演进、EzShops 2.5.9（yaml 存储）、voicechat 2.6.21、**GrimAC 渠道/处罚阈值/VL 语义/误报源/6 分类 kick 实测**、LoginSecurity `ls.bypass` 事件、LuckPerms/SkinsRestorer/WE 限额等全部细节 → `references/archive/plugin-baseline-legacy.md`；GrimAC 调优专项 → `references/grimac-tuning.md`。**当前版本一律以上方 2026-10-19 基线行为准。**

## 三目录铁律（程序 / 数据 / 备份）

| 层 | 路径 | 说明 |
|:--|:--|:--|
| 程序 | `E:\deploy\orzmc` | 单个固定 Release 目录，`orzmc.sh` 的唯一入口；`up` / `stop` / `backup` **只在这里执行** |
| 数据 | `E:\orzmc` | `DATA_ROOT`：MCSM 实例、eagler、caddy 证书、easybot、site、`.env`、`compose.site.yaml` |
| 备份 | `E:\orzmc-backups` | 唯一备份根（其它任何 `backup`/`backups` 目录一律并入这里后删除） |

- **升级 = 同一目录原地覆盖**（untar over `E:\deploy\orzmc`），回滚 = 用 `E:\deploy\_dl\` 里的旧 tarball 覆盖回同一目录。容器 `config_files` 因此永远指向同一路径，不需要重新指向。
- **不要**引入 junction（`orzmc-current`）、`orzmc-deploy-<ver>` 版本目录、软链——老板的原话是「这不是把部署搞复杂了吗」。多一层不带来任何收益，`install.sh` 本来就支持覆盖升级。
- **非运行数据不许写进 `DATA_ROOT`**。`tools/`（JDK/gradle/hugo）例外留在 `E:\orzmc\tools`：`JAVA_HOME` 与 5 处引用写死它，搬它要改环境变量 + 提 PR，收益不足；备份膨胀在 `backup.sh` 的排除项里解决，不靠搬家。`reports/`、`deliver/` 同理留原地（hermes 脚本 + cron 硬编码）。
- `backup.sh` 默认 `tar` 整份 `DATA_ROOT`、**不含任何排除项**，且**默认没有排期**——汇报「已部署完整」前先核计划任务，别把「命令存在」当「备份在做」。

## 操作步骤

### 1. 获取最新版本信息
```bash
curl -s https://papermc.io/downloads/paper | python3 ~/.hermes/skills/gaming/orzmc/scripts/parse_papermc.py
# 输出: paper-26.2-92 059d00bbce0fa1707739618b3276f5c80b9655dc0f964306fa799a9c7cb01cc2
```

### 2. 创建/升级/备份/状态（local）
> ⚠️ 2026-09-03 起：本机 OrzMC 测试服已迁 MCSM 面板管理（local 仅适用临时本机目录服，如 ~/minecraft-server）；MCSM 实例的 jar 升级 = 直接替换实例目录 jar（`InstanceData/<uuid>/`）+ 面板重启实例
```bash
# 创建
PAPER_BACKEND=local PAPER_DIR=~/minecraft-server \
  ~/.hermes/skills/gaming/orzmc/scripts/adapters/local.sh create
# 升级核心 jar（自动备份旧 jar 可回滚）
PAPER_BACKEND=local PAPER_DIR=~/minecraft-server \
  ~/.hermes/skills/gaming/orzmc/scripts/adapters/local.sh upgrade
# 备份 world + plugins + server.properties（保留 24 份）
PAPER_DIR=~/minecraft-server ~/.hermes/skills/gaming/orzmc/scripts/backup.sh
# 状态 / 日志 / 命令
PAPER_DIR=~/minecraft-server ~/.hermes/skills/gaming/orzmc/scripts/adapters/local.sh status
PAPER_DIR=~/minecraft-server ~/.hermes/skills/gaming/orzmc/scripts/adapters/local.sh logs 50
```
> 详细（含 local 坑：无 rcon、运行时改 whitelist 不生效、macOS 无 timeout）→ `references/local-backend.md`

### 3. 插件安装/更新/卸载
```bash
~/.hermes/skills/gaming/orzmc/scripts/plugin_manager.sh install essentialsx
~/.hermes/skills/gaming/orzmc/scripts/plugin_manager.sh install https://example.com/plugin.jar
~/.hermes/skills/gaming/orzmc/scripts/plugin_manager.sh update   # 全部更新
~/.hermes/skills/gaming/orzmc/scripts/plugin_manager.sh remove essentialsx.jar
```

**插件安装/升级机制（PaperMC 官方，两条路径要分清）**：
- 🆕 **新插件首次安装** → jar **直接放 `plugins/`**（重启时扫描加载；放 update/ 无效/非标准）
- 🔄 **已有插件升级** → 新 jar 放 `plugins/update/` → 重启时 PaperMC **按插件名（jar 内 plugin.yml 的 name）匹配**已加载插件并原子替换（update/ 自动清空）
- ✅ **update/ 按插件名匹配，不要求文件名一致**（2026-08-08 实测：plugins/OrzMC-1.0.15.jar + update/OrzMC-1.0.16-dev.jar 不同文件名，重启后替换成功、plugins/ 只剩新 jar、update/ 清空）
- ✅ **升级绝不动 plugins/ 下旧 jar**（官方文档原文：「do not remove or modify any plugins outside the update folder」）——**先删旧 jar 是错误做法**：删了旧 jar 后 update/ 匹配不到已加载插件 → 不应用 → 插件缺失（Exaroton 2026-08-08 实测翻车）
- ⚠️ Exaroton **运行中禁止写文件**，上传/升级必须先停服
- ✅ MCSM 端 plugins/update 实测可用（`mcsm_upload_update.py` 上传 → restart → 自动替换）
- ⚠️ **三端插件对齐必须对比 sha256**（文件名相同≠内容相同）；MCSM 运行中 jar 读取 500（锁定），对比用启动日志 `Enabling X vY` 行
- ⚠️ **批量插件升级（升级流水线只覆盖核心+Geyser，其余插件走手工批次）**：
  1. 顺序固定 = 备份旧 jar 到 `E:/orzmc-backups/pre-upgrade-<日期>/{paper,folia,proxy}/` → 新 jar 落 `E:/orzmc/packages/upgrade-<日期>/plugins/{paper,folia,proxy}/` → 逐个实例**移出**旧 jar（不是复制）再放新 jar → 面板 `protected_instance/open` 起服；
  2. 后端起服前 paper/folia 通常是 `status=0`（按需睡醒的正常态），**不需要先 stop**；代理侧 `orzmc-velocity` 常驻，换 `Geyser-Velocity.jar` 必须先面板 `stop` 再 `open`（否则 bind mount 写不进）；
  3. **ViaVersion / ViaBackwards / ViaRewind 三件套同批升**（版本必须一致，混搭会在启动时互相抱怨）；Modrinth 每件都要核 loaders 含 paper/folia 且 `game_versions` 含当前核心线（26.3）；
  4. 验收 = `logs/latest.log` 里 `Loading`/`Enabling` 行显示目标版本 + 无 `ERROR`，**别只看面板返回**；Geyser 日志自报的 git build 号（如 `b1347`）与 API 的 build 号（如 `1348`）本来就可能差一，sha256 一致即算升级成功；
  5. 收尾必做：`mc_version_check.py` 的 `FNAME_FALLBACK_VER` 静态表跟着改（见 `references/version-check-pitfalls.md`），否则次日巡检把刚升的插件报成「有更新」

### 3b. OrzMC 自定义插件升级（Hangar + update 机制）

```bash
# 1. 查最新版（Hangar API：dev=每日构建，pr=PR 构建）
curl -s "https://hangar.papermc.io/api/v1/projects/OrzMC/versions?limit=5" | jq -r '.result[] | .name'
# 2. 下载：curl -s ".../versions/<版本>" | jq -r '.downloads[].downloadUrl' → 校验
# 3. 新 jar 放 plugins/update/（按插件名 name=OrzMC 匹配，绝不动 plugins/ 旧 jar）→ 重启自动替换
```
⚠️ 三件套：① 新版本新增模板键 → jar 升级≠配置升级，三端 diff 后上传本地版覆盖；② 权限继承链须手动校正（`lp group member parent set default` / builder→member / admin→builder）；③ 完整流程见 `references/plugin-mgmt.md`

### 4. 三端配置对比与同步（scripts/cmp3/）

```bash
CMP=~/.hermes/skills/gaming/orzmc/scripts/cmp3
python3 $CMP/cmp3_configs.py <exa配置目录> <mcsm配置目录> <本地目录>   # 语义对比
python3 $CMP/cmp3_plugins_sha.py                                        # jar sha256 对齐
python3 $CMP/fetch3_ssh.py                                              # MCSM 侧配置 SSH 直读（面板 files API 慢/返回 0 文件时的兜底，tar 打包回传秒级）
python3 $CMP/fetch3_proxy.py                                            # 代理侧生效 Geyser 配置（proxy 模式自动替换实例内副本，direct 自动回退）
python3 $CMP/exa_apply_config.py && python3 $CMP/exa_verify_config.py   # Exaroton 改配置
python3 $CMP/mcsm_upload_update.py <jar名...>                           # MCSM 插件更新
```
**凭据约定**：全部从 `~/.hermes/.env` 读取（`mcsm_env.py` 共享模块），**禁止硬编码 API key**。

### 5. MCSM / Exaroton 日常操作

```bash
~/.hermes/skills/gaming/orzmc/scripts/adapters/mcsm.sh status|players|logs 50|start|stop|restart|command "list"
python3 $CMP/mcsm_delete.py /plugins/xxx.jar      # 删除（{"targets":[...]}）
python3 $CMP/mcsm_list_filter.py                  # 列目录（需 file_name 过滤）
python3 ~/.hermes/skills/gaming/orzmc/scripts/exa_sync_plugins.py --plan plan.json [--dry-run]
#   ↑ Exaroton 插件批量同步：上传 → 回读 sha256 比对 → 删旧 jar；服务器必须 OFFLINE；核心不能传只能面板选
```
> 端点表/认证/踩坑 → `references/mcsm-backend.md`、`references/exaroton-backend.md`

> 🔑 **API 密钥轮换（2026-10-19 实测）**：面板重新生成密钥后，**只改 `~/.hermes/.env` 的 `MCSM_LOCAL_API_KEY`**（32 位纯 hex），技能/脚本/仓库一律不存值（`secret_guard` 会把关）。
> - 验证鉴权：`GET /api/overview` 或 `GET /api/instance` 返回 200；**`/api/auth` 恒为 404（该端点不存在），别拿它判断 key 好坏**
> - 失败语义：`{"status":403,"data":"密钥不正确"}` → key 不对（或面板里新建后未保存/未启用）；用假 key 对照可确认报错确属鉴权而非网络
>
> 🔻 **`初始化失败，远程节点不存在！` = daemonId 与面板真实节点 uuid 不符**（2026-10-19 踩过：`.env` 写 `064118e0…`，面板实际是 `fbb3492c…`）
> ```bash
> # 查真实节点：返回字段是 uuid（不是 daemonId），本机节点备注 orzmc-local
> curl -s "https://mcs.{SERVER_NAME}.cn/api/service/remote_services_list?apikey=$MCSM_LOCAL_API_KEY"
> # 然后改 ~/.hermes/.env 的 MCSM_LOCAL_DAEMON_ID，再验一次 /api/instance
> ```
> ⚠️ 轮换 key 后若同时报「节点不存在」或面板极慢（TLS/首字节 3~8s、传输 30s 超时），先按限流纪律冷却 2~3 分钟再探测，别连打（MCSM 面板跑在 Windows + Cloudflare Tunnel 后面，负载高时会这样）。

### 6. 版本巡检（脚本可手动跑；定时已并入周巡检）

```bash
# 手动触发（2026-11-16 起跑在 Windows Hermes，Mac 副本已归档）
%LOCALAPPDATA%\hermes\hermes-agent\venv\Scripts\python.exe %LOCALAPPDATA%\hermes\scripts\mc_version_check.py
```

- **调度**：Windows cron `orzmc-monday-report`（`1404c6fc14f8`，周一 09:15，`deliver=origin`）的**第 2 段**；也可单跑 `mc_version_check.py`。Mac 端旧 job `d81c8325fe8b` 已 paused
- **脚本逻辑**：**部署侧读本机实例 jar 文件名**（`mcsm_env.py` 本地适配器） + 21 插件各官方渠道最新版（Modrinth/Hangar/GitHub/metadata.luckperms.net/geysermc）（读 jar 内 plugin.yml/paper-plugin.yml）
- **输出**：对比表 + 状态（✅一致 / ⚠️有更新 / ➖本地构建 / ➖稳定 / ❓查询失败）+ 差异汇总。⚠️ `➖` 有三种含义（本地构建 / 稳定无渠道 / 未部署），**回答「几项是本地构建版」只数 `➖本地`**，不要复述 `orzmc_monday_report.parse_version()` 的合计数（它把三种 `➖` 都算进 `local`）→ 口径与两个扫描盲区见 `references/version-check-pitfalls.md`「计数口径」
- **渠道映射**（CHANNEL dict）：OrzMC=hangar；**EzShops=github**（查 `ez-plugins/EzShops` releases/latest；它已回官方版，**再改成 `local` 会让它永远只报 `➖本地` 而漏报新版**）；LoginSecurity/DeathChest/GetMeHome=**local**（本地打包，不提示升级）；BackOnDeath/Vault=**stable**（无渠道）；Essentials=github；Geyser-Spigot=geyser；CustomWorldHeight=**modrinth**（Hangar 无此插件，2026-08-15 修正）；**F3F4Perms=modrinth（slug: f3f4perms）；packetevents=modrinth（⚠️ CHANNEL key 必须小写 `packetevents`——jar 内 plugin.yml name 是小写，deploy dict 以 pname 为 key 会匹配不上大写 key）**；其余=modrinth
- **已知坑（10 条：build 号/license 映射/平台过滤/前缀漏报…）** → `references/version-check-pitfalls.md`

### 6b-2. ⚠️ MCSM 面板「账号级限流」与大文件投递（2026-09-19 实测血泪）

**限流事实**：面板 files API（list/download 签发/upload 签发）**账号级 ~3s/次**（管理员绕过）。高频脚本会把面板/daemon 拖到「签署 OK 但拉流 0 bytes、输出超时」的迟钝状态（实测：连续 30 分钟高频投递后，`outputlog`/`instance`/`files/list` 全部超时，`sign` 仍 200）。
- 对策：**一切 files 操作串行 + ≥3.5s 间隔**；大批量分阶段跑；出现迟钝立刻停手等几分钟，别重试风暴。
- 备用日志端点：`GET /api/protected_instance/outputlog?daemonId&uuid`（**绕开 daemon 拉流**，起服验证首选，比读 latest.log 稳）。

**URL 拼接坑（吃了 40 分钟）**：`cfg["url"].rstrip("/") + path` 时 **path 必须带前导 `/`**，否则拼成 `mcs.{SERVER_NAME}.cnapi/files/mkdir`（主机名非法）→ 报错却是 **`SSLEOFError: EOF occurred in violation of protocol`**（不是「域名不存在」！）→ 排查清单第一条：把 URL 打出来看斜杠。
```python
url = cfg["url"].rstrip("/") + "/" + path.lstrip("/") + "?" + urllib.parse.urlencode(params)
```
**写操作载荷位置**：`files/mkdir`、`files/copy`、`files/download_from_url` 的字段走 **JSON body**（仅 apikey/daemonId/uuid 在 query）；`files/upload` 的 `upload_dir` 走 **query**。写操作会偶发 SSL EOF/handshake timeout/BrokenPipe → **必须多重试 + 指数退避**（实测 6 次退避能穿过）。

**大文件别走 upload**：Cloudflare 对上传有 ~100s 上限 → 41MB Geyser 上传 `HTTPError 524`（**同一文件偶发成功**）；61MB 核心必超时。**大件一律用 daemon 侧直传**：
```python
post_json(cfg, "api/files/download_from_url", {"url": 官方直链(内容寻址更佳), "file_name": "/paper.jar"})
```
实测 paper 核心 61.5MB、Geyser 41MB 均一次成功（daemon 有外网），落盘后 `files/list` 看 size 即可初验。

**双实例交付次序**：先小件 upload → 再大件 URL 直传 → `files/list` 核 size → 启动（**启动后 update/ 被消费**，故 sha 回读要么启动前做、要么启动后按 `plugins/` 新名回读）。

### 6c. MC 定时任务清单（统一管理入口，2026-08-12 起）

| 任务 | job_id | 计划 | 脚本 | 模式 | 行为 |
|:--|:--|:--|:--|:--|:--|
| ~~MC 三端版本巡检~~ | ~~`0b4298821a86`~~ | ~~每日 10:00~~ | `~/.hermes/scripts/mc_version_check.py` | — | **已停用**（2026-11-06 确认不存在）；2026-11-16 起由 Windows 端承担（现并入 `orzmc-monday-report` 第 2 段） |
| ~~三端配置审查~~ | ~~`ab06b886c39f`~~ | ~~每周一 9:15~~ | `~/.hermes/scripts/orzmc_config_audit.sh` | — | **已停用**；2026-11-16 起由 Windows 端承担（现并入 `orzmc-monday-report` 第 1 段） |
| ~~orzmc MC 每周巡检（Mac 端）~~ | ~~`d81c8325fe8b`~~ | ~~每周一 9:00~~ | 五部分脚本（配置审查/插件质量/版本巡检/健康体检/连通性体检） | agent | **2026-11-16 老板决策 #4「立即停」→ 已 paused**；同轮 `89be8cc5d6a2`（技能双向同步）也已 paused。orzmc 运维整体迁 Windows，Mac 端只读 |
| ~~配置审查~~ | ~~`836f72d6ad16`~~（Windows） | ~~每周一 09:05~~ | `%LOCALAPPDATA%\hermes\scripts\orzmc_config_audit.py` | no_agent | **2026-11-17 paused → 20:13 删除 job 定义，并入 `orzmc-monday-report` 第一段**；脚本本身不变，仍可单独手动跑。原行为： 本机直读 99 件配置 vs Exaroton 79 件；报告落 `E:/orzmc/reports/` + 交付目录；proxy/direct 自动识别 |
| ~~版本巡检~~ | ~~`e9a7e185fbff`~~（Windows，2026-11-17 20:13 删除定义） | ~~每周一 09:10~~ | `%LOCALAPPDATA%\hermes\scripts\mc_version_check.py` | no_agent | **2026-11-17 paused → 删除，并入 `orzmc-monday-report` 第二段**。原行为： 部署侧读本机 jar 文件名，渠道侧查上游 release；Folia 只比非 ALPHA |
| **NetherNet advertise 同步**（现为 `orzmc-watchdog` 的一个段） | **`330d431ac384`**（~~`8582a0f31644`~~ 已于 2026-11-17 并入 watchdog 删除） | **每个 tick（5m）都跑**（原独立 job 为 15m；并入后 5m —— 只在 DoH 结果与现配置真不一致时才改写+重启 velocity，无变化静默，所以高频不会变吵） | `%LOCALAPPDATA%\hermes\scripts\nethernet_advertise_sync.py` | no_agent watchdog | DoH 查真 A 记录 → 与**当前入口**（`ENABLE_VELOCITY=true` 时为代理 `eagler/proxy/plugins/Geyser-Velocity/config.yml`，否则回落实例内 Geyser-Spigot）的 `advertise-addresses` 比对 → 变更时改写 + **`docker restart orzmc-velocity`**（有玩家在线只报警不重启；代理无 RCON，不能 `geyser reload`）；局域网条目取 `.env` 的 `LAN_HOST_IP`；无变化静默（日志 `%LOCALAPPDATA%\hermes\logs\nethernet-advertise-sync.log`） |
| **入口存活探针**（现为 `orzmc-watchdog` 的一个段） | **`330d431ac384`**（~~`f198dd2a7e95`~~ 已于 2026-11-17 并入 watchdog 删除） | 每 30 分钟（watchdog `tick%6==0`，即每 6 个 tick） | `%LOCALAPPDATA%\hermes\scripts\orzmc_entry_probe.py` | no_agent watchdog | 6 项：`orzmc-velocity`/`orzmc-caddy` 容器状态、Java 状态包 25565、NetherNet `GET /v1/join`、网页入口 443（TLS+SNI，期望 404 且 `Server: EaglercraftXServer`）；后端 RCON 已于 2026-11-19 关闭，按 `enable-rcon` 自动跳过不探测；**全绿静默**，故障仅在新增/集合变化/每 6 小时复述，恢复发一条 ✅。**只报警不重启**（老板要求入口处置人工拍板）；**退出码恒 0**（只有脚本自身崩溃才 2）；按「引擎 / 入口 / 后端」三层判定——Docker 不可用收敛成一条；**实例容器 stopped/missing 归「提示项」**（只写日志 `INFO 后端 x 实例=容器状态 stopped`，不进告警集/状态文件/复述，boss 明确要求实例刻意停止时别吵）；只有「实例 running 但 RCON 认证失败」才计故障。运行手册（分层判定/退出码/三态自测/cron 核对）→ `references/entry-monitoring.md`；日志 `%LOCALAPPDATA%\hermes\logs\orzmc-entry-probe.log` |
| ~~本机周巡检~~ | ~~`9d625c27db6d`~~（2026-11-17 20:13 删除定义） | ~~每周一 09:15~~ | `%LOCALAPPDATA%\hermes\scripts\orzmc_weekly_patrol.py` | no_agent | **2026-11-17 paused → 删除，并入 `orzmc-monday-report` 第三段**。原行为： 容器/三通道连通性/后端 TPS+人头/advertise 一致性/Paper·Folia·Geyser 版本 diff（Fill API + Modrinth）；**核心版本一律以实例目录 jar 文件名为准**——曾优先读 `logs/latest.log` 的 `Loading Paper 26.3-246@`，实例停着没重启时日志永远停在旧版，报出「Paper 落后 7 个 build」而磁盘上装的是 26.3-253（假告警）。日志只作兜底，`_ran` 记上次运行版本，与 jar 不一致时输出「上次运行 X，重启后才生效」/近 7 天 ERROR·WARN+Top/磁盘·世界体积·备份新鲜度 → 末尾「需要动手」清单；只读不重启 |

> ⚠️ **跨端查 cron 必须两端都看**：Windows 那台也跑着独立 Hermes（`gateway run` 进程 + `%LOCALAPPDATA%\hermes\cron\jobs.json`），Mac 端 `jobs.json` 里看不到它的任务。
> ⚠️ **停用/退役 job 必须回读状态才算停住**：① `pause` 调用返回成功**不等于**已暂停——回读 `jobs.json` 原始字段 `enabled: false` + `state: "paused"`（字段名**不是** `paused`，用 `j.get('paused')` 判断会把所有 job 都误报成 ACTIVE）；② 顺序是**先停 job、再归档/删除它的脚本**，否则 resume 时脚本已不在、或脚本还在却继续被旧 job 触发（技能双向同步这类 job 在「单一真源」后继续跑会直接把真源覆盖回去）；③ 两端都要核：一端以为停了、另一端还在跑，正是这类事故的常见形态；④ **cron 的写操作必须串行发，一次一个等结果**——同轮并行发多条 create/pause/update 会互相覆盖：`jobs.json` 是整份快照落盘（后写者拿走先写者的改动），实测出现过「三个 pause 全部回滚 + 新建的 job 从磁盘消失，而列表接口仍显示它在」的错位（列表读的是内存态）。所以每次写完都要**回读 `jobs.json` 确认「记录还在 + enabled/state 正确」**，只看工具返回的 `success:true` 不够；⑤ **同一台机器上的另一个会话同样是整份快照落盘**（实测：本会话新建的 `orzmc-monday-report` 被 20:04 那次 watchdog 合并写、以及 20:1x 的一次写连续吃掉两次，id 从 `686aa3ce8a13`→`3902dd9773a1`→`1404c6fc14f8`），所以**新建/改完 job 后隔几分钟再复读一次**；发现被吃掉先看 `created_at`/`origin` 判断是谁写的（`origin.platform=local` = 本机别的 CLI 会话），**不要在不知道对方在改什么的时候盲目重建第三次**，先跟对方（或老板）确认归属。
>
> ⚠️ **stub 转发脚本必须区分 `__main__` 与 import**：`scripts\*.py` 现在都是「转发到技能目录真源」的 19 行 stub；若 stub 在模块顶层无条件 `runpy.run_path(target, run_name="__main__")`，**任何 `import` 它的脚本都会被执行真源末尾的 `raise SystemExit(main())` 静默杀掉——症状是 rc=0 + stdout 空 + 无 stderr**（实测：`orzmc_weekly_patrol.py` import `orzmc_entry_probe` → 周巡检整段消失，聚合器仍显示「3/3 段完成」）。正确写法：`if __name__ == "__main__": runpy...` 否则用 `importlib.util.spec_from_file_location` 加载真源并 `globals().update(...)` 搬命名空间。**排查口诀：rc=0 但输出为空，先查 import 链，不要怀疑业务逻辑**；聚合器已把「rc=0 但解析无内容」计入段失败。判定「是不是对方做了重构」要读对方的脚本（如 `scripts\orzmc_watchdog.py` 的分段表）确认职责已被承接，**以新出现的 job/脚本为权威，别把自己删掉的 job 又加回来**（会造成双份触发）；要抓「谁在什么时候改的」就短采样：每 10s 取 `jobs.json` 的 md5 与 `"id"` 计数，变化时刻对照 `created_at` 即锁定写入者。

> ⚠️ **新建的周期 job 没有 `last_run_at` = 还没被真实验证过**：`enabled=True + state=scheduled` 只证明「已登记」。高频 job（5–30 分钟）几分钟内就能拿到 `last_run_at` 佐证；「每周/每月」job 必须等下一个窗口才会第一次真跑。所以汇报「迁移/交接完成」时把状态分三档说清——**已定义 / 已手动跑通 / 已自然触发**，别把前两档讲成第三档。
> ⚠️ **在 Windows 宿主上手动执行脚本的三条硬前提**（从 Mac 侧编排 Windows 任务时同样适用）：
> 1. **解释器**：Windows PATH 上的 `python` 可能是 0 字节的 Store stub（敲了才报错）—— 用 Hermes 自带 venv `%LOCALAPPDATA%\hermes\hermes-agent\venv\Scripts\python.exe`（含 yaml/ruamel/requests），或干脆交 cron 托管执行。
> 2. **盘符/凭据**：映射盘（如指向 Mac SMB 共享的 `S:`）与 UNC 都需要 **SMB 凭据**；脚本内**优先写 UNC**（`\\<IP>\<共享名>\`，不依赖盘符映射）。写不进先读错误码：`WinError 1326 用户名或密码不正确` = 缺凭据（`cmdkey /list` 为空即证实），**与 Session 号无关**；凭据就绪后 `S:\` 与 UNC 都 `writable=True`。`WinError 5` 才是权限/路径问题。
> 3. **凭据**：Windows 侧 `.env` 只保证有它自己那几条键（Feishu/model）。用到 `MCSM_LOCAL_*` / `EXAROTON_*` / `RCON_PASSWORD` / `LAN_HOST_IP` 的脚本拷过去前先确认这些键存在，否则表现为「查询全空但不报错」。
> 4. **docker CLI 不在本机**：这是 WSL dockerd（`DOCKER_BACKEND=wsl`），**没有 Windows 版 `docker.exe`**，裸调 `subprocess.run(["docker", ...])` 必定 `FileNotFoundError`，却极易被当成「容器不存在」误报（caddy-cert-watch 曾因此每天假红）。脚本里一律用 `orzmc_paths.docker_argv()`（`shutil.which` 有则裸 `docker`，否则退回 `wsl -e docker`），不要逐脚本手写分支。
>    - **通用规则（比这条本身更重要）**：脚本报「X 查不到 / 不存在 / 未部署」时，先证明**调用本身成功**（打印 rc + stderr 前 160 字）再谈对象状态。`FileNotFoundError`、`No such container` 与「确实没有」在旧代码里长得一模一样，假红会连续刷到没人再看告警。捕获异常后把 stderr 带进提示文案，是让下一次一眼分辨「CLI 起不来」与「容器真没了」的唯一办法。
>    - **修 cron 脚本的验收 = 用 cron 真正执行的那一份跑出空输出**。宿主 `%LOCALAPPDATA%\hermes\scripts\X.py` 与技能 `scripts/X.py` 是两份（stub 转发或副本），只改一边等于没修；改完两边同步，然后在宿主侧手跑一次确认全绿（静默 = 通过）。

- 本机（Windows）cron 现状（2026-11-17 20:15 实测 `jobs.json`，**共 3 条，全部 active**）：**active** —— `orzmc-watchdog` 每 5m（`330d431ac384`，2026-11-17 20:05 由 advertise 15m + 入口探针 30m + route-guard 10m + gateway-session-guard 5m **四条合并**，详见 2.6.14）、`orzmc-selfcheck` 每日 08:30（`ca0e89c8579d`）、`orzmc-monday-report` 周一 09:15（`1404c6fc14f8`）。原三条周一单任务（config-audit/version-check/weekly-patrol）的 **job 定义已于 20:13 全部删除**，脚本全留（聚合器正是调它们），要恢复单任务按脚本名重建即可，不必回滚历史 job。⚠️ 后三条的 pause 与 `orzmc-monday-report` 的创建**发生在 2026-11-17 20:02:43~45，由另一个 Feishu 会话完成**（`created_at`/`paused_at` 字段可查，origin=feishu），**不是 2.6.14 这轮 G1 的动作**；G1 全程只新建 watchdog + 删除上面四条，未读写这三条。回滚方式不是 `resume`（定义已删）：按脚本名重建三条 09:05/09:10/09:15 的 job，或先 `remove` 聚合器再重建。四个原脚本仍在 `%LOCALAPPDATA%\hermes\scripts\`，可单独手跑（watchdog 就是调它们）。
- **合并纪律（2026-11-17 定）**：只有「同节奏 + 同投递目标 + 互不依赖」的任务才合并出报告（周一周任务 3→1，实测串行 199s：配置 153s + 版本 32s + 巡检 14s）。**高频看守（advertise/route-guard/entry-probe）默认不合并**——它们分属「动作型」与「只报警型」，且各自有去重状态，合成一个会让一次异常同时吞掉三类监控；只有段间隔离成立（独立子进程 + 独立告警分节，见下条 G1）时才允许并成 watchdog。`gateway-session-guard` 更不并（救生员不能和要救的人绑一起）。聚合器 `scripts/orzmc_monday_report.py`：单段失败只标红该段、退出码恒 0。报告分两层——**正文只出浓缩摘要**（结论一览表 + 按优先级排的待办 + 运行态/版本/配置三张小表，约 1.2KB；老板要求「10 秒判断要不要动手」），三段完整输出落 `monday-full.md` 与三份 `<script>.txt`（目录 `E:/orzmc/reports/monday-YYYYMMDD/`）。新增异常类型记得同步 `build_todo()`，否则会静默不出现在待办里（正文结构、表格竖线清洗、数字重组的硬规则 → `references/entry-monitoring.md` §6）。 **2026-11-17 G1 补充**：老板批准把「高频看守」也合并时，合并的前提不是「节奏一致」，而是**段间隔离必须成立** —— `orzmc-watchdog` 用独立子进程 + 独立 try/except + 按段名分节聚合（`## entry-probe`）+ 任一段 exit≠0 只把该段标红，因此一次异常不会吞掉其余段；这条隔离是允许合并的前置条件，缺了它就该退回多条独立 job。
- ⚠️ **实例 `eventTask`：三实例 `autoStart=true` / `autoRestart=false`（velocity 两个都 true）**：宿主/daemon 重启会被拉起一次，之后 paper/folia 由 OrzMCLobby 按空载规则睡回去。别把 `autoRestart` 打开——那会在崩溃后无限回魂，掩盖真实崩溃（崩溃唤醒由 lobby 的 `crashWake` + 熔断限流负责）。
- 两者脚本均读 `~/.hermes/.env` 凭据；cron 精简 PATH 实测通过（2026-08-12 全量体检）
- 脚本维护记录：audit 脚本 `Bearer ***` bug 已修（2026-08-12）；version_check Geyser build 号比较已修（2026-08-12）

## 代理（Velocity）是面板实例，不是 compose 服务（ADR-040 / OrzMCDeploy v0.5.0）

- 实例 `Velocity`（uuid `e09d92431092412b940e1e77f307e946`），`containerName=orzmc-velocity`（Caddy 路由靠它，别改），`eventTask.autoStart=true`，端口 `25565:25565/tcp` + `19132:19132/tcp,udp` 写在**实例端口映射**里。
- 数据在 `E:/orzmc/mcsmanager/daemon/data/InstanceData/<uuid>/`（容器内 `/server`）：`velocity-4.3.1-45.jar`（**官方原始文件名**）、`plugins/`、`velocity.toml`、`forwarding.secret`、`logs/`。换版本 = 面板传官方 jar + 改启动命令里的文件名 + 重启实例，**不用发版**；部署侧已无版本锁（OrzMCDeploy 0.6.0 / ADR-041）。
- `orzmc.sh up/stop/restart` 不碰代理；`eagler_proxy_dir()` 自动探测实例目录（`.env` 的 `VELOCITY_DIR` 可覆盖），`eagler_proxy_jar()` 认 `velocity-*.jar`，已有 jar 就不再下载（面板换的版本不会被打回）。
- 🔴 **`$DATA_ROOT/compose.site.yaml` 里不能残留 `velocity:` 服务块**（旧站为躲 Mihomo fake-ip 加的 `dns:`），base compose 已删该服务 → 报 `service "velocity" has neither an image nor a build context specified: invalid compose project`，`status`/`up` 全废。实测新实例容器走 Docker 内建 DNS 已能解出真实 IP，且 Geyser `advertise-addresses` 是显式的，不再需要这条。
- 🔴 **实例 `docker.extraVolumes` 别写 Windows 路径**：`E:/...` 的冒号被当分隔符 → MCSM 路径长度校验失败；统一用实例自带 `/server` 挂载。
- 🔴 **实例目录根就是容器 `/server`**：把 jar/plugins 放进 `<instance>/server/` 会报 `Unable to access jarfile /server/xxx.jar`，必须提到实例根。
- 备份：代理数据随 `$DATA_ROOT` 一起备份；旧的 `$DATA_ROOT/eagler/proxy` 已删（111M 重复，secret 与实例一致）。
- 启停/查状态、改配置（扁平字段，`{"config":{...}}` 会静默失效）、「容器突然不见了」定位、启动日志分诊表、jar/插件升级流程 → `references/velocity-panel-instance.md`

## 面板托管实例的运维细节（ADR-040 落地后踩到的）

- **改实例配置必须传扁平字段**：`PUT /api/instance?daemonId=&uuid=&apikey=` 的 body 用 `{"startCommand":"..."}`
  才真正写入；传 `{"config":{...}}` 或 `{"instanceUuid":...,"config":{...}}` 都返回 `status:200` 但**静默不生效**。
  且实例必须处于停止状态（`POST /api/protected_instance/stop`，轮询 `status==0`），运行中改不落盘。
  改完 `GET /api/instance` 复核 `config.startCommand`，并确认 `docker.ports` / `eventTask.autoStart` 没被吞。
- 🔴 **不要对面板托管容器直接 `docker restart/stop/rm`**：daemon 会认为状态不一致而去"纠正"，表现为
  `此容器的开放端口配置有误！`、`实例容器额外挂载路径配置长度不正确！`、
  `Bind for 0.0.0.0:19132 failed: port is already allocated`，失败清理最终把容器删掉、实例变 `status=0`，
  入口整段消失（25565/19132/18443 全 502）。需要重启一律走面板 API：`stop` → `open`。
  历史坑：watchdog 的 advertise-sync 段为了 Geyser 重读 advertise 直接 `docker restart orzmc-velocity`，
  20:20/20:56/23:08 各触发一次，导致 22:27–22:33 反复启动争端口 + 23:26 入口宕机。

- **入口自愈（已固化）**：`orzmc_entry_probe.py` 发现入口容器**不存在**（区别于 `stopped`——面板刻意停是合法态）时，
  用面板 API `open` 自动拉起一次并轮询 25565，结果进 INFO 不进告警。实测 `docker rm -f orzmc-velocity` 模拟事故后 6s 恢复。
- **advertise-sync 的 Geyser 配置必须扫实例目录**：写死 `$DATA_ROOT/eagler/proxy/plugins/Geyser-*/config.yml` 时该目录已删（ADR-040），
  脚本会静默回退去改**后端** paper/folia 的 Geyser 配置，再"重启入口"——等于每次都在改错的文件。现按 `VELOCITY_DIR` 或 
  `InstanceData/*/velocity*.jar` 定位；`restart_entry()` 已改为面板 `stop`→`open`。
- **`remote_services_list` 里 daemon 主键是 `uuid`**（不是 `daemonId`）：`GET /api/service/remote_services_list` 的 `data[]` 形如 
  `{uuid, ip, port, prefix, available, remarks}`，拿 `daemonId` 会 `KeyError`。
- **`server-icon.png` 必须 64×64**（EaglerXServer 只吃这个尺寸，给 128×128 会报
  `IllegalArgumentException: Image is not 64x64 (found 128x128)`，缺图则 `Could not load server icon`）。
- **JDK 25 + Guice 的 `sun.misc.Unsafe::staticFieldBase` 告警**：启动命令加 `--sun-misc-unsafe-memory-access=allow` 即消。
  无害但会刷屏的三条 WARN 不要当故障：`running in offline mode`（Eaglercraft/Geyser 必需）、
  `server channel initializer has been replaced`（插件注入）、`Update certificate was loaded: $dl.<hash>.cert`（下载中间名）。
- **核心版本更新（paper/folia/velocity 三端同一套，ADR-042）**：三个实例的启动命令都是 `sh /server/start.sh`，脚本里
  `J=$(ls -1 <前缀>-*.jar | sort -V | tail -1)` 自动取版本号最高的核心（回退 `paper.jar`/`folia.jar`/`velocity.jar`）。
  更新 = **面板传官方版本化 jar（`paper-26.3-253.jar`、`folia-26.3-8.jar`、`velocity-4.3.1-45.jar`）→ 面板重启实例**，
  启动命令一个字都不用改；旧 jar 留着回滚，想锁定版本就只留一个 jar。实测放 `velocity-4.3.2-1.jar` 重启后容器内 `ps`
  就是 `-jar velocity-4.3.2-1.jar`，移走再重启回到 `-45`。
- **代理插件全由面板管**：`plugins/EaglerXServer.jar`、`plugins/Geyser-Velocity.jar` 面板上传（同一插件别留两版），
  换版本后重启实例，无热重载；`up` 只做「拓扑该有/该无」检查（缺了 warn、不该有的移走）。OrzMCDeploy 0.6.1 起
  `templates/eagler/versions.env` 与 `eagler_lock`/`eagler_fetch` 已删除 —— 部署仓库里没有任何版本锁。
- **升级包分类（`references/upgrade-package-layout.md`）**：出包固定 `core/{paper,folia,velocity}/` + 
  `plugins/{proxy,paper,folia}/` + `production/` + `MANIFEST.md`（含 sha256）。**三端核心同批评估、同批出包**，
  代理插件只进 `plugins/proxy/`（落 Velocity 实例，不进后端 `plugins/`）；线上服档只带 paper 一系并把 velocity/proxy 标 `n/a`。
- **Geyser 两份都要留，禁止清理**：`proxy/Geyser-Velocity.jar`（代理模式入口）+ `paper|folia/Geyser-Spigot-*.jar`
  （直连模式必需）—— OrzMCDeploy 支持多部署模式，删掉就没法回归两种拓扑；代理模式下 Geyser-Spigot 打
  「behind a Velocity proxy」WARN 后自禁用，属预期噪音。
  **为什么用 start.sh**：MCSM 启动命令按空格硬切、不经 shell（`sh -c '... $(ls ...)'` 会让容器停在 `Created`），
  所以 shell 逻辑必须放进脚本文件，entrypoint 只看到 `sh` + `/server/start.sh` 两个 token。
  EaglerXServer 仍须与 paper 侧 EaglerXPaper 同版本。

## Pitfalls（跨后端通用）

### 🖥️ Windows 迁移专项坑（2026-11-16，迁移当场踩到的）

- 🔴 **Windows 上 `python` 是 Microsoft Store 的 0 字节 stub**：手敲 `python x.py` 直接失败（`where python` 指向 `WindowsApps\python.exe`，长度 0）。一律用 Hermes venv 解释器 `%LOCALAPPDATA%\hermes\hermes-agent\venv\Scripts\python.exe`（3.11.16，yaml/ruamel/requests 齐备），或交给 cron 托管执行。
- 🔴 **SMB 写不进先看错误码；凭据按「登录会话」生效**：`WinError 1326 用户名或密码不正确` = 该会话没有可用 SMB 凭据（`cmdkey /list` 在该会话为空即证实）；`WinError 5` 才是权限/路径问题。⚠️ **同一台机器不同会话结论可能不同**：2026-11-16 实测 Hermes cron（**Session 1**，老板交互登录会话）对 `S:\` 与 `\\{LAN_IP}\下载` 均 `writable=True`，而 `ssh win`（**Session 0**）同一时刻仍报 1326 → `deliver_dir()` 回退到 `E:/orzmc/deliver`。**所以交付验证必须由 cron（Session 1）跑**，在 SSH 里测出「不可写」不能代表 cron 不可写（反之亦然）。曾把这条误判成「Session 0 导致写不进、与凭据无关」，绕了半天 —— 正确顺序：先看错误码 → 再确认是哪个会话 → 再定结论。
- 🔴 **交付工具用 `deliver_file.py`（技能 `scripts/`）**：`python deliver_file.py <源文件> [--as 名] [--json]` → 自动走 `deliver_dir()`（`S:\` → UNC → 本机），打印两侧 sha256 与一致性。cron 里没有参数位，包一层 `_deliver_one.py` 之类的一次性脚本再挂 job。
- 🔴 **pathlib 的 `/` 优先级高于 `%`**：`p / "_probe_%s.txt" % os.getpid()` 等价于 `(p / "_probe_%s.txt") % int` → `TypeError: unsupported operand type(s) for %: 'WindowsPath' and 'int'`，会把**可写目录误报成不可写**。写 `p / ("_probe_%s.txt" % os.getpid())`。
- 🔴 **改别人的 Python 脚本前先确认文件编码，禁止 `read_text(utf-8, errors="replace")` 再写回**：非 UTF-8（GBK）脚本里的中文会被替换成 `U+FFFD`，写回后字符串字面量直接断裂（`SyntaxError: unterminated string literal`），一次搞坏 6 个脚本。正确姿势：`data.decode("utf-8", errors="surrogateescape")` → 改 → `text.encode("utf-8", errors="surrogateescape")`，非 UTF-8 字节原样往返。纯 ASCII 的插入（如 guard 代码块）可以直接在**字节流**上做，不碰解码。
- 🔴 **UTF-8 guard 必须落在「模块级」，且 `import sys` 要在模块级**：按「连续 import/注释/空行」扫头部插 guard 时，遇到跨多行的模块 docstring 会停在其**内部** → guard 成了字符串内容（外加一句假的 `import sys`）→ 模块级 `sys.stdout.reconfigure` 抛 `NameError` → 被自己的 `except Exception: pass` **静默吞掉** → 等于没加 guard。用 `ast` 取 docstring/`__future__` 的 `end_lineno` 定位插入点，并用 ast 复核「模块级有 import sys + 模块级 try 含 reconfigure」。**别手搓插入器** —— 直接跑 `scripts/fix_utf8_guard.py --dir <脚本目录>`（字节安全、幂等；`--check` 只体检，退出码 1=有不合格的；生成后会自动 py_compile）。
- 🔴 **告警脚本必须做「注入假故障」自测，光看平时静默不算通过**：入口探针因为上面的 guard 失效，平时全绿毫无异常，但**一旦真要告警**，`print("🔴 …")` 在 cp936 下抛 `UnicodeEncodeError` → cron 交付给老板的是一屏 traceback 而不是告警内容（等于告警通道一直是坏的）。自测法：复制脚本、注入一条假 fail（`PROBE_SELFTEST=1`），确认 stdout 出现预期的红字告警且 stderr 为空；随后删临时脚本 + 清 state 文件再跑生产版确认静默。
- 🔴 **`exa_file._load_env()` 原先硬编码 `~/.hermes/.env`** → Windows 上是 `C:\Users\WangA\.hermes\.env`（不存在）→ 报 **FileNotFoundError**，看起来像网络/权限问题。已改为「`%LOCALAPPDATA%\hermes\.env` → `~/.hermes/.env` 逐个尝试，都不在就返回空 dict」。
- 🔴 **Windows PowerShell 5.1 读非 ASCII 的 `.ps1` 要 UTF-8 BOM**：无 BOM 的 UTF-8 中文脚本按 GBK 解码，引号会被撑坏，报 `字符串缺少终止符`／`foreach 缺少变量名`，报错行号与真因无关。→ 含中文的 `.ps1` 一律 `utf-8-sig` 写盘；另外 **PS 的反引号是转义符不是续行符**，多行命令别用行尾 `` ` ``（会串行解析炸掉）。
- 🔴 **PowerShell 5.1 读 UTF-8（含中文）的 JSON / 清单会按 GBK 解码**：`Get-Content ... -Raw | ConvertFrom-Json` 报 `ConvertFrom-Json : 无效的 JSON ...`（还夹乱码），文件本身完全正常。修法二选一：`Get-Content -Encoding UTF8 -Raw` 再解析，或**直接把文件 `scp` 回 Mac 用 Python 解析**（跨端解析优先放在 Mac 侧）。反向同理：PS 的 `Set-Content -Encoding UTF8` 会**加 BOM**，Mac 端拿它做集合比较/逐行匹配前必须先剥 BOM。
- 🔴 **Windows 侧 Mihomo/Clash TUN 会劫持「发往自身 LAN IP」的连接**：探 `{LAN_IP}:25565` 全线超时，但 `127.0.0.1:25565` 秒通。→ `.env` 里 `ORZMC_LAN_HOST=127.0.0.1`（局域网条目/广告地址仍用 `LAN_HOST_IP={LAN_IP}`，两者用途不同别混）。
- 🔴 **容器停着时 Docker 内建 DNS 会把容器名上抛给宿主 DNS，返回 Clash fake-ip `198.18.x.x`，而该地址接受任意 TCP 连接**（握手由 TUN 本地代答）→ 任何「TCP 连上就算后端活着」的判定**恒为真**，表现为「目标服明明停了却判在线」且两侧日志全绿。存活判定必须 `getAllByName` 后**过滤 `198.18.0.0/15`** 再连真实内网 IP；`getent hosts <容器名>` 在停止态同样不可信。过滤的代价是 JVM 10~18s 负缓存：目标起来后要等十几秒才转正，属于预期不是 bug。
- 🟡 **`mc_version_check.py` 的 `PARSE_PAPERMC` 路径要跨平台解析**：写死 `~/.hermes/skills/...` 在 Windows 上不存在 → `Paper核心 解析失败`。已抽 `_skill_scripts_dir()` 先试 `%LOCALAPPDATA%\hermes\skills...`。
- 🔴 **`subprocess.run(..., text=True)` 在 Windows 上默认按 cp936 解码子进程输出**：gradle / java / 中文日志里出现非 GBK 字节 → 读线程 `UnicodeDecodeError` → `r.stdout/r.stderr` 变 **None** → 下游 `TypeError: 'NoneType' object is not subscriptable`（报错位置远离真因）。→ 所有抓子进程输出的地方必须显式 `encoding="utf-8", errors="replace"`，并在拼接前 `(r.stdout or "")`。
- 🔴 **在 Windows 跑构建/带环境变量的命令：落盘 `.bat` 再 `cmd /c <文件>`，别在 SSH 一行里拼**：`.bat` 里 `set "JAVA_HOME=E:\...\jdk25"` 与 `call gradlew.bat <args>` **各占一行**。两个会伪装成「环境没装」的坑：① `cmd` 里写 `set VAR=value && ...` 时**尾随空格会算进变量值** → gradlew 报 `JAVA_HOME is set to an invalid directory: E:\...\jdk25 `（路径其实完全正确）；② `set "VAR=value"` 塞进 `ssh win "cmd /c \"...\""` 的多层引号会被 bash/SSH 吃掉 → 变成 `JAVA_HOME is not set`。看到这两种报错先怀疑拼法，不要去重装 JDK。**按项目跑单测/构建的坑（多模块 `--tests` 需模块限定、POSIX-only 断言）→ `references/java-test-pitfalls.md`**。
- 🔴 **Windows 上 `subprocess` 起 `.bat` 不能用相对名**：`cmd=["gradlew.bat"]` + `cwd=插件目录` → `FileNotFoundError [WinError 2]`（`CreateProcess` 不查子进程 cwd，只查 PATH）→ 必须传**绝对路径**（`<repo>/gradlew.bat`，兜底本机 `E:/orzmc/tools/gradle/bin/gradle.bat`）。
- 🔴 **`hermes cron create --script X.py` 只认 `%LOCALAPPDATA%\hermes\scripts\X.py`**，不查技能目录（直接报 `Script file not found: ...\hermes\scripts\X.py`）。真源留在技能目录时，主机侧放一个 5 行转发 stub（`sys.path.insert` 技能 scripts + `runpy.run_path(..., run_name="__main__")`），避免两份副本漂移。
- 🔴 **`schtasks /query` 的输出是 UTF-16LE，在 git-bash 里 `grep` 会报 `binary file matches` 或返回 0 行**（看起来像「没有任何匹配的计划任务」，极易误判成「这台机器没建过任务」）。查计划任务现状改用 PowerShell 结构化输出：`powershell.exe -NoProfile -Command "Get-ScheduledTask | Where-Object {$_.TaskName -match 'orzmc|backup'} | Select TaskName,State"`；确实要用 schtasks 就先 `iconv -f UTF-16LE -t UTF-8`。
- 🔴 **Docker Desktop(WSL2) 发布的端口不出现在 Windows `netstat` / `Get-NetTCPConnection`**（监听在网络命名空间/VM 内）：`netstat -ano | grep 25565` 空 = 假阳性。判定入口存活一律用 **TCP 实连 `127.0.0.1:<port>`**；且本机连自己的 LAN IP 会被 TUN 劫持超时（见上条），不能拿它当「端口没开」。
- 🔴 **`orzmc_paths.redact()` 会把四段版本号当公网 IP 打码**：`SCore-5.26.11.15` / `EE 3.26.11.15` 落盘后变成 `<公网IP>`，报告里的版本基线直接被毁。凡落盘内容含 `x.y.z.w` 形态的版本串，脱敏前先把已知版本标记成占位符、脱敏后再还原（`orzmc_selfcheck.py` 的 `_mask_versions()` 就是这层保护）。
- 🟢 **`gradle.bat` 硬依赖 `JAVA_HOME` —— 全局已配，仍然显式注入**：Windows 用户级全局已设 `JAVA_HOME=E:\orzmc\tools\jdk25` 且用户 `Path` 含 `%JAVA_HOME%\bin`（注册表 `HKCU\Environment` 回读确认），`java` 可直接跑了。但**已在运行的进程（Hermes 网关、长驻 cron 宿主）不会自动继承**新写的用户级变量，必须重启才拿到 → 脚本给子进程显式注入 `JAVA_HOME` 永远比赌继承更稳。自检第 7 项「全局是否配了」读**注册表真值**、不看本进程 `os.environ`，否则会因没继承而误报全局没配。**判定 Path 里有没有 JDK bin 必须「原文 + 手工展开」两条腿走**：注册表存的是变量原文 `%JAVA_HOME%\bin`，本进程没继承 `JAVA_HOME` 时 `os.path.expandvars` 展不开，只比展开后的绝对路径 `E:\orzmc\tools\jdk25\bin` 会恒假红（2.6.12 修过）→ 现口径三路任一命中即 ✅：(a) 原文含 `%JAVA_HOME%\bin`；(b) 用注册表 JAVA_HOME 真值手工展开后含 `jdk25\bin`；(c) PATH 里能直接找到 `java.exe`。Path 缺这条只记 ℹ️ 不判 ❌；真 ❌ 只留给「`JAVA_HOME` 已设但 `${JAVA_HOME}\bin\java.exe` 不存在」。


- ⚠️ **手写 RCON 客户端必须循环解析「所有完整包」，不能只取首包**：一次 `recv` 里常同时带回 auth 应答 + 命令应答，只读一包会拿到上一个响应；同时返回体长度要读满（截到 80 字会把 `tps` 这类长行截残 → 字段解析恒失败，误判成「服务器没响应」）。有 `scripts/rcon.py` 就别手搓。同理：`docker ps --format '{{.Ports}}'` 会把 `0.0.0.0:` 与 `[::]:` 各报一遍，展示/比对前先去重。**`docker ps --format` 的输出每行带 `\r`**：`docker ps --format '{{.Names}}' | while read c; do docker inspect "$c" …; done` 里 `"$c"` 是 `orzmc-caddy\r` → inspect 报 not found → 循环**静默返回空**，看起来像「没有容器引用该路径/该端口」（假阴性）；要拼命令先 `tr -d '\r'`，要批量取 label 就用单命令 `docker ps -a --format '{{.Names}}{{"\t"}}{{.Label "com.docker.compose.project.config_files"}}'`。
- ⚠️ **核心版本串只写在 `logs/latest.log` 头部**（`Loading Paper 26.3-246@...`）——服务跑久后日志尾部 grep 不到它，别因此判「版本读不出来」；读前 n 行再剥 ANSI。
- ⚠️ **版本比对端点会漂移，别用记忆里的 URL**：`api.papermc.io/v2` 已 sunset（返回非 JSON / exit 23）→ 用 `https://fill.papermc.io/v3/projects/{paper,folia,velocity}/versions/<ver>/builds` 并带 `User-Agent`；Geyser 不发 GitHub release（`api.github.com/repos/GeyserMC/Geyser/releases/latest` 恒 404）→ 走 `https://api.modrinth.com/v2/project/geyser/version?loaders=["velocity"]`。单源失败只在报告里标「查询失败」，不能让整份巡检挂掉。
- ⚠️ **哨兵/探针过滤日志 error 必须逐条解析 JSON 看 `logger`+`msg`，不能按关键字一刀切**：按 `'"logger":"tls' in l` / `'acme' in l` 这类字符串匹配，会把 Caddy 的 `tls.cache.maintenance` 尽力刷新 ARI 的报错算进告警，天天假红；反过来粗暴 `grep -v` 又容易把真续期失败一起静默。做法：`json.loads` 每行，写一个 `benign_xxx_error(rec)` 白名单函数（限定 `logger` 精确值 + `msg` 关键词），真故障（`http.acme_client` challenge failed、续期失败）保留；同 `(logger,msg)` 的重复条目合并计数，别刷 52 条同句。改完用 4 类人造日志行做断言自测（噪声排除 / 真故障保留），再手跑一次空输出。**日志里出现真实续期失败（`could not get certificate from issuer` / `waiting for solver … to be ready`）时，先看 `references/site-tls.md` 坑 10**：大概率是 DNS-01 传播撞上 DNS 负缓存，不要先去查 token 权限或 CA 配额。
- ⚠️ **探针/巡检脚本的输出纪律（老板定）**：全绿**静默**（空输出），故障靠状态文件去重（同一故障集合只在新增/变化或复述窗口到点时才说话，默认 6 小时），恢复发一条 ✅；**一律只报警、不自动重启容器/实例**——入口故障由老板人工拍板。写这类脚本时把 `REALERT_SECONDS` 和 `STATE` 文件路径做成常量，别在告警分支里塞重启命令。

- ⚠️ **no_agent 告警脚本：检出故障 ≠ 任务失败，退出码必须 0**：`orzmc_entry_probe.py` 最初在发现故障时 `return 1`，cron 把它记成 `last_status=error / Script exited with code 1` 并累加 `failure_streak`（实测连累到 4），真出故障时反而看不出「任务本身坏了」。正确做法：业务故障只走 stdout 告警 + 退出码 0；只有脚本自身异常才 `return 2`（`guarded_main()` 包一层 traceback）。
- ⚠️ **探针必须区分「入口挂」和「后端没起」两层**：Docker 引擎本身超时/不可用时，端口探测必然 6–7 项全红 —— 应当收敛成一条「Docker 引擎不可用，容器与端口无法核实」，别刷一屏；实例容器 `missing/stopped` 时 RCON 必然拒绝连接，应报「后端 xxx 实例 容器状态 stopped（面板手动启动）」，而不是把 RCON 的 ConnectionRefused 当成入口故障（2026-11-15 20:03 Docker Desktop 整体停机、22:13 恢复，代理自动回来、MC 实例按 `autoStart=false` 没起，正是这个场景）。
- ⚠️ **ViaVersion `block-versions` 安全基线（2026-11-10 定）**：ViaVersion 5.12.x 启动会警告「The Vanilla protocol of Minecraft 1.20.5-1.21.4 is easily exploitable」。正确解法 = 在 `plugins/ViaVersion/config.yml` 把 `block-versions: []` 改为块列表，4 个区间必须齐（缺一段等于没堵）：
  ```yaml
  block-versions:
    - "1.20.5-1.20.6"
    - "1.21-1.21.1"
    - "1.21.2-1.21.3"
    - "1.21.4"
  ```
  改完需**重启**（`/viaversion reload` 在装了 ProtocolLib 的服会踢人）。代价：这些版本的 Java 客户端会被踢（默认提示 `You are using an unsupported Minecraft version!`），**基岩不受影响**（走 Geyser 通道）。默认 `logging.log-blocked-joins: false`，要留痕得显式改 true。已落地：测试服 paper/folia + Exaroton；**国内服 MCSM 因 apikey 403 待老板手动**。
- ⚠️ **Geyser 报 `You are using an outdated version of ViaVersion` 时不要跟着升**：ViaVersion 目前最新只有 `5.12.3-SNAPSHOT`（beta，无正式版），按「只跟 release」纪律保持 **5.12.2**，该提示属正常噪音（测试服 folia 实测）。
- ⚠️ **PowerShell 脚本经 SSH 下发时禁止非 ASCII 字符（含 `…` `→` 中文标点）**：Windows 默认 GBK 读 UTF-8 文件 → 字符串引号失衡，报一串 `表达式或语句中包含意外的标记`，根因看起来毫无关联。脚本一律纯 ASCII + 单引号包双引号。
- ⚠️ **`ssh win "powershell -NoProfile -File X.ps1"` 会被执行策略拦下**（`未对文件 X.ps1 进行数字签名…无法在当前系统上运行`）→ 必须显式加 `-ExecutionPolicy Bypass`：`powershell -NoProfile -ExecutionPolicy Bypass -File E:/orzmc/tmp/x.ps1`。同一个坑也解释了「为什么不该把多行 PowerShell 塞进 `ssh win "powershell -Command ..."`」——`$u` / `$_.Name` 会被本地 bash 先吃掉，落盘 `.ps1` 再 `-File` 是唯一稳妥写法。
- ⚠️ **运行中容器的 bind mount jar 无法覆盖**（2026-11-16 实测）：代理容器 `orzmc-velocity` 持有 `E:/orzmc/eagler/proxy/plugins/Geyser-Velocity.jar`，`scp` 覆盖报 `dest open ... Failure`（文件被 JVM 锁）。`docker cp` 也写同一宿主文件，同样失败。**正解 = `docker stop <容器>` → 覆盖 → `docker start`**（无玩家时窗口 1–2 分钟；改前先备份旧 jar 到 `E:/orzmc/tmp/`）。实例内的 jar 因为实例本身是停止态，scp 直接覆盖即可。
- ⚠️ **插件备份必须「移出目录」（Move），不能只 Copy**：旧 jar 留在 `plugins/` 会与新 jar 同时被加载（Geyser/LuckPerms 这类同 plugin 名双份尤其危险，还可能让启动日志出现两份版本号）。正确顺序：`Move-Item` 到 `upgrade-bak-<日期>/` → 再投新版 → 校验目录里只剩新版。
- ⚠️ **Modrinth 只给 `sha512`/`sha1`，没有 `sha256`**：按 `hashes["sha256"]` 取会得 `None`，随后比对必然「不一致」，容易误判为下载损坏。用 API 返回的全部 hash 逐项 `hashlib.new(alg, data)` 比对。
- ⚠️ **「自建服务访问慢」先按入口分诊，不要从容器查起**：同一时刻同机并排测四条路径（源站 `127.0.0.1:<发布端口>` / 局域网 IP / 公网域名 / 同机另一条直连入口如 18443），量级差在哪段就归因在哪段。源站毫秒级 + 域名秒级 = 慢在入口（通配橙云隧道 / 代理绕行），此时查容器日志、CPU、DB 索引全是白费；静态资源命中 `cf-cache-status: HIT` 仍慢，也证明延迟在链路而非源站处理。**新建任何子域后先 DoH 查它解析到哪**（家宽 IP = 直连；Cloudflare 边缘 IP + CNAME 含 `cfargotunnel.com` = 被 `*.{SERVER_NAME}.cn` 通配橙云静默接进隧道）；回答「还有哪些服务受影响」= 把 Caddyfile site 块 + 容器宿主端口 + DNS 子域三份并起来逐个 DoH 归类——**是不是受害者只看 DNS 记录，与业务是什么无关**。量法/修法/验收 → `references/public-ingress-clash-tun.md` §9。
- ⚠️ **对比两端差异时，必须把同一探测也打到「已知可用」的一侧作对照**；两端探测结果一致 → 该维度**不是**根因，立刻换维度。只拿失败端的数据就下结论会把排查带向错误方向（例：把「没配 TLS 证书」当成基岩连不上的根因，实际两端探测行为一致，真因是 `advertise-addresses` 下发了错地址）。定性前先问一句：这个差异在「能用的那端」存在吗？
- ⚠️ **Geyser 切 `both` 模式：`advertise-addresses` 的端口必须等于 `webrtc-port`**（不是 `port`）。写错会变成「RakNet 老客户端能进、NetherNet 新客户端卡住」的半瘫，且两端日志都不报错 —— 只看日志永远找不到。
- ⚠️ **服务器主机跑着 Clash/代理（TUN 模式）时，`advertise-addresses` 只能写数字公网 IP**：系统 DNS 被劫持成 `198.18.x` 假 IP（连指定公共 DNS 也一样），`stun-discovery` 探到的是**代理出口地址**（实测返回代理机 IP + 随机源端口）→ 域名写法与留空都会把玩家导到死地址。自检：主机上 `Resolve-DnsName <域名>` 必须回真公网 IP、`curl -s https://ifconfig.me` 必须等于该域名 A 记录；任一不符 → 写 IP。动态 IP 变化交给 `nethernet_advertise_sync.py` 守护。
  ⚠️ **`orzmc.sh up` 会把该字段按 `EAGLER_PUBLIC_HOST`（域名）重写回去**（`lib/eagler.sh` 的 `eagler_patch_geyser()`，并打印「已修正 Geyser-Velocity/config.yml」）→ **每次 `up` 之后必查一次 `advertise-addresses`**：容器内解析该域名会经 WSL → Windows → Clash TUN 拿到 `198.18.x.x`，面板重启 velocity 后 Geyser 报 `Built-in signaling could not start … Advertised address 198.18.1.50 is special purpose, no player can reach it`（基岩入口瘫，Java 侧照常，极易漏检）。修法：`curl -s -H 'accept: application/dns-json' 'https://1.1.1.1/dns-query?name=<域名>&type=A'` 取真公网 IP → 写成 `["<LAN_IP>", "<公网IP>:19132"]`（端口 = 信令端口）→ 经面板 API `protected_instance/stop` 轮询到 0 再 `open` 重启 velocity（禁 `docker restart`）→ 日志须出现 `Built-in signaling started on http://0.0.0.0:19132`。**已根治（OrzMCDeploy 0.8.6）**：生成器（`lib/eagler.sh`）改为经 1.1.1.1/8.8.8.8 的 DoH 解析 `EAGLER_PUBLIC_HOST` 的 A 记录并写 `<IPv4>:<端口>`（过滤 198.18.0.0/15 等特殊网段；DoH 不通时 warn 并回落域名写法），`up` 打出 `Geyser 广播地址: <域名> → <IP>:19132` → 与 watchdog 的 `nethernet_advertise_sync.py` 段结论一致，不再互相覆盖。升级到 ≥0.8.6 后不必每次 `up` 手改；若仍见 warn 回落，查宿主对 `1.1.1.1:443`/`8.8.8.8:443` 的 HTTPS 是否被挡。

- ⚠️ **Git 不在任何 PATH 里（HKCU 与 HKLM Path 均无 git 目录），但本机确实有 Git**：`C:\Program Files\Git`（现只剩空壳 cmd/ 与 etc/）与 Hermes 自带 `%LOCALAPPDATA%\hermes\git\{cmd,bin}\git.exe` 都在 —— 交互 bash 里 `which git` 命中的 `hermes\git\mingw64\bin\git.EXE` 只是 MSYS 自己的 PATH。服务/SSH 会话按 PATH 找必然 `FileNotFoundError`，脚本里一律用 `resolve_git()` 四级兜底（`shutil.which` → `C:\Program Files\Git\cmd\git.exe` → `%LOCALAPPDATA%\hermes\git\cmd\git.exe` → `…\bin\git.exe`），禁止裸写 `["git", …]`。
- ⚠️ **`[Environment]::SetEnvironmentVariable('Path', $v, 'User')` 会把 REG_EXPAND_SZ 降级成 REG_SZ**（实测：写后 `GetValueKind` = `String`，`%JAVA_HOME%` 从此不展开，Path 变成死字面量）。要保留变量形式必须 `Set-ItemProperty -Path HKCU:\Environment -Name Path -Value $v -Type ExpandString`，改完回读三样确认：kind = `ExpandString`、原文含 `%JAVA_HOME%\bin`、`ExpandEnvironmentVariables(原文)` = 期望绝对路径。
- ⚠️ **配置重建升级（OrzMC/EzShops 等）备份必须隔离目录**：旧配置备份与"拉新配置"严禁写同一目录——拉新强制用 `*_new/` 独立目录（2026-08-09 实测教训：复用同一 outdir 导致旧备份被新默认配置覆盖，迁移依据永久丢失；/tmp 无 Time Machine/APFS 快照兜底）。备份后**立即打印内容摘要（key: value）核对**，并二次复制到 `~/backups/`；迁移前先 diff 新旧确认依据完整
- ⚠️ **破坏性升级（删配置重建）前**：先 `skill_view` 查技能已有脚本/端点结论（mcsm_delete.py 用 `{"targets":[...]}`、MCSM 重启用 `api/protected_instance/restart`、Exaroton 上传用 PUT+UA），不凭记忆手写；备份/迁移清单先列给用户确认（plan-first）
- ⚠️ **官网（OrzMCSite）改完配置怎么发布**：`E:/orzmc/src/OrzMC/site` → 提交并 `git push origin main` 即触发 `Publish Web Page` + `pages-build-deployment`（静态站 `https://orzmc.{SERVER_NAME}.cn`）；**子模块常是 detached HEAD，先 `git checkout main` 再 `git rebase origin/main` 后推**。父仓 `OrzMC/OrzMC` 的 `main` 有分支保护（必过 `verify` 状态检查、禁直推）→ 必须 `git checkout -b <branch>` + `git push -u` + `gh pr create --head <branch>`，`gh pr checks` 变 pass 后 `gh pr merge --squash --delete-branch`，最后本地 `git reset --hard origin/main`。**两个后续坑**：① squash 合并后本地 `main` 与远端 **diverged**（本地那笔内容已进远端但 hash 不同）→ `git switch main` fast-forward 失败属正常，先 `git fetch` 再重置，别当冲突处理；② `git reset --hard` / `rmdir /s /q` 在 Hermes 会弹审批、老板常不在跟前 → 先说明再执行，或走非破坏替代（`git branch -m main local-merged-<n>` + `git switch -c main origin/main` 效果等同且旧 commit 留作备份）；③ **判断 PR 是否真合并/推送是否真落地不看命令回显**（可被截成 `1 lines output`），用 `gh pr view <n> --json state,mergeCommit`、`git ls-remote origin main` 或 `git log --oneline -1` 回读。验证发布生效：抓线上页面 grep 旧端口为 0，或看 server_status JSON 里的 `web_port`。
- ⚠️ **测试服 RCON 已关闭（2026-11-19）**：`enable-rcon=false`、`rcon.password` 清空、实例不再发布 25575/25576；控制台操作改用面板 API（`protected_instance/stop|open`）+ 读 `logs/latest.log`，探针已自动跳过 RCON，勿再按老流程用 RCON 发命令；`grim_kick_ban.py` 因此不可用。
- ⚠️ **改 MCSM 实例的 `docker.ports` / `server.properties` 后必须重启 daemon 才重载**：`InstanceConfig/<uuid>.json` 被 daemon 常驻内存持有，**只改磁盘文件不生效**（面板/`docker ps` 里仍是旧映射，看起来像「改了没用」）；正确顺序 = 停实例 → 改 `server.properties`（服务端只在启动时读它）→ 改 `InstanceConfig/*.json` → `docker restart orzmc-mcsmanager-daemon` → 面板 `protected_instance/open` 起服，再逐项回读端口。改前把两份文件各 `.bak` 到 `tmp/<改动名>-<日期>/`。**关掉一个被探针依赖的服务（如 RCON）时，同轮把探针改成按配置自检**（读 `enable-rcon` 决定是否探测），否则连通性检查会长期误报「后端未启动」。
- ⚠️ **Modrinth 多 loader 项目取 jar 不能取 `files[0]`**：Chunky 这类项目同一版本号下并存 fabric/neoforge/forge/paper/folia/sponge/bukkit 多个 version 条目，`project/{slug}/version` 返回按时间排序，首条常是 Fabric —— 照抄 `files[0]` 会把 Fabric 版插件装到 Paper 上。正确姿势：先按 `version.loaders` 里含 `paper`（或 `folia`）筛出目标 version 条目，再取它的 file；Chunky-Paper 的 loaders 就是 `['folia','paper']`（同一 jar 双平台）。装完用 jar 内 `plugin.yml`/`paper-plugin.yml` 的 `folia-supported: true` 二次确认。
- ⚠️ 下载必须校验 sha256，防止损坏 jar（Modrinth 只给 sha512/sha1，按返回的全部 hash 逐项比）
- ⚠️ **备份分层**：插件升级无需备份 jar；服务器核心 jar 升级需备份旧 jar 回滚（upgrade 自动做）；**世界/玩家/LuckPerms H2/配置必须定期备份**
- ⚠️ 服务器运行中不要替换 jar（先 stop 再升级）
- ⚠️ 插件必须匹配 MC 版本（Modrinth API 用 `game_versions` 过滤）
- ⚠️ eula.txt 不写 `eula=true` 服务器拒绝启动
- ⚠️ Java 25 只能跑 26.x；老版本需要旧 JDK
- ⚠️ **经 `ssh win` 跑 PowerShell：复杂逻辑一律写成 `.ps1` 文件上传再 `-File` 执行**，不要把多行脚本塞进 `ssh win "powershell -Command ..."`——双层引号会把 `$var` 吃成空（报 `foreach 缺少变量名` / `=E:/... 无法识别`），排查十分钟才发现是转义。**`.ps1` 只写纯 ASCII**：含中文的脚本以 UTF-8 无 BOM 传过去，Windows PowerShell 5.1 按 GBK 解码 → 乱码 → ParserError（要中文就存 UTF-8 BOM，或改在 Mac 侧读文件）。
- ⚠️ macOS bash 3.2：`$var` 后接全角字符（如 `（`）会报 unbound variable，必须写 `${var}`
- ⚠️ MCSM 有玩家在线时严禁 stop/restart/command/文件操作（先查 `info.currentPlayers`）
- ⚠️ **MCSM 升级跨大版本（如 26.1→26.2）**：世界数据首次启动自动转换（日志 `Starting upgrade for world`），确认无玩家时段操作

## 验证
- **交付链路验收（写老板 S: 盘 / 任何远端共享）= 真实文件 + 落点回读 + 两侧 sha256 一致**，三步缺一不可：
  `scripts/deliver_selftest.py` 把真实报告按 `orzmc_paths.deliver_dir()` 落盘并打印两侧哈希（日志 `E:/orzmc/reports/deliver-selftest.log`）；`scripts/deliver_probe.py` 只做**目录级探活**。
  ⚠️ **目录可写 ≠ 交付成功**：探活脚本自己要是有 bug（如 `p / "x_%s" % pid` 的优先级错）会把可写目录报成不可写，反过来也可能假阳性 → 结论必须用真实文件哈希闭环。
- `curl -s localhost:25565` 返回 Minecraft 协议字节 = 服务器在线
- 日志出现 `Done (Xs)! For help, type "help"` = 启动成功
- `ls plugins/` 看到 jar = 插件已安装
- 三端对齐：插件 sha256 一致 + 版本号一致
