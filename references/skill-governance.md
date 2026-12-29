# orzmc 技能治理（决策记录与纪律）

> 2026-12-19 从 SKILL.md 本体外迁：这些是**一次性拍板的规则/流程**，不是每次排障都要读的决策路径；改技能/改口径前先读本篇。

## 版本纪律（2026-11-02 老板定，权威）

| 对象 | 规则 | 说明 |
|:--|:--|:--|
| **第三方插件** | **只跟 release 正式版** | beta / alpha / SNAPSHOT 一律不升；已装的预发布构建应**回退到正式版** |
| **MC 核心** | 只升 **STABLE / BETA** | ALPHA（如 Folia 26.3-6）不动，只记录 |
| **OrzMC 自研插件** | 豁免上述插件纪律 | 测试服刻意走 Hangar beta 通道验证功能 |
| 例外判定 | 上游**只发**一种构建（如 Geyser 只发 build 快照、GrimAC 的 alpha 曾为 26.3 支持）时 | 需逐个说明理由，并在巡检报告里标注 |

⚠️ **比对「最新版」必须先按 `version_type=release` 过滤，再比版本号**（2026-11-02 真实疏漏）：
ViaVersion 最新一条是 `5.12.3-SNAPSHOT`，只看「最新一条」会把整项误判为 SNAPSHOT 跳过，而 10-27 发布的 **5.12.2 正式版**就在下面。
`mc_version_check.py` 已按此改造：✅=最新正式版 / ⚠️=有正式版可升 / 🔵=部署为预发布或高于正式版（应回退）。

### 改「运行态口径」时的同步面（少改一处就少一条假告警）

改实例启停/入口拓扑（如 Hub→等待屋、常驻→按需睡醒）不是改文档的事，而是改一批**默认判断**。按这个顺序走完再汇报：

1. **脚本**：`orzmc_selfcheck.py`（实例状态项 + `BASELINE`）、`orzmc_entry_probe.py`、`orzmc_weekly_patrol.py`、`orzmc_monday_report.py`（后端异常判定与待办）——四个都要过一遍，尤其是「实例没在跑 ⇒ 故障」这类隐含前提。
2. **验证**：每个脚本 `py_compile` + **实跑一次**，条件是该跑的那一份（宿主 `%LOCALAPPDATA%\hermes\scripts` 或技能 `scripts`，见 stub 纪律），并确认新常态（休眠）被当成 ✅/💤 而不是 ❌；输出为空可以是「全绿静默」，但要先看到一次带内容的结果。
3. **文档**：SKILL.md 的速查表行、基线区块、`autoStart/autoRestart` 段、巡检调度叙述；涉及的 references 加一条「现状」声明；退役方案的文档**保留但加退役横幅**（只留成本对照），不删——删了下次会重新调研一遍。
4. **cron**：调度名与段号以现跑 `cronjob_manage list` 为准改叙述；入参没变就不要动 job 定义。
5. **memory**：拓扑/口径类结论必须回写，否则下个会话又按旧拓扑排障。

**TPS/玩家数取数纪律**：**从 `logs/latest.log` 读**，面板 `outputlog` 只做兜底（缓冲会截断，表现为「日志与面板都读不到 TPS」的假告警）。两种格式都要认：Paper `TPS from last 1m, 5m, 15m: a, b, c`；Folia 分区行 `at X.XX TPS`（多行，取 **min** = 最差分区，否则会拿平均值掩盖卡顿）。日志内容先剥 ANSI 色码再解析，否则数字前会粘色码。

## 技能真源与编辑纪律（2026-11-17 老板决策）

> **一句话**：**Minecraft 相关的一切只在 Windows Hermes 上做，Mac 端不再处理 MC。** 本技能的唯一真源是 Windows `C:\Users\WangA\AppData\Local\hermes\skills\gaming\orzmc\`。

- **编辑**：在 **Windows 侧**的 Hermes 会话里用 `skill_manage` 改本机技能目录（= 真源 B）；不要再在 Mac 上编辑本技能再同步（2026-11-16 的"Windows 唯一真源 + Mac 编辑后 tar 同步"是自相矛盾的，导致双端漂移：Mac 2.6.5/266 文件 vs Windows 2.6.4/269 文件）。
- **发布（改完技能后必做）**：技能有**自己的仓库** `OrzMC/OrzMCAdmin`（独立版本线、独立打 tag），monorepo `OrzMC/OrzMC` 以 **git submodule** 挂在 `.agents/skills/orzmc`。三级单向流 `B 本机真源 → SK 技能仓（镜像+脱敏+leak 门禁+PR+tag）→ R 主仓 bump gitlink 指针`：
  ```bash
  bash ~/AppData/Local/hermes/scripts/orzmc_publish.sh --status   # 只看差异
  bash ~/AppData/Local/hermes/scripts/orzmc_publish.sh           # 建分支 + 开技能仓 PR
  bash ~/AppData/Local/hermes/scripts/orzmc_publish.sh --merge   # 前提：技能仓克隆 E:/dev/OrzMCAdmin 与 monorepo E:/dev/OrzMC 都在 main；合并 + 打 tag + bump 主仓指针
  ```
  - **绝不反向拉取**：技能仓里是脱敏占位符版，拉回本机会污染真实域名/IP。
  - **不要在 `E:/dev/OrzMC/.agents/skills/orzmc` 里直接改技能文件**：那是技能仓的 checkout（脱敏版），改动既回不到真源 B，也会被下一次发布覆盖。
  - **`160000` 守卫**：bump 指针前 `git ls-tree HEAD -- .agents/skills/orzmc` 的模式必须是 `160000`；仍是普通目录时 `git submodule update --remote` 静默 no-op，`git add -- <SUB>` 会提交工作区残留差异，产出「只改 1–2 个文件」的伪 bump PR。
  - **镜像白名单按扩展名逐项覆盖，且必须按白名单递归 `find`**：白名单漏一种扩展名不报错、那类文件永远进不了仓（`scripts/*.ps1` 曾长期漏同步）；同理，逐目录枚举（写死 `cp references/*.md`、`cp scripts/*.sh` 一层 glob）会把**新加的子目录**（`references/archive/`、`scripts/<分组>/`）静默跳过 → 先 `find <B> -type f | sed 's/.*\.//' | sort | uniq -c` 列全扩展名再补规则；脚本侧一律 `find` 递归建目录复制，改完目录结构后回读技能仓文件数应等于 B 的白名单命中数。
  - **改技能 = 两步提交**（技能仓 PR + 主仓指针 bump PR），这是「独立版本线 / 可单独 clone」的必要成本，老板已明确接受。
  - 完整流程（脱敏规则、门禁中止处置、submodule 一次性迁移、`CLOSED+merged:true` 判读）见 `references/skill-publish-flow.md`。
- **Mac 侧已退休**：本地技能副本移出 skills 树（`~/.hermes/skills/` 下不再有 orzmc），Mac 的两条 orzmc cron 已删除，Mac 端脚本归档在 `~/.hermes/scripts/.archive-20261116/`。Mac 只保留"接收交付文件"这一件事（`S:\` = Mac `~/Downloads`）。
- **同步纪律（若某天必须从他机同步）**：`tar -cf x.tar -C <skills>/gaming orzmc` → `scp` → **解压后必须回读 `SKILL.md` sha256 与文件数**；`tar` 解压**不会删除**目标侧多余文件，必须显式比对文件清单并清理（曾因此残留改名/归档前的旧文件）。
- 迁移/双端状态的完整来龙去脉见 `references/hermes-ops-endpoint.md`。
- 🔴 **改本技能文档时，示例命令里不能出现 `apikey=` / `token=` 这类字面参数**：`skill_manage` 的安全扫描把它当「凭据外泄」判 CRITICAL，**整批操作回滚**，且回滚可能因文件占用而失败（会在技能目录旁留下 `.rollback-broken`）。凭据一律写成「调用 `POST /api/xxx`，凭据抳取方式见参考文档」，不写进 URL 示例。
- 🔴 **引用编号（ADR-xxx / issue / ticket）前先核实它真实存在，核实不到就改写成「日期 + 事实陈述」**：本库曾整批文档引用一个从头到尾都不存在的 ADR 编号，下游读者会以为有一份决策记录可查。核实成本只是一次 `grep -rl "<编号>" <repo>/docs` + `git log --oneline --grep`；查无 → 全库改成「某日起…」的日期陈述，别保留编号当装饰。
- 🔴 **脱敏/清洗脚本的临时占位串，不能用会被它自己的正则二次命中的形态**：`_mask_versions()` 曾用含 `ADR-0xx` 字样的占位符，同轮「消除悬空 ADR 引用」的替换规则把它再改一次 → 脱敏还原失败、报告里的版本基线被毁。占位串一律选正文绝不可能出现的形式（`@@VER%d@@`），并在生成后断言「脱敏 → 还原」往返一致。
- 🔴 **改「最近变更」表这类 Markdown 表格行后必须逐行回读**：在 `new_string` 里写 `\n` 会被当字面量落盘，新行粘在上一行尾部（渲染成一行、版本号查不出来），事后 grep `^| 2.8.2 |` 才看见。改表的做法：新行整行写入（换行用真换行不写转义），改完 `grep -c '^| <版本> |'` + 打印表头附近 10 行确认每行独立；超过 3 条就把表尾搬到 `references/changelog-archive.md`。
- ⚠️ **发布前先看 `orzmc_publish.sh --status` 的**全量** diff，别只看自己这轮改的文件**：上一次只改了一半（文档改了但没跑 publish、或 publish 中途失败）的改动会静默随本轮版本一起进仓（同一 PR 混入上轮内容）。要么先弄清来源并在 PR/汇报里点明「含 N 个上轮未发布文件」，要么拆两次发。
- ⚠️ **跨技能引用只写路径不写 `.md`**（如 `devops/xxx/references/yyy` 或 本技能 `references/archive/<name>`）：`scripts/skill_self_check.py` 把带后缀的形式判成技能内死链，自检天天报红。

## 测试归属：仓库 vs 技能（2026-11-16 老板决策）

**原则**：**产品行为的断言只放仓库**（OrzMCPlugin 的 `src/test` / `src/integrationTest` / `e2e/`，由 CI 每次跑）；技能只留「够不到 CI 的运维探针」和「第三方插件的现场回归」。写新测试前先问一句「能不能进仓库 CI」，能就别写进技能 —— 技能里的"测试"没人跑，只会造成"有覆盖"的错觉。

| 技能脚本 | 测什么 | 判定 |
|:--|:--|:--|
| `portal-transfer-test.js` | 传送门 transfer 触发 | ❌ **已归档**（2026-11-16）：脚本自述「mineflayer 位置同步与服务器端不一致，tp 到门中心也不触发 PlayerPortalEvent」= 不能当断言；仓库已有 `PortalIntegrationTest` + `PortalServiceTest`/`PortalBuilderTest`/`PortalCleanerTest`/`PortalPersistenceTest`/`PortalLabelRendererTest` |
| ~~`perm-tier-test.js`~~ | 三档 LP 组权限矩阵（default/member/builder） | ✅ **已迁入仓库并删脚本**（PR #609 合并 `546f118e`）：`e2e/ci/perm-tiers-probe.js` + Gradle `e2eLocalPerm` + CI job `e2e-perm`，21 条断言、装真实 LuckPerms、只用插件自身节点；技能侧已删，**别在这里补同类断言** |
| ~~`villager_portal_test.js`~~ | 实体（村民）过真实传送门 | ✅ **已迁入仓库并删脚本**（PR #609 合并 `546f118e`）：`e2e/ci/entity-portal-probe.js` + Gradle `e2eLocalPortal` + CI job `e2e-portal`，7 条断言（门结构/过门前在场/落地维度/坐标清理）；技能侧已删 |
| `check-death-chest.js` | 死亡箱生成回归 | ✅ 保留：测的是第三方 `devcyntrix/death-chest`（本地修复版），不属 OrzMCPlugin 仓库 |
| `perm-check.js`、`portal-probe.js` | 玩家身份查 LP 输出 / 方块扫描 | ✅ 保留：纯观察探针（RCON 不回显 LuckPerms 输出，权限只能玩家身份查） |
| `check_lsdb.py`、`shop_arbitrage_check.py` | LoginSecurity 库 / EzShops 套利 | ✅ 保留：第三方插件数据核对 |
| `connectivity_check` / `orzmc_entry_probe` / `mc_version_check` / `deliver_*` / `skill_self_check` | 入口、连通、版本、交付、技能自身 | ✅ 保留：运维检查，不是产品测试 |

**仓库侧三层测试在哪**（以后找覆盖看这里）：`src/test`（单测，L0）· `src/integrationTest`（MockBukkit 集成，L1，17 个集成测试类）· `e2e/cases/01-06`（真实服 L2 手动套件）+ `e2e/ci/player-probe.js`（玩家侧自举，**CI 每次跑**，模式 = Gradle 任务自建服务端 + `node` 探针 + 控制台断言）。新增同类任务照这个模式（已落 `e2eLocalPerm` / `e2eLocalPortal`）。**写这类断言的规则 → `references/plugin-e2e-testing.md` §CI 自举 E2E**：日志类断言必须限定到本次测试造的对象（裸串会被全新世界里无关的自然实体命中→假红）、每个 PASS 前加前置守卫防假绿、探针客户端版本有协议天花板、异步写库的中间件用可数证据同步而不是 sleep。

**脚本双副本纪律**：cron 用的权威副本在 **Windows** `%LOCALAPPDATA%\hermes\scripts\`（Mac 端已归档 `~/.hermes/scripts/.archive-<日期>/`），技能 `scripts/` 下的同源副本仅供分发——**只改一边会导致下次巡检跑旧逻辑**；改完必须比对两份一致（Mac `shasum -a 256` / Windows `Get-FileHash -Algorithm SHA256`）。⚠️ Mac 上 `cp -f` 有 `-i` 别名会交互提示导致静默不覆盖 → 用 `\cp -f`。

⚠️ **`tar` 解包只覆盖、不删除：删/改名脚本后对端会留「幽灵副本」**。技能镜像同步用的 `tar -cf … | scp | extract` 流程不会清掉目标端已不存在的文件，**只比 `SKILL.md` 的 sha256 或只数 `SKILL.md` 一致就宣布同步完成，会漏掉**——Mac 上删掉的脚本在 Windows 技能目录里照样在，将来可能被 `skill_view`/脚本索引捡回来，或反过来被当成真源。纪律：① **增删脚本后按「文件计数」核对两端**（`tar -tzf x.tar | wc -l` vs 对端文件数），sha 只证明内容一致、不证明集合一致；② 删除脚本时先在源端归档（`~/.hermes/scripts/.archive-<日期>/`）再删，然后**在对端显式 remove 同一个文件**（Windows 用 `Remove-Item -LiteralPath <绝对路径>`），不要指望下一次同步替你清；③ **只比总数会漏「一增一删相抵」**：两端各导出相对路径清单（`find . -type f | sed 's|^\./||' | sort`）+ 做**集合差集**，必须看到「仅对端有」为空才算同步完；④ 两端清单常因编码对不上（Windows 侧带 **UTF-8 BOM**）→ Mac 端比较/解析一律按 `utf-8-sig` 解码，否则全行都判不同、差集全是假噪声。

> 巡检纪律：**只读**；每部分必须给「数据有效性证据」（文件数/条目数/实例数），数据源不可达时显式写「本次无效」，禁止输出假绿结论。
> **落盘前脱敏（2026-11-09 起强制）**：报告/脚本/docstring 里的公网 IP 一律写成 `<公网IP>` / `<生产公网IP>`（域名可写）；`secret_guard` 会在 bisync 前拦截，命中即中止推送 —— 先脱敏再推送，不要绕过门禁。

