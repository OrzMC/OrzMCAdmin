# 登录/认证插件选型：密码为什么会落盘、ProtocolLib 为什么必要、Folia 上为什么危险

服务器是 Velocity（offline-mode + forwarding）+ 后端 Paper/Folia 时，登录在**后端**完成，于是密码是否落盘成了插件的事。

## 1. 机制：没有 ProtocolLib 就有明文密码写进磁盘

Bukkit 系服务端把 `/<cmd> <args>` 当**聊天消息**处理：玩家输入 → 进入服务端聊天通道 → 才轮到插件截获。这条通道自带一个日志分支，原样把**整行**打进控制台和 `logs/latest.log`（典型形态 `<player> issued server command: /login hunter2`，也有插件自己 `getLogger().info(...)` 版本）。所以：

- **没有 ProtocolLib**：密码以明文出现在 `latest.log`、`logs/<日期>-<n>.log.gz` 归档、以及任何日志采集端（面板日志查看器、spark、docker logs）。这是真实凭据泄露，不是「日志噪声」。
- **有 ProtocolLib**：它在 Netty 管道层先截走这个包，消息根本进不了聊天分支 → 控制台看不到、其他玩家也收不到。SimpleLogin 因此把 ProtocolLib 列为 softdepend：有则拦截，无则降级成「明文登录」。
- 症状识别：启动日志出现 `ProtocolLib not found - /login and /register will be logged to console in plaintext.` 即坐实。

## 2. ProtocolLib 在 Folia 上为什么不能随手装

ProtocolLib 本质是 Netty 管道注入 + 反射，天然假设「包处理在主线程」。Folia 的 region 化线程模型打破这个前提，官方没有 Folia 支持（只有第三方分支试验）。失败模式有两条，都很难看：

- 插件 enable 失败（等于没装，密码照旧落盘，还以为已经修好）；
- enable 成功但多 region 并发下发包处理异常，**登录流程卡死 → 玩家进不来**。账号安全问题搭上登录不可用，比原来的日志落盘严重。

结论：**「Folia 缺 ProtocolLib 导致明文登录」不要用装 ProtocolLib 来解决**。先说明机制与风险，把选项交用户拍板。

## 3. 三条替代路径（按成本排序）

| 方案 | 做法 | 代价/风险 |
|:--|:--|:--|
| 消除需求 | 只在 lobby 登录一次，后端（Folia）关掉登录插件的 `login` 流程 | 依赖 Velocity 不允许绕过 lobby 直连后端：`try=lobby` 只管首次落地，`/server <backend>` 是放行的 → 先确认转服时的会话判定（`forwarding` 模式 + 后端 `online-mode=false` 时后端会当成新玩家） |
| 换插件 | 换不依赖 ProtocolLib 的认证插件（AuthMe 系有 Folia 兼容分支） | 要迁移账号（哈希算法不同，BCrypt 与自研哈希不通用）；Folia 上仍需实测登录链路 |
| 装 ProtocolLib | 用非官方 Folia 分支 | 登录链路断裂风险不可控，不推荐在生产 |

## 4. 多后端登录插件必须统一

两个后端分别用 LoginSecurity(BCrypt) 与 SimpleLogin(自有哈希) 时，同一份账号密码在另一服**不可登录**，玩家看到的是「密码错」而非「换了插件」。巡检时把两侧插件名+版本并列核对；要统一就一次迁完（迁完先在影子端口压测一轮登录，再切主入口）。

## 5. 换插件：候选活跃度核对与迁移兼容性

老板问「LoginSecurity 有没有平替、有没有还活跃维护的」时，**先用量化活跃度说话**，别凭印象报插件名：

```bash
# Modrinth：最近发布日 + 下载量 + 支持的 loader（看有没有 folia）
curl -s "https://api.modrinth.com/v2/project/<slug>" | jq '{updated,downloads,loaders}'
curl -s "https://api.modrinth.com/v2/project/<slug>/version" | jq '.[0]|{version_number,date_published}'
# GitHub：最后 push、归档标记、最新 release
gh api repos/<owner>/<repo> --jq '{pushed_at,archived,stargazers_count}'
gh api repos/<owner>/<repo>/releases/latest --jq '{tag_name,published_at}'
```

判定口径：`pushed_at` 距今数月以上、或最新 release 停在一年前 = 不能用「活跃维护」形容它；`loaders` 里没有 `folia` 就是 Folia 后端不可选（本服 folia-test 在用 Folia）。

选型对照（Bukkit/Paper 后端、offline-mode、要 Folia + Geyser 兼容）：

| 候选 | 适用性要点 |
|:--|:--|
| **AuthMeReloaded**（6.x，Modrinth slug `authmereloaded`） | 首选：发布最频繁、支持 Folia/Bukkit/Velocity/Bungee、自带旧库 converter、2FA/邮箱找回/防爆破。**BCRYPT 支持 `$2a$` 前缀、密文 60 字符**，与 LoginSecurity 存的 `$2a$10$…` 同族 → 迁移可行 |
| **Simple Login**（slug `simple-login`） | 轻量、Paper/Folia、BCrypt+SQLite+TOTP；但**自有哈希格式**，账户与 LoginSecurity 不通用；若另一后端已在用它，就存在两套账号（见 §4） |
| LibreLogin（kyngs） | 多平台 + limbo 登录页，但 release 长期停在旧版、推送稀疏 → 26.x/Folia 适配要自己验 |
| nLogin | 免费版与开源分支分裂（OpeNLogin 星数很低），不建议 |
| FastLogin | **不是替代品**：它是 offline 服上的「正版账号自动登录」补丁，需配 AuthMe 使用 |
| LimboAuth | Velocity-only，已停更 |

迁移踩坑与口径：

- **内置 converter 不可盲信**：AuthMe 有 `loginsecurity` converter，但社区有反复报告的「导入后密码校验失败」→ 方案必须写「抽样 3–5 个真实账号验证」，不行就自己把 `LoginSecurity.db` 的 `ls_players.password` + 算法名 `BCRYPT` 直接写进 AuthMe 的表（迁移脚本 `scripts/migrate_loginsecurity_to_authme.py`）。
- 先确认源库形态：SQLite 表/列名、算法编号（LoginSecurity `hashing_algorithm=7` = bcrypt）、账户总数、`session-timeout`/`login-timeout`；这些决定导入 SQL 的字段映射。
- Folia 后端上不要装 ProtocolLib 去堵明文登录（见 §2/§3），换插件时把「是否需要 ProtocolLib」作为硬约束先问。
- 结论必须给「迁移成本（账号数、哈希兼容性、Bedrock/Geyser 登录重测、回滚方式）」——回滚 = 停服换回旧 jar + 原 db，永远保留原 db 备份不动。

## 6. 缓解措施（不动架构时）

- 日志权限收紧 + 归档 gz 不进备份上传（明文已经落盘时，唯一能做的是缩小暴露面）；
- 巡检脚本对 `issued server command: /login` 和 `will be logged to console in plaintext` 两类行单独告警，避免「知道有泄漏但没人看」；
- 引导玩家改用 `/login` 的 GUI/物品栏形式（若插件支持 InventoryGUI），减少命令行走聊天通道的比例——治标。
