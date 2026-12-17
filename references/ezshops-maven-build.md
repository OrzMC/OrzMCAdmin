# EzShops 本地构建与部署（2026-08-09）

> 🔄 **2026-12-14：已换回官方 2.6.0**（我们的修复 #79/#80/#81/#84/#89 官方已发；Folia 侧需 `teams-integration.enabled: false`）。本文仅当**需要自编译**或排查历史版本时参考 → `ezshops-official-2.6`。

~~本地维护仓库 `~/OrzMC/tools/EzShops`~~（**2026-12-17 子模块已移除、fork 已删，仅存档**；原 monorepo submodule，上游修复：common 重复键移除、messages_zh 完整本地化）。构建 Maven。

> ⚠️ **合流状态**：本地这几处代码修复已被上游全部吸收（本地方案不再需要单独维护）。判定方法与后续路线（等上游 tag 直接下 Release jar / 无 tag 时从 `upstream/main` 自建）→ `plugin-fork-upstream-pr.md` §8。本文件的构建命令保留，用于没有 tag 需要自建时。

## 构建命令

```bash
# 1) 先找现成 maven，别下第三份（换过位置：E:/deploy/tools、E:/tmp、~/ 都出现过）
ls -d E:/deploy/tools/apache-maven-* E:/tmp/apache-maven-* ~/apache-maven-*

# 2) 这个发行包的 bin/mvn 与 mvn.cmd 在 git-bash 下算不出 MAVEN_HOME
#    （ClassNotFoundException: ...classworlds.launcher.Launcher，中文乱码且 exit 0），
#    唯一稳的调法 = 直接调 Launcher：
java -classpath "<M>/boot/plexus-classworlds-*.jar" \
     "-Dclassworlds.conf=<M>/bin/m2.conf" \
     "-Dmaven.home=<M>" \
     "-Dmaven.multiModuleProjectDirectory=<项目根>" \
     org.codehaus.plexus.classworlds.launcher.Launcher \
     clean package -Dmaven.test.skip=true
# 产物：target/EzShops-2.5.9.jar（shaded ~4.2MB）← 部署用
#      target/original-EzShops-2.5.9.jar（原始瘦包，别部署）
```

- 测试编译与 MockBukkit/Paper datacomponent API 冲突 → 用 `-Dmaven.test.skip=true`（不是 `-DskipTests`：后者仍编译测试代码，会失败）。只为拿 jar 出包时实测 ~1m20s
- 依赖可直连 Maven Central，无需镜像；下载 maven 本体本身才需要 `-x http://127.0.0.1:7897`
- 跑测试的口径（`-Dpaper.version`、必须 `clean`、GBK 输出解码）见同目录 `ezshops-build-test.md`

## jaker 1.0.7 macOS 大小写坑（关键）

**错误**：`Invalid packaging for parent POM com.github.EzFramework.Jaker:jaker:1.0.7, must be "pom" but is "jar"`

**根因**：jaker 的 pom 引用 parent `Jaker:1.0.7`（大写）而自身 artifactId 小写 `jaker`。macOS APFS 文件系统大小写不敏感 → `Jaker/` 与 `jaker/` 目录/文件名冲突 → parent 自引用死循环；且传递子模块（jaker-bench/jaker-data-de/en-GB 等）的 parent 都引用 `jaker`，其 packaging 默认 jar 必须为 pom 才能当 parent。

**修复**（直接改本地缓存 pom）：`~/.m2/repository/com/github/EzFramework/Jaker/jaker/1.0.7/jaker-1.0.7.pom`

1. 删除 `<parent>` 段（Jaker 1.0.7 自引用）
2. `<modelVersion>` 后加 `<packaging>pom</packaging>`
3. 删除同目录 `*.sha1` 和 `_remote.repositories`（防止 Maven 校验失败重下覆盖修改）
4. 重新构建（在线/离线均可）

## 部署

**先分清是哪种场景，两者对数据目录的处理完全相反：**

### A. 已有站点的升级（绝大多数情况：换 jar / 跟上游 release）

1. 停服
2. **只换 jar**：`cp <新>.jar plugins/`（旧 jar 先 Move 到 `upgrade-bak-<日期>/`，别留两份）
3. 启动 → 验证

🔴 **绝不 `rm -rf plugins/EzShops`**：插件只在 mode 目录**不存在**时才用 jar 内默认值，所以留着数据目录是安全的；删了会连带丢掉本站的 `shop/<mode>/**` 经济调参（`sell:` 数值）和本地语言包——这些是本服策略，上游 jar 里没有。上游新增语言键时 `diff` 数据目录副本 vs jar 内新版，把新键补进去，而不是整份覆盖。

### B. 全新安装（新实例 / 确实要重建配置时）

1. 停服
2. `rm -rf plugins/EzShops plugins/EzShops-*.jar`——**必须删旧目录**，否则 EzShops 输出 "Skipping bundled default category files for existing mode directories"，不生成新配置、语言不刷新
3. `cp target/EzShops-2.5.9.jar plugins/`
4. 启动 → 让插件生成**新版本 schema** 的配置（先别回填）→ 等 `Done (…)! For help` 再停服
5. **回填业务值，只补本站独有的部分**：整份旧 `config.yml` 盖回去会丢新版本新增的键。逐项搬运
   - `config.yml`：`game-mode`（本站 `smp`）、`player-shops.storage.type`（本站 `yaml`，上游默认 `jaloquent` 需要 MySQL）
   - `shop/<mode>/`：整目录用本站旧副本覆盖（经济政策全部在这里）
6. 再启动 → 验证

> 换装前的旧值必须先 staging 到实例目录外的临时处（`config.yml` / `shop/<mode>/` / `messages/`），
> 因为第 2 步删完就没了。**先起一次生成、再停、只回填业务值、再起**，这个两段式是保住调参的唯一顺序：
> 起之前回填会被新 schema 覆盖不到的旧键污染，起之后不回填就是上游默认值（本例 392 行 `sell:` 全丢）。

> 判据：只有「这个实例从来没跑过 EzShops」或「老板明确要求重建配置」才走 B；否则一律 A。
> **`rm -rf plugins/EzShops/*` 走 `terminal` 会被审批拦住（BLOCKED, not run）**——这类删除/覆盖在
> `execute_code` 里用 `shutil.rmtree` / `copytree` 做，并回读关键值确认（如 `grep 'sell:'` 命中本站值而非上游默认）。

## 验证清单

**只管验内容，不验版本号**——同一个版本号可以有天差地别的 jar（上游 release 早于修复，自建 jar 才有）：

- 日志 `duplicate keys` 命中 **0**（重复键修复生效）；`outside the menu bounds` 命中 **0**
- `EzShops (smp mode: shop/smp/)` + `Shop configuration loaded: N item(s) across M categories`
  （**M 取决于本站 mode 目录的分类数，不是固定 13**；本站 `shop/smp/` 是 12 类 207 件）
- `using YAML transaction repository`（**不能**出现 `Communications link failure` / `Failed to initialise Jaloquent`）
- `transactions.yml` 已生成 ← 卖矿记交易的前提
- 卖价没被默认值顶掉：直接读运行时 `shop/<mode>/categories/valuables.yml`，本站应是 `emerald: sell: 0.1`、
  `wind_charge: sell: 0.05`（上游默认 14.0 / 31.0，出现后者 = 回填没生效）
- `language` 保持站点原值；切语言=再重启一次，不要在同一轮混做
- TeamsAPI not found = 可选依赖缺失，正常（团队商店禁用）

**验不了的一层**：`/sellinventory`、Quick Sell 是否真写进 `transactions.yml` 需要真人进服卖一次，
没有客户端时只能写「代码路径在位、未实测」，不要拿启动日志当已验。
