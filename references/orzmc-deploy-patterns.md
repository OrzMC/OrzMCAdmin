# OrzMC 可移植架构模式

> 2026-12-19 从独立技能 `devops/orzmc-deploy-patterns` 合并入 orzmc。

## When to Use
- 把多 profile 的 docker compose 编排合并成单 profile + 可插拔组件（边缘层/服务开关）。
- 需要"不 git clone 直接部署"的分发设计（Release tarball + 一键安装脚本）。
- 把新 Release 升到既有运行树、用真探（协议级探测）验收、跑备份/恢复演练。
- 运行树带着本机补丁、需要上游化回仓库（开分支→PR→CI→squash 合并→同步回树）；或要判定「现在的部署是不是最新版」。
- 把某个服务（如 OrzMusic）搬到新主机，需要证明「对面真在服务」、把曲库/数据搬过去、验收后再下线旧机。

本技能沉淀 OrzMCDeploy 仓库验证过的两套可复用设计，可移植到其他容器化部署项目。
仓库路径 `C:\Users\WangA\OrzMCDeploy`（文档/ADR 见 docs/architecture.md、AGENTS.md）。

## 模式 1：单 profile + 可插拔组件（ADR-017）

**问题**：多 profile（prod/local/lan）导致入口脚本多、理解成本高、加一种边缘层要动七八处。
**关键洞察**：多 profile 之间往往只有"边缘层"（如何对外暴露）不同，其余服务完全一样。
把边缘层从 profile 剥离成独立可插拔 override 文件，profile 降级为"单运行集 + 开关"。

**实现**：
- 核心服务（web/daemon）不带 `profiles:` 标签 → 常驻。
- 可选服务（easybot/mariadb/status）带 `profiles: ["<name>"]` 标签 → 由 ENABLE_* 决定。
- 边缘层用独立 override 文件 `compose.edge.<name>.yaml`，由 EDGE 变量决定追加哪个。
- `compose_cmd()` 按 EDGE 追加 `-f`，按 ENABLE_* 追加 `--profile`：
  ```bash
  normalize_edge() { case "${EDGE:-$COMPOSE_PROFILE:-cloudflare}" in prod) echo cloudflare;; *) echo "$EDGE";; esac; }
  enabled_profiles() {  # 读 .env，ENABLE_X 缺省 true，逐个独立 if（避免 set -e 下最后的 [ false ] 返回非零）
      [ "$(read_env_value ENABLE_EASYBOT)" != false ] && printf 'easybot\n'
      [ "$(read_env_value ENABLE_MARIADB)" != false ] && printf 'mariadb\n'
      [ "$(read_env_value ENABLE_STATUS)" != false ] && printf 'status\n'
  }
  ```
- 必需变量动态化：`required_env_list()` 按 EDGE + ENABLE_* 组装（替代多套 REQUIRED_ENV_VARS_*）。
- 旧入口脚本保留为兼容转发（`-p prod` → `EDGE=cloudflare` 自动映射），不破坏现有部署。
- 新增一种边缘层只需：新建 `compose.edge.<name>.yaml` + `normalize_edge` 加一行 +
  `edge_override_file` 加一行 + 必要 env 进 `required_env_list`。

**坑**：
- compose 可选服务被禁用后，其他服务 `depends_on` 它会报错 → 让被依赖方只依赖核心服务。
- `enabled_profiles` 里别用 `[ "$x" = true ] && printf` 当最后一个命令——`set -e` 下
  `[ false ]` 返回非零会中止函数，要用独立 if。
- Windows `core.filemode=false` 下新建脚本的 Unix 可执行位不被 git 记录，须
  `git update-index --chmod=+x <file>`，否则 CI 跑 `./script` 报 Permission denied(126)。
- 分发/装出的脚本若被 `source` 复用（库文件），入口段必须用
  `if [ "${BASH_SOURCE[0]}" = "$0" ]; then …; fi` 守卫，自身目录用
  `$(dirname "${BASH_SOURCE[0]}")`——否则被 source 时会执行入口、并把调用方参数吃掉。
- 子命令分发里 `shift` 之后再取位置参数会错位：`local cmd=$1; [ $# -gt 0 ] && shift` 之后，
  子命令自己的第一个参数在 `$1`，读 `$2` 会静默拿到空值（典型症状：`--force` 之类的开关不生效）。

## 模式 2：免克隆分发（ADR-018）

**问题**：部署必须先 `git clone`；生产机/内网/无 git 环境想要免克隆。

**关键洞察**：仓库若只承载"运行时"（无数据/密钥，运行时与数据分离），天然可打包分发。

**实现**：
- CI 打 tag（`v*`）时用 `tar --exclude=...` 打包运行时（排除 .git/.github/tests/数据/密钥），
  生成 `<name>-<ver>.tar.gz` + `.sha256`，上传为 GitHub Release 资产。
- `install.sh`：解析最新 release（GitHub API `releases/latest`）或 `-v` 指定 → 下载 tarball
  + sha256 → 校验（sha256sum/openssl）→ 解压到安装目录 → 之后照常 `orzmc.sh`。
- 幂等（可重复跑）；运行时/数据分离保证不触碰 `$DATA_ROOT`。

**坑**：
- workflow 的 `on.push` 只列 `branches: [main]` 时，**tag 推送不触发 workflow**，package job
  的 `if:` 根本不会评估。必须加 `tags: ['v*']`。
- tar 打包保留可执行位；解压后再 `chmod +x` 保险。
- git-bash 下 curl 下载到 `/c/...` 路径可能 write error(23)，用相对路径或 python 下载更稳。

## 模式 3：实例数据统一由面板管理，不设独立实例目录（ADR-019）

**问题**：曾为 MCSManager 实例另设 `${DATA_ROOT}/instances/` 自挂载卷 + 设
`MCSM_DOCKER_WORKSPACE_PATH` 指过去，想让面板文件管理器读到宿主实例文件（ADR-007）。
实际部署里实例由面板创建，`cwd` 默认落 `data/InstanceData/<uuid>/`，`instances/` 只是
init 建的空壳，还造成「实例数据在哪」的困惑，且在 Windows 下该卷 target 含驱动器冒号
触发 Compose `too many colons`。

**关键洞察**：MCSManager 面板自身已把实例数据（`cwd`）写到 daemon 的
`data/InstanceData/<uuid>/`，经 `daemon/data` 的 bind 挂载天然落到宿主
`$DATA_ROOT/mcsmanager/daemon/data/InstanceData/`。**无需再自挂载一份 `instances/`**。

**实现**：
- daemon 只挂 `daemon/data` 与 `daemon/logs`，不设 `instances/` 自挂载、不设
  `MCSM_DOCKER_WORKSPACE_PATH`。
- `ensure_data_dirs` 不再建 `instances/papermc-*`。
- 备份无需改：`backup.sh` 本就整包打包 `$DATA_ROOT`，`InstanceData/` 已覆盖。
- 面板实例的 `cwd` 默认 `data/InstanceData/<uuid>/`；升级路径 = `stop` → `up` 重建 daemon
  → 删 `$DATA_ROOT/instances`。

**坑**：
- 别把「面板实例数据」和「手动放的测试服目录」（如 `$DATA_ROOT/测试服配置/`）混淆——
  后者不在任何模板/备份结构内，纯手工数据，删除无残留。
- Windows 下移除 instances 自挂载后，`too many colons` 诱因消失；daemon 仍走 `docker run`
  仅为了三平台一致（ADR-016），不要误以为又需要 compose 管理它。

## 模式 3.5：「谁能改版本」必须单一归属 —— 面板管 jar，启动脚本管选版本

**问题**：部署仓库与面板**都能**决定「跑哪个 jar」时，两边会互相打回：部署侧锁版本 → 面板手动换的
jar 被判成漂移；部署侧再 `up` 又按锁下回旧版。插件同理（部署下载 + 面板上传 = 同一目录两个版本并存）。

**规则**：一样东西只能有一个 owner。部署侧负责「该在的东西在不在 + 生成配置」，**不下载、不锁版本**；
jar 与插件的落地、换版本全交给面板（文件管理上传）。缺件时只 warn（指向「去面板传」），不做自愈下载。

**让换版本不用改启动命令 —— 把选版逻辑放进实例目录的脚本文件**：

```sh
# InstanceData/<uuid>/start.sh ｜ 面板启动命令固定写: sh /server/start.sh
J=$(ls -1 paper-*.jar 2>/dev/null | sort -V | tail -1)
exec java -Xms… -jar "${J:-paper.jar}" nogui
```

三个实例（paper / folia / velocity）共用这一形态，于是「更新 = 面板传官方版本化 jar → 重启实例」，
旧 jar 留着即回滚，想锁版本就只留一个 jar。部署侧 `up` 可幂等补这个 `start.sh`（**已存在绝不覆盖**，
否则会抹掉面板侧的手工改动）。

**为什么必须落成文件（本类环境的硬约束）**：MCSM 的启动命令**按空格硬切、不经 shell、不解析引号**，
`sh -c '… $(ls velocity-*.jar) …'` 会被拆成 `Entrypoint: sh` + 逗号串参数，容器停在 `Created` 起不来。
entrypoint 只能看到 `sh` + `/server/start.sh` 两个 token 时才安全。同理：任何需要变量/通配/管道的启动逻辑，
一律写进脚本文件，启动命令只调用它。

**验收方式**：放一个更高版本的假 jar（复制真 jar 改名）→ 面板 stop/open → 容器内 `ps -o args= -C java`
确认 `-jar <新名>`；移走再重启确认回到旧版。全程不改启动命令。
⚠️ 面板 API 改配置前先 `os.environ.pop("HTTP_PROXY"/"HTTPS_PROXY")`，系统代理会劫持 `127.0.0.1` 的面板调用。

## 模式 4：Release 升到运行树（原地覆盖，永不手改）

**改脚本的落地路径**：运行树（如 `E:/deploy/orzmc`）是 Release 解包出来的产物，**下一次
`install.sh` 会整目录覆盖**。所以修 bug/加逻辑一律改**仓库真源**（deploy 是独立子仓，先在该仓
开分支 → PR → 合 main），再用 `cp` 同步到运行树验证；只在运行树改的那一份会在下次发版蒸发。

完整闭环（每一步都有踩过的坑，别跳）：

1. `cp` 运行树 → 克隆，`bash -n` 过一遍再动手。
2. 本地先跑一次受影响的子命令（如 `./orzmc.sh -d <DATA_ROOT> doctor`），把「改前症状/计数」记下来当基验基线 —— 本类脚本的 bug 多是静默失败，没有改前输出就无法证明改好了。
3. `git checkout -b fix/<topic> origin/main`；提交用 **`git commit -F <消息文件>`**（`-m` 里带反引号会被 shell 当命令替换，消息被截断/污染）。
4. `gh pr create --body-file "C:/Users/.../pr.md"` —— **必须原生 `C:/` 路径**，MSYS 的 `/c/...` 不被 gh 识别（报 `The system cannot find the file specified`）。
5. 等 CI 再合：`id=$(gh run list --branch <br> --limit 1 --json databaseId -q '.[0].databaseId')` → `gh run watch $id --exit-status`；新推的分支 run 可能还没创建，先带重试地取 id。再用 `gh run view $id --json conclusion,jobs` 复核每个 job 的结论（打包 job `skipped` 属正常）。
6. `gh pr merge <n> --squash --delete-branch`，`gh api repos/<o>/<r>/commits/main -q '.sha'` 确认落点。
7. **同步回运行树**：`git show main:<file> > <运行树>/<file>`（拿的是仓库里的 LF 版，天然规避行尾），再逐文件 `git show main:$f | diff - <运行树>/$f` 证明**逐字节一致** —— 两边同源才算收尾。

坑（均实测）：

- **`diff -r` 比「克隆 vs 运行树」会骗人**：克隆是 CRLF、运行树是 LF，内容完全相同也会报几十条 `Files ... differ`。判一致只能逐文件 `git show main:$f | diff -`，或 `git archive main | tar -x -C $TMPDIR/arc` 后再 `diff -r`。注意 **`git archive` 自己也会输出 CRLF**（`core.autocrlf=true` 时按工作树转换），所以解包后照样报差异——真正的一次性判定口令是 `diff -r --brief --strip-trailing-cr <archivedir> <运行树>`，输出里只剩 `.github`/`.mailmap`/`tests`（发版包不含）与真正的内容差异才叫干净。
- **shellcheck 不能直接在 Windows 克隆里跑**：CRLF 触发 `SC1017` 且输出乱码。正确姿势 `tr -d '\r' < $f > scratch/sc/$f`（`lib/*.sh` 一并复制，否则 `-x` 跟丢 `SC1091`）再 `shellcheck -x --shell=bash`。
- **改文件时 `patch` 工具会吞掉 shell 里的 `'\r'`**（变成引号里夹一个真 CR，语法被打断）：要写去 CR 的命令用八进制 `tr -d '\015'`，或改用 python 按字节重写该函数。
- **`git push --force-with-lease` 会触发审批阻塞**：改提交消息要在**首次 push 之前** `commit --amend`，已推出去的分支就别指望 amend 成功。
- **`rm -rf` / `rm -r` 在终端工具里会弹人工审批**：1 分钟内没点就返回 `BLOCKED … the user did NOT consent`，此时**不代表失败可重试**——不要重试、不要换等效写法（`find -delete`、`mv` 后删），等用户明确批准再动。删之前先把证据打给用户（`du -sh`、`ls`），让他一句话就能拍板。
- **原生程序不吃 MSYS 路径**：`git -C /c/Users/...` 直接报 `cannot change to '/c/Users/...'`（会静默生成空文件，若正重定向 `> file` 就把目标文件清零——本技能踩过：`git show main:docs/x.md > 树/docs/x.md` 因 `-C` 失败写出两个 0 字节文件）。正确做法是先 `cd <dir>`（bash 内建会翻译路径）再用相对路径，或给原生工具 `C:/Users/...` 形式。
- PR 描述要写「改前 FAIL/WARN/OK 计数 → 改后计数」的对照，而不是只说「修好了」—— CI 绿只证明语法与单测，证明不了这个后端分支在真机上生效。
- **`orzmc.sh up` 不动 MCSM 实例容器**：它只重建 compose 服务，游戏实例（`MCSM-*` / 面板托管的 `orzmc-velocity`）不受影响；但代理类配置（Geyser/Eagler）改了之后必须重启那个实例才生效——而重启只能走面板，**永不 `docker restart MCSM-*`**（一次性容器，重启即消失）。子命令之间也要靠这个区分：「compose 能重启的」先探测 `compose config --services | grep -qx <svc>`，探测不到就 warn 提示去面板，不能直接 `compose restart`（否则报 `no such service` 并把「配置已改但不生效」藏起来）。

**问题**：程序树与数据树分离后，升级要保证「只换程序、不碰数据」，且机器上不能出现第二棵树。

**实现**：`install.sh` 从 Release tarball 解到**指定目录**、幂等覆盖，运行树始终单份：

```bash
cd <运行树> && bash install.sh -d <运行树绝对路径> -v <x.y.z>
grep -m1 "^## \[<x.y.z>\]" CHANGELOG.md   # 装完立刻验落位，别只看脚本 exit 0
```

升级后按顺序验收：`site apply`（配置层，热重载不中断）→ `up`（换镜像，有短暂停机）→
`status --probe`（协议级）→ `doctor`。先改配置后换镜像，出问题能定位到是哪一步。

**坑**：
- **`install.sh` 是「解压覆盖」，不会删除新版本里已经移除的文件**。发版删了某个模板/配置
  （如版本锁 `versions.env`）后，现装树上那个旧文件仍在，还会被后续逻辑读到。装完必须按本次
  删除清单逐条核对并手工清掉：`ls <运行树>/templates/<子目录>/` + `grep -rn "<被删文件名>" <运行树>`，
  确认命中数为 0 再收工。
- **`install.sh` 不带 `-d` 会落到 `~/.local/share/<name>-deploy`**，在运行树之外凭空多一棵树
  （doctor 随后报「多棵树」）。升级既有部署必须显式 `-d`，并把误装的那棵当垃圾清掉。
- 装完只用 `grep CHANGELOG` 验版本号，不要靠 install 脚本自己的输出判断落地与否。
- **升版前先 `diff -r <旧包>/script <新包>/script` 与 `diff <旧包>/docker-compose.yml <新包>/docker-compose.yml`**：逐字节一致就是流程没变，直接沿用旧命令、不必重读脚本；不一致先读 diff 再决定要不要按新流程走。带凭据/数据的文件（`.env`、`data/*.json`）跨版本目录复制后要用 `filecmp` 断言一致再起容器——重新生成 token 会把已配好的客户端全打掉。
- **`.env` 是 CRLF 时 `site apply` 会「exit 0 但其实没执行」**：宿主侧算出来的值带 `\r`，进到 WSL 脚本后 token/上游/路由行的尾部多一个回车 → 匹配失败、变量当成不存在（症状是被报成「缺少 XX_TOKEN」或配置一字未改）。排查顺序：`file <DATA_ROOT>/.env` 看是否 CRLF → `grep -c $'\r'` 计数 >0 即命中；修正后**先备份再全文 `\r\n`→`\n`**，然后重跑 `site apply` 并逐行回读生成的配置文件。同理：**任何给 WSL/bash 读的脚本、`.env`、`*.sh` 一律 LF**；仓库副本是 CRLF 而线上是 LF 时，同一个补丁必须按各自行尾分别打，`diff` 报差异多半是行尾而非内容（先 `file` 再改）。
- **`site apply` 静默不生效时先查数据根，再查行尾**：`ORZMC_DATA_ROOT` 必须与脚本实际读的路径同一个写法（`E:/orzmc` 与 `/mnt/e/orzmc` 不是同一份），并且从运行树目录执行 `./orzmc.sh`；两者都对了才怀疑模板渲染。
- **`orzmc.sh <子命令>` 不带数据根会直接 die**：报「未指定 DATA_ROOT」时用 `./orzmc.sh -d "E:/orzmc" <子命令>`（或 `export ORZMC_DATA_ROOT=…`），不要以为脚本坏了。
- **`up` 才是「有没有配置漂移」的最终裁决，不是 `config-hash`**：`up` 输出里每个服务是 `Container xxx Running`（未重建）还是 `Recreate/Created`（真重建）。四个服务全 `Running` 就证明之前的 `config --hash` 与容器 `config-hash` 不匹配只是渲染上下文差异（`.env` 写 `DATA_ROOT=E:/orzmc` vs 创建时的 `/mnt/e/orzmc`、派生 `.env.wsl`），**不能据此断言版本漂移或必须重建**；反过来也需要 `up` 才能证明「不需要重建」，不要凭哈希推断。
- **`eagler_cfg_set` 每次 `up` 都重写 `Geyser-Velocity/config.yml`（`awk` + `mv`）**：mtime 变**不代表**语义变过。判断「配置是否真改」要比前后 `sha256`（`changed_any` 只在 sha 变时置位），或看实例日志里 Geyser 加载时刻是否晚于改动时刻。
- **删文件前先确认目录真身**：`rm -f <path>` 对不存在/指错的位置静默成功，`ls <dir> | grep -c <name>` 返回 0 也会伪装成「已删干净」。先 `ls -ld` + `readlink -f` 看它到底是哪个目录，删完再 `ls` 核对一次。

**回答「现在的部署是不是最新版」不能只比 CHANGELOG 顶行**：分四层取证 —— ① 树 vs 最新 tag（注意 main 常领先 tag 一个修复提交）② `gh api …/tarball/main` 解包后 `diff -r` 拿逐文件补丁清单，并按 `^>`/`^<` 行数判方向（树多出 = 本地未上游改动，树缺少 = 树落后）③ 容器镜像 ID 与 `compose.yaml` 的 `@sha256` pin 对比 + 容器 `Created` 与脚本 mtime 对比 ④ `config-hash` 不匹配时要先排除数据根写法/派生 env，不能直接当版本漂移。结论要分开写「版本对不对 / 是不是原样发布版 / 容器是不是当前树的产物」，并把「本地补丁会被下次 `install.sh` 冲掉」单独列为风险项 —— 完整命令与判读表 → `references/deploy-version-audit.md`。

## 模式 4.6：Windows 双引擎后端（Docker Desktop / WSL 原生 dockerd）

宿主可能同时存在两种引擎，靠 `.env` 的 `DOCKER_BACKEND=desktop|wsl`（缺省 `desktop`）切换；`wsl` 后端下
compose 经 `wsl_run()` 进 WSL 执行，`DOCKER_HOST=tcp://127.0.0.1:2375`。铁律：**Windows 侧没有 docker
可执行文件，任何非 compose 的 `docker` 调用都必须转进 WSL**（`network/run/rm/inspect/ps/exec/pull`），
否则这些路径静默失败或误判 —— 典型症状是 doctor 报「找不到 docker CLI」，并把在跑的容器报成
「平台层从未启动过」。统一走 `dkr()` 包裹（必须显式回传退出码，否则 `if dkr info …` 恒真），
doctor 的 CLI/daemon 判据要按后端分支。实现骨架与验收输出姿势 → `references/deploy-windows-engine-backend.md`。

## 模式 5：真探（协议级验收）与结果分级

`docker ps` 的 `Up` 不等于玩家/用户能连。把探测做成一个只读子命令（`status --probe`），
按真实协议打：HTTP 面板、TCP 游戏端口、每站点 TLS+HTTP（`--resolve 域:443:127.0.0.1` 绕开
DNS 与公网）、WebSocket Upgrade、实例进程数。

分级规则（决定退出码是否可用于 cron 告警）：
- 回环/本机路径是**硬指标**：失败即 FAIL、`exit 1`。
- 「经 LAN IP」只给 WARN：Windows 宿主连自己的 LAN IP 常被防火墙/路由挡，不代表局域网真进不来。
- UDP 游戏端口（RakNet 等）不探——需构造握手包，交给实例侧验收，标 `[skip]` 而不是假装通过。

**坑**：
- **别用文本过滤（管道接 grep）读探针结果**：只筛 `OK` 行或只筛某几个端口，会长期漏掉 `[WARN]` 行，把一个
  一直存在的噪音误当成新出现的回归（或反过来把真回归当没发生）。验收时先读完整输出（`… | tail -20`），
  再按需筛；发现 WARN 先查它是不是长期项（同一时刻用外部路径对照，如 DDNS 域名端口），再决定要不要动防火墙。
  WebSocket 握手成功（101）后连接不会自己关，curl 一直等到超时**以 28 退出**，于是「能连」被
  判成「上游断开」。改用 `… 2>/dev/null || true` 再兜底 `code=${code:-000}`。任何「用 curl 退出码
  做判定的同时又要读状态码」的地方都适用。
- 判定可疑时先**手工同一 curl** 复现（同样 headers、同样 `--resolve`），能 101 就说明是采集侧的问题，
  别急着改分级阈值把真故障也降级掉。
- `/` 不一定是 WebSocket 入口：面板类服务的 ws 只是终端长连接，对 `/` 发 Upgrade 会 EOF，反代记
  502 属预期。给真入口单独打标记（如路由选项 `wscheck`），只对它做 Upgrade 探测。

## 模式 6：备份/恢复演练（drill）

备份成功 ≠ 能还原。把「归档可用」做成可判定的三步核对，细节与代码骨架见
`references/deploy-backup-restore-drill.md`：还原到**数据目录之外**的演练根 → 条目数 + 关键文件 md5
（**从归档流解出**比对，不依赖解压路径）+ 路径重写核对 → 默认删现场、不符即 `exit 1`。

**在线热备份不能用 exit code 当判据**：实例在跑时打包，GNU tar 对活动文件必然打印
`file changed as we read it` 并以 **1** 退出。`set -euo pipefail` 下裸调用 `tar` 会就地中止，
其后的归档校验与 `--keep` 清理永远不执行——表现为「备份目录越积越多、每份都没验过」，
而日志只在很前面有一行 tar 警告。规则：**捕获 rc 分流**——0 走干净路径；1 只降级为 warn，
但必须由随后的全量 `tar -tzf` 校验兜底（校验不过仍 die）；>1 立即失败。归档一致性要严格就
`--stop` + 面板先停实例，代价是停机，别指望热备份给你快照级一致。验证用「小数据根 + 后台
持续写 + `--keep 1`」两分钟跑完，不必拿真实 4G 数据试。

**读备份/演练结果不要用管道包装**：`./orzmc.sh … backup | tail -40` 的 `$?` 是 `tail` 的，
失败会被读成 0（曾据此把「备份没跑完」报成成功）。要截断输出就重定向到文件再读，要退出码
就让命令单独跑、不接任何管道。

## 模式 7：服务搬新机（数据搬家 → 验收 → 旧机下线）

三条铁律，细节与 OrzMusic 实例 → `references/deploy-service-data-migration.md`，重建曲库用
`scripts/orzmusic_rebuild_library.sh`：

1. **别拿健康接口当迁移证据**。两端跑同一镜像时 `/api/health` 的 `version`/`commit` 一字不差；Clash/TUN 下
   `nslookup` 还返回 `198.18.x` 假地址。判据是 DoH 的真实 A 记录（`curl -s "https://223.5.5.5/resolve?name=…&type=A"`）
   + 业务数据量（`/api/songs?limit=1` 的 `metadata.total`：新机 0、本机 5533 就是「库没搬」）。
2. **部署目录里的 data 常常是空的**。源目录 0 字节时，本机容器卷就是唯一副本；先数文件再决定搬什么，
   并确认目标盘能装约 2 倍体积（上传一份 + 新机扫描后 CAS 再存一份）。
3. **旧机清理放在最后并设闸门**：先给用户「迁移 / 只清容器留卷 / 全清」三选项拍板，默认先迁移；
   新机数量对得上且能播之后才删，删前把 `du -sh` 与卷大小摆出来。

发送侧与密钥的硬约束（本类环境实测）：**git-bash 没有 rsync**，推送走 WSL 并把命令写成 `.sh` 再
`wsl -e bash /mnt/c/…/push.sh`（别在 `-lc "…"` 里堆引号）；私钥**在 WSL 里原生 `ssh-keygen` 生成**，
从 `/mnt/c` 拷来的私钥满足不了 600、ssh 直接拒绝，而且往 `~/.ssh` 里 `cp`/`chmod` 容易被审批拦下。
受限入站（`command="rrsync -wo …"`）远端路径写 `.`，白名单未加时 `Permission denied (publickey)`
是**预期结果，只试探一次**。

## 验证清单
- `bash -n *.sh lib/*.sh tests/*.sh` + `shellcheck -x --shell=bash` 全绿。
- `compose config` 各组合：EDGE×ENABLE 全开/全关，断言禁用服务被排除。
- 端到端：真实 Release 下载 → sha256 校验 → 解压 → `orzmc.sh init` 能跑通。
