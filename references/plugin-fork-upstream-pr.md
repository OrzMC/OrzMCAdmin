# 第三方插件 fork 维护与上游 PR

适用：`tools/<plugin>` 这类自带 fork 的第三方 Bukkit/Paper 插件——修 bug、跑测试、判断 fork 与上游差异、给上游提 PR、bump 子模块指针。

## 1. 先把三方关系钉死

- 链路：`E:\dev\OrzMC`（monorepo，只存子模块指针）→ `OrzMC/<plugin>`（fork）→ 上游作者仓库。
- `git submodule update --init tools/<name>` 后子模块通常处于 **detached HEAD**，别在那个状态下 commit / push main（`push origin main` 会返回 Everything up-to-date 骗人）。先建分支。
- fork 关系不要从 README 推断：`gh api repos/OrzMC/<name> --jq '{fork,parent:.parent.full_name,default_branch}'`。
- 浅克隆下的 `git rev-list --count HEAD..upstream/main` 不可信，先 `git fetch --unshallow upstream main` 再数。
- 判断上游是否真的在动：`gh api repos/<up> --jq .pushed_at`。「同步上游最新」很多时候是 no-op，要明确告诉用户“上游落后 0 提交”，而不是含糊说已同步。

## 2. 构建与测试（Maven / Windows git-bash）

- 机器上不一定有 mvn：下 `apache-maven-*-bin.zip` 解压到 `E:\deploy\tools`，用包装脚本调用：`java -classpath "$M/boot/plexus-classworlds-*.jar" -Dclassworlds.conf="$M/bin/m2.conf" -Dmaven.home="$M" org.codehaus.plexus.classworlds.launcher.Launcher "$@"`。**`m2.conf` 在 `bin/` 不在 `conf/`**；git-bash 下自带 `mvn` 脚本算不出 MAVEN_HOME，直接调 java 最稳。
- **必须带 `clean`**：`target/` 里按旧 `paper.version` 编出的 class，换版本后会以 `IncompatibleClassChangeError: Found interface X, but class was expected` 炸在 GUI/事件测试里——看着像代码 bug，实际是残留类。
- `paper.version` 要显式指定：pom 默认值常落后于 MockBukkit 版本，表现为测试编译报找不到 `io.papermc.paper.datacomponent.DataComponentType` 之类的新 API 类。取值从 `.github/workflows/ci.yml` 的 unit-tests job 抄（例如 `1.21.11-R0.1-SNAPSHOT`）。
- 标准命令：`mvn -B -ntp -Dpaper.version=<ver> clean test`。
- **基线对照**：`git worktree add <tmp> upstream/main` 起一个纯净 worktree 跑同一条命令。测试红了先问“是不是环境/版本”，再问“是不是我们的改动”。
- 控制台编码是 GBK：日志重定向到文件后，用 Python `raw.decode('gbk', errors='replace')` 再筛 `Tests run:` / `BUILD` / `COMPILATION ERROR`；直接 grep 会报 `Binary file matches`。

## 3. 差异盘点与 PR 拆分

- `git log --oneline upstream/main..HEAD` + `git diff --stat upstream/main..HEAD`，把提交分三类：**自用业务改造**（改价、改样例、换 storage/game-mode）、**通用 bug 修复**、**本地化**。
- 只有通用 bug 修复能提上游；业务改造混进 PR 等于让维护者替我们做取舍。
- 拆分：从 `upstream/main` 拉分支再 `git cherry-pick -x <sha>`。修复被夹带在大提交里时，用 `git checkout <fork-main> -- <file>` 取整文件最终态——前提是先 `git diff upstream/main <fork-main> -- <file>` 确认该文件的差异是**纯新增**。
- 每个分支单独跑相关测试（`-Dtest='*Transaction*'`、`-Dtest='MessageFilesDuplicateKeyTest'`）再 push。
- `*IT` 集成测试常年红（要 DB/存储），先查是不是已有 issue 登记的已知问题，别背到自己身上。

## 4. 提 PR / 回帖

- `gh pr create --repo <up> --base main --head OrzMC:<branch>`——跨 fork 的 head 必须带 owner 前缀。
- 正文结构：现象 → 根因 → 改动（按文件）→ 复现与测试结果（贴 `Tests run: N, Failures: 0, Errors: 0`）→ 已知无关失败。
- 用 `Fixes #N` 关联 issue；PR 没有对应 issue 就先建一个，否则合并时不会自动关闭。
- 查状态：`gh pr view <n> --json state,mergeable,mergeStateStatus`。`MERGEABLE` + `BLOCKED` = 只差维护者审查——我们对上游通常只有 `pull` 权限（`gh api repos/<up> --jq .permissions`），永远合不了，别答应“我来合并”。
- **删了头分支的 PR 无法 reopen**，只能推分支开新 PR；先 `gh api repos/<fork>/branches/<branch>` 确认分支还在。
- 关掉的 PR / 悬挂的 issue：用 timeline API 查 `closed` 事件的 actor，先分清是维护者拒的还是自己关的，再决定要不要重提。

## 5. 子模块指针 bump

- monorepo 里只 `git add tools/<name>`，提交 `chore(tools): bump <name> → <sha>`，走 PR（main 受保护）。body 写清这个 SHA 里修了什么。
- 合并后校验：`gh api repos/OrzMC/OrzMC/contents/tools/<name>?ref=main --jq .sha` 应等于目标 SHA。
- 指针 bump 与 fork 侧修复是两个动作：先合 fork（或 PR #4 那种 squash 后的新 main），再 bump，顺序不能反。

## 6. shell 引号坑

- `gh issue comment --body "含 \`反引号\` 的正文"`：bash 会把反引号当命令替换执行，正文被吞词。**带反引号或多行的正文一律写文件用 `--body-file`**，或 Python `subprocess` 传参。发完用 `gh api .../comments --jq` 读回确认没被截断。

## 7. `git status` 里的 `M plugin` 不一定是脏数据（2026-11-23 定论）

`E:/dev/OrzMC` 显示 `M plugin` 时先分辨两种情况，别急着「对齐回记录指针」：

| 现象 | 含义 | 处置 |
|:--|:--|:--|
| 本地 plugin 在 **`develop`** 分支，gitlink 记的是 plugin **`main`** 的 SHA | 正常开发态：开发线比发布线新，主仓指针本就该指向 main | **留着**，等 plugin 自己的 develop→main 里程碑再 bump 指针 |
| 本地 plugin 有 **未推送提交**或工作区脏 | 真正的未同步工作 | 先推 fork / 提 PR，再 bump |

判定命令：`git -C plugin rev-parse --abbrev-ref HEAD` + `git -C plugin branch -r --contains HEAD`（若 HEAD 在 `origin/develop` 上，说明提交已进仓，只是没进 main）。

**老板 2026-11-23 决策**：保持 `develop` 检出，不做 `--detach` 对齐 —— 对齐会让 monorepo 构建悄悄用旧插件版本，反而更难查。

## 8. 判断「本地 fork 还需要维护吗」（合流 / 弃维护判定）

老板问「上游是不是已经包含我们的改动了，还要不要留着这份代码」时，按下面顺序取证，**结论必须分「代码」与「数据」两层下**，不要只数 commit 数。

1. **先拉全上游**：`git fetch upstream --prune`；`git log --oneline upstream/main -5` 与本地 HEAD 并排看。
2. **patch-id 对齐（只是初筛，不能定论）**：`git cherry -v upstream/main HEAD`。前缀 `-` = 上游有内容等价的补丁；但 **`+` 只说明「patch-id 不同」，不等于上游没这个修复** —— 上游把我们的修复按自己的写法重写（抽成 `publishXxx()`、换 `Level.WARNING`、字段归一）时，我们那批 commit 会**全部显示 `+`**，而逐文件 diff 却是空的。所以 `+` 只能用来挑出「值得细看的文件」，最终结论一律由第 4 步的文件级 diff 给出；反过来也一样，别用「我的 PR 全 CLOSED」推「修复没进去」（上游常用自己的实现顶掉重复 PR）。
3. **双向列提交**：`git log --oneline upstream/main..HEAD`（我们的独有）与 `HEAD..upstream/main`（我们落后的）。落后的部分别当成「我们的改动」去核对。
4. **逐文件核残留**：`git diff --name-only upstream/main HEAD` 拿到文件名后，对每个 `git diff upstream/main HEAD -- <file>` 读完再判。**文件出现在 diff 里 ≠ 有实质差异**——常见是上游写法更优（把内联发事件抽成 `publishXxx()`、把 `printStackTrace()` 换成 `Level.WARNING`、字段归一化），这种要判「上游更优」而不是「保留本地」。说「上游更优 / 等价」时给出具体机制，不要只写「差不多」。
5. **追自己提过的 issue/PR**：`gh issue list -R <up> --state all --limit 50`、`gh pr list -R <up> --state all`、`gh pr view <n> --json state,mergeable,updatedAt`。⚠️ 必须带 `--state all`（默认只列 open，已合并的会被当成不存在）。自己那批 PR 显示 `CLOSED` **不等于被拒**——常见形态是上游用自己的实现顶掉了重复 PR，要去 main 的提交里找同一个修复。
6. **看上游发版没有**：`gh release list -R <up> -L 5`。`main` 修好但没打 tag 时，把两条落地路径摆给老板拍板：等 tag 下 Release jar（推荐，可分辨版本）／从 `upstream/main` 本地构建（代价：`<version>` 仍是旧值，与官方同版本号但内容不同，日后无法从文件名分辨）。

**分界线：代码 vs 数据。** 判完通常是「代码改动全被吸收，剩下的是本站策略」。以下属于**数据/配置**，不是保留 fork 的理由——它们活在实例目录 `InstanceData/<uuid>/plugins/<Plugin>/` 里，换 jar 不会覆盖：

- 经济调参（如 EzShops `shop/<mode>/**` 的 `sell:` 数值）、`config.yml` 的 `game-mode` / `storage.type`
- 语言包等「上游已收录但本地仍是旧副本」的文件

结论固定为：**停止维护代码 fork，改为跟上游 release；本站策略继续在实例数据目录里维护。**

🔴 **落地时最容易毁数据的一步**：升级只换 jar，**不要照抄「全新安装」流程里的 `rm -rf plugins/<Plugin>`**——插件只在 mode 目录不存在时才用 jar 内默认值，留着数据目录就安全，删掉则经济调参、语言包一起没了。上游若新增了语言键，正确动作是 `diff` 数据目录副本 vs jar 内新版、把新键补进数据目录，而不是整份覆盖（覆盖会丢本地文案）。

## 9.0 先问「这是不是上游自己已经发了的修复」

决定要提上游 issue/PR 前，先排除「上游作者自己已发 hotfix，只是改了个版本后缀」：

1. **对 sha256，不对文件名**：部署 jar `sha256sum` vs 上游同版本资产；逐字节一致 = 官方发布，**我们什么都没有改**，不要把它写进「本地修补」清单（`-fix` / `-lightfix` 后缀本身不是证据，作者自己也会用 `-fix`）。
2. **看改动落在哪**：`unzip` 两个相邻 release 到两目录 `diff -rq a b` 锁定变化文件，再 `javap -c -p <cls>` 或 `strings` 抽字符串常量做 diff —— 能精确说「删了 3 条 debug 日志、逻辑零改动、没碰数据格式」，比读 changelog 可靠。
3. **判「上游已修」的其余两路**：上游仓库 releases 列表**最新版本是否就是那个后缀版**，加上 `commits?since=<上一版日期>` 看有没有后续代码提交（两者都空 = 上游已收尾）。
4. 结论口径：已是上游最新修复版 → 无需提 issue/PR，只把版本巡检的 `CHANNEL`/映射登记上，然后回答「已是最新，✅」。上下游多是用自有实现或改名发版顶掉同类 PR（见 §8 第 5 步）。

### 9.0.1 「我们这个 fork 到底比上游多改了什么」对外回答模板

- **基线必须是上游发行 tag 的 SHA**（`git diff <tag-sha>..HEAD --stat -- src`），不是 `upstream/main`——fork 里常没有 upstream remote，工作树 `orig` 也早于我们；`a8cbe35` 这种 release commit 加 tag 号才对得上「上游 v3.0.1」。
- 逐文件读完 diff，每个改动翻译成**玩家可见现象**（丢物品 / 污染刷屏 / 卡服）而不是「改了某某方法」；`build.gradle` 的 toolchain 升级单列一行，别混进 bug 修复计数。
- 顺手查我们自己提过的 PR：`gh pr list -R <up> --state all`、`gh pr view <n> --json state,createdAt,mergeable,comments`、`gh api repos/<up>/issues/<n>/comments --jq 'length'`。**PR 开着但 0 评论 + 子仓库 `pushed_at` 停在几个月前 = 上游停摆**，回答直接写「修复未合入，上游不活跃，继续用 fork」并建议只 ping 一次，别写「等上游合并」。
- 同题多个 PR（一个被 close、一个 open）要说明「哪个是有效 PR」，否则老板会以为我们提了两次。

## 9. 「已发布的最新版」到底含不含我们的修复 —— 静态核验三查

`main` 修好 ≠ 发布版修好。老板问「最新发布版能不能直接用」时，**必须下载官方产物核对，不能拿 `main` 的源码状态回答**。

```bash
gh release list -R <up> -L 4                 # 发版日与 tag
export https_proxy=http://127.0.0.1:7897     # 本机走 Clash
gh release download v<ver> -R <up> -p "*.jar" --clobber -D /tmp/<x>
```

三查（`zipfile` 直接读 jar，不解压）：

1. **修复的方法名在不在 class 里**：`b"publishSaleEvent" in zipfile.ZipFile(j).read("a/b/Foo.class")`。编译后字符串常量仍在，够判「这段重构是否进包」。
2. **资源文件行数 + 键集合差**：`len(txt.splitlines())` 与上游 `main` 版对比；缺多少行 / 缺哪个键段（如 `setup-shops`）= 这一版还是旧语言包。
3. **重复键计数**：按缩进维护路径栈算 full key，`full in seen` 才算重复。**不能整文件正则计同名 key** —— 不同父路径下的同名叶子（`shop.common` vs `menu.common`）是合法的，那样数会把正常结构判成 bug。

同时确认**发布渠道一致性**（GitHub Release / Modrinth `api.modrinth.com/v2/project/<slug>/version` / Hangar `api/v1/projects/<Name>/versions`）——三处通常是同一个版本，有一处更新就得说清差异。

结论口径：

- 发布版**不含**修复 → 明说「现在装官方版 = 把我们修掉的 bug 装回去」，再给两条路：等上游下一次 tag（可分辨版本，推荐）／从 `upstream/main` 自建（同版本号不同内容，日后无法从文件名区分，需在文件名或 MANIFEST 里加 `-main` 标记）。
- 发布版**已含**修复 → 只换 jar，数据层照第 8 节分界线处理。
- 无论哪条，**真机冒烟要先问老板要不要现在做**（换 jar 需 `stop → open`，测试服约 1~2 分钟停机）；静态核验只能证明「代码在里面」，不能证明「跑起来没问题」。

## 9.1 换官版前的「零迁移」取证与 Folia 冒烟

- **双 jar 资源逐字节对比**（确认配置/数据零迁移）：`zipfile` 读新旧两个 jar 的 `config.yml`/`shop.yml`/`messages/*`/`shop/**`，**先 `.replace("\r","")` 归一化再比**——两边 CRLF/LF 不同会让 `config.yml` 报 DIFF，看着像改了结构其实一模一样。结论写「资源文件归一化后逐字节相同 → 配置数据零迁移，仅新增 `<new>.yml>`」。
- **新文件的生成时机**：`sellwands.yml` 这类「默认配置」首启生成，而 `sellwand-usage.yml` 这类「运行时记录」只有真用过功能才出现——首启后没看到它**不是故障**，别当线索追。
- **Folia 必须真机起一遍**：`plugin.yml` 写 `folia-supported: true` 不代表每个代码路径都在 Folia 上安全。典型崩法：上游修复里图省事调 `plugin.getServer().getScheduler().runTask(...)`，Folia 的 `CraftScheduler` 直接抛 `UnsupportedOperationException` → `Failed to enable EzShops component` → **整插件被禁**（Paper 上完全正常，静态核验/单测都看不出来）。看堆栈里有没有 `CraftScheduler.handle` 就能下手：\n  - 临时规避：找那行调用所在功能的 config 开关（如 `teams-integration.enabled: false`）关掉，走 early return 避开调度器调用；\n  - 根治：提 issue（见 §4），等官方把调度换成 `SchedulerAdapter`/`getGlobalRegionScheduler()`。\n  - 上游发布修复版后，**把 workaround 改回 true 再重启验证一次**——否则「修好了」只是猜的。Folia 侧日志线程名变成 `Folia Region Scheduler Thread #0` 才证明真的走了区域调度。

## 10. 退役落地：删 fork、摘子模块、清现场

代码全被上游吸收、决定跟官方 Release 之后，**清理是独立的一步，别只换 jar**：

1. **fork/子模块在被别的仓库引用时不能直接消失**——`OrzMC/tools/<Plugin>` 是 monorepo 的 gitlink，fork 一删 `git submodule update` 就失败，`verify`（CI 硬校验 `.gitmodules` 每个子模块都在 `AGENTS.md` §4 登记表里）也红。摘除走 PR，一次改三处：
   - `.gitmodules` 删掉该 `[submodule ...]` 块；
   - `git add .gitmodules` **先暂存**，再 `git rm --cached tools/<Plugin>`——顺序反了报 `please stage your changes to .gitmodules or stash them to proceed`；
   - `AGENTS.md` 登记表删对应行；
   - 本地 `rm -rf tools/<Plugin> .git/modules/tools/<Plugin>`（`.git/modules` 那份常被漏，删完再 `ls` 验一次）。
2. **fork 仓库本身**：`gh repo delete` 需要 `delete_repo` scope，普通 token 会 `HTTP 403: Must have admin rights` → 退一步 `gh repo archive <owner>/<repo> --yes`（只需 admin），告知用户「已归档；要真删得 `gh auth refresh -h github.com -s delete_repo` 后我再执行」。
3. **别漏掉引用该 fork 的其它子模块**：`grep -rIl "<owner>/<repo>" E:/dev --exclude-dir=.git` 扫全部本地仓——常见是组织主页 `profile`（`OrzMC/.github`）的插件表链接。改它要：子模块自己的 PR → 然后在 monorepo 再提一条只 `git add profile` 的指针 bump PR，否则主仓 `git status` 永远显示 `M profile`。
4. **历史文档不要改**：`RELEASES.md` 里的旧 SHA 记录是已发版快照，改了等于篡改历史，留着。
5. **技能文档要一起收口**：把自建/子模块构建文档标题改「已退役」并在路径行标注已移除；结论文档写清「fork 已删 / 已归档」。改的是本机真源 → 走 §11 发布流才进得去 `OrzMCAdmin` 与 monorepo 子模块。
6. **本机临时物清理**：`E:/tmp` 下的 worktree、下载的 jar 目录、备份目录、为构建下载的 Maven 一起删；`rm -rf` 报 `Device or resource busy` 是因为当前 shell cwd 在里面——`cd /` 再删。
7. **版本巡检脚本的渠道要改**：`CHANNEL["<Plugin>"]` 从 `local` 改成官方渠道并补 `releases/latest` 查询 + `FNAME_NAME` 改到现文件名，否则它继续按「本地打包」跳过比对，上游再发版也不报警（细则与验收 → `version-check-pitfalls.md`）。
8. **收尾要扫的「非仓库」面**（漏一处就留一个假活口）：`~/Downloads` 里旧版 jar、实例 `plugins/<Plugin>/` 下升级期的 `config.yml.bak-<日期>` 备份（确认现行配置已是目标值再删，删的是备份不是数据目录）、`hermes/skill-repo` 之类的陈旧技能克隆。**`plugins/<Plugin>/` 里的 `config.yml`/`messages`/`shop/` 是运行数据，保留不动**；`sellwand-usage.yml` 这类运行时文件首次用时才生成，首启后没有不是残留。扫描结论要按「已清 / 有意保留（历史快照·存档文档·运行数据）/ 待授权」三档给。

## 12. 上游不活跃时的路线选择（催 PR / 要维护权 / fork 自发布）

老板问「上游都不动了，能不能提 PR 或申请当维护者、要不要我们发布 fork」时，给一张**每插件一行**的路线表（活跃度证据 / 我方 PR 状态 / 上游反应 / 建议路线），不要泛泛回「可以提 PR 试试」。三个判据各管一件事，混用会判错：

1. **上游会不会合外部补丁** —— 看**最近一次合并外部 PR 的日期**（`gh api repos/<up>/pulls?state=closed` 里 `merged_at` 非空的那条），不是看 `pushed_at`；`pushed_at` 很新常常只是作者自己提交 + 依赖升级 bot。
2. **owner 本人在不在** —— `gh api users/<owner>` 与他在其它仓的 `pushed_at`。owner 活跃但本仓多年零外部合并 = 只维护自己的功能、不吃社区补丁，催 PR 意义不大。
3. **我方 PR 被分诊过没有** —— `comments == 0` 的 open/closed PR 是**没被看过**，不是被否；被无评论关闭还要再核两路（上游是否用自己的提交实现了同一修复 → 取 `upstream/main` 源码逐段对读，见 §8 第 4 步、§9.0）。**PR 被关 ≠ 修复没进上游；PR 开着 ≠ 上游已修。**

三条路线，按上游形态选：

| 路线 | 成立条件 | 动作 |
|:--|:--|:--|
| 继续催上游 PR | 近一年有合并外部 PR 的记录 | 在现有 PR 下 ping **一次**（写清已投产多久、零回归、愿长期跟新 MC 版本），别反复开新 PR；同时可在同一线程里问 collaborator 或 repo transfer |
| 要维护权 | 只在上游**主动表态愿意**后成立 | GitHub 没有「申请成为维护者」的表单、也没有仲裁流程：只有 owner 在仓库 Settings 加 collaborator 或 transfer repo。所以只说「请加我为 collaborator / 转移仓库」，**不能向老板承诺「我们去申请」** |
| fork 自行发布 | 多年不合并外部 PR / 仓库已弃用 | fork 整理到 `OrzMC/<name>`，版本号跃到明显不同的号（如 `3.4.0`），README 标 fork + 上游链接 + 差异清单，发 GitHub Release，再建 Modrinth/Hangar 项目 |

fork 自发布前核四件事：

- **许可证**：MIT / Apache-2.0 可 fork 发布（保留 LICENSE，Apache 另需 NOTICE 与「已修改」声明）；AGPL 必须同时开源修改版并给源码链接。
- **slug 能不能注册**：`GET https://api.modrinth.com/v2/project/<slug>` 返回 404 = 可注册；返回 200 时再看 `/project/<slug>/members` —— 同名项目常是社区旧 fork，别当成上游官页。Hangar 用两段式 `/api/v1/projects/<owner>/<slug>`。
- **分发渠道绑定原 owner 账号**：SpigotMC 资源页 / Hangar 项目 / Modrinth 项目都不能随 fork 过户。结论写成一句：**想让修复进原渠道就只能合上游；拿不到维护权就别指望原渠道，fork 自发布走新项目页。**
- **差异与迁移**：README 写清与上游的差异（修了哪些）、升级是否动数据；旧上游页的用户要能一眼看出该用哪个。

对外动作（PR 评论、私信 owner、新建发布页）**先把文案给老板过目再发**。

### 12.1 fork 自发布的落地顺序（先推后打 tag）

选「fork 自发布」之后按这个顺序走，踩过的坑都在步骤里：

1. **先对齐远端再动手**：`git fetch origin && git rebase origin/<default>` 之后再 bump 版本 + 构建 + 打 tag。本地 fork 的默认分支常落后于 `origin`，先 commit 再 push 会被拒；被拒后 rebase 会让**已打的 tag 落在旧提交上**，于是 release jar / tag / 源码三者分叉（汇报时还得解释一遍）。
2. **版本号改全**：`build.gradle.kts`、`pom.xml`、`src/main/resources/plugin.yml` 一起改；构建后 `unzip -p build/libs/*.jar plugin.yml | grep -i version` 回读确认（只看源文件不算验过）。
3. **tag 只在 push 成功之后打，且绝不 force-push tag**：重打 tag 属破坏性推送（审批门 + 已拉过的下游会拿到不一致历史）。一旦已经分叉，直接发下一个版本号比修 tag 干净——并且要在汇报里明说「release jar 对应 tag，master 多了一笔依赖 bump」别假装一致。
4. **Release 的正文字典走文件**：`gh release create vX.Y.Z build/libs/X-Y.Z.jar --notes-file <notes.md>`。`--notes-file` 必须给**原生 gh 看得懂的路径**（`C:/...` 或 `$LOCALAPPDATA/...`），给 MSYS 的 `/c/...` 会报 `The system cannot find the path specified`；正文含反引号一律用文件，不用 `--body`（见 §6）。
5. **发完回读三样才算完**：`gh release view vX.Y.Z --json tagName,assets`（资产名+字节数）、`gh pr view <n> --json state,mergeable`（上游 PR 状态）、`git diff vX.Y.Z master --stat`（tag 与 master 有没有漂）。
6. **渠道页缺 token 就如实写「未发布」**：本机没有 HANGAR/MODRINTH token 时（`env | grep -iE 'hangar|modrinth'`、`gh api orgs/<org>/actions/secrets` 查），脚本侧把 `hangarPublish` 之类的插件块先配好，交付口径写「提供 token 或人工建页后 `./gradlew hangarPublish`」，**不要写成已发布到 Modrinth/Hangar**。GitHub API 的读一律走 `gh`（认证在 gh 里）；裸 `urllib` 调 `api.github.com` 未认证会 401。
## 11. 技能改动的发布流

改完本机技能真源后走 `orzmc_publish.sh --merge` 发布（前置：两个克隆都在 main；会把技能 PR 合并 + 打 tag + bump 主仓指针），细节与失败恢复看 `skill-publish-flow.md`。发布后两个克隆各 `git pull --ff-only` 再回读 `version:` 与 `.agents/skills/orzmc` 的 gitlink。

## 13. 台账（开过的 PR / issue 去哪查）

每一次对外动作（PR、issue 追评、发布 fork、建 Modrinth/Hangar 页）当天就记进 `upstream-tracking.md`：项目 / 上游 / 我们的动作 / 当前状态与链接 / 下一步与复查日。**季度复查**（下一次写在文档头）；连续两个季度无回复 → 判「上游已弃」，转 fork 自维护。文档里也记了渠道权限与 token 现状（哪些步骤被 token 卡住），免得下一轮又从头查一遍。
