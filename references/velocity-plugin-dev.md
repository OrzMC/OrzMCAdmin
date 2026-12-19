# Velocity 代理插件：编写 / 构建 / 部署 / 验证

> 2026-12-19 从独立技能 `devops/velocity-plugin-dev` 合并入 orzmc。

自研 Velocity 插件（等待大厅、就绪自动切服、路由控制）的实际做法。核心教训：**能编译通过不算对，事件时机和后端判活两处最容易写出「静默不工作」的代码**——日志里一条相关行都没有，你以为插件没加载，其实是逻辑被空值跳过了。

## When to Use（何时用）
- 要写或改 Velocity 插件（`@Plugin` + `@Subscribe`），尤其是涉及「玩家当前在哪个子服」的逻辑。
- 要把插件部署到 MCSManager 托管的 Velocity 实例并验证。
- 要在代理内做「后端是否在线」的判定。
- 要做 Exaroton 那种「临时落点 + 服务起来自动传送」的体验。

## 1. 工程与构建

- 依赖 `com.velocitypowered:velocity-api:<版本>`，jar 落在 `<gradle 缓存>/modules-2/files-2.1/com.velocitypowered/velocity-api/<ver>/<hash>/velocity-api-<ver>.jar`——不知版本时 `unzip -l` 该 jar 列 `com/velocitypowered/api/event/player/` 确认类是否存在，比查文档快。
- velocity-api **4.3.1 需要 `options.release = 25`**（JDK 25）才能编过；在 WSL 里固定 `JAVA_HOME=/opt/jdk/jdk-25*` + Gradle 9.x，写成 `build.sh` 一条命令跑，别每次手搓 classpath。
- **4.3.1 没有 `ServerDisconnectEvent`**（import 直接 `cannot find symbol`）。清理玩家状态用 `DisconnectEvent`；「离开某个子服」靠下一次 `ServerConnectedEvent` 覆盖即可。
- 编译报 `cannot find symbol` 且行号指向 import 时，先 `unzip -l` 核对类名，不要猜包路径重试。

## 2. 事件时机：`getCurrentServer()` 在 `ServerPostConnectEvent` 里是空的

这是最贵的一个坑：插件挂 `ServerPostConnectEvent` 读 `player.getCurrentServer()`，拿到 `Optional.empty()`，整条逻辑被 `equals(fallback)` 判空跳过，**日志里什么都没有**，看起来像插件没加载。

- **要记「玩家现在在哪个子服」，用 `ServerConnectedEvent`**：`event.getServer().getServerInfo().getName()`，配 `Map<UUID, String> connectedTo`；轮询时 `getCurrentServer().map(...).orElseGet(() -> connectedTo.getOrDefault(id, ""))` 双保险。
- `DisconnectEvent` 里清 `connectedTo` / `attempts` / 其它 per-player 状态。
- **周期任务用「一个全局任务」而不是「每个玩家一个 watch」**：`proxy.getScheduler().buildTask(plugin, this::poll).repeat(ms, MILLISECONDS).schedule()`，每轮遍历 `proxy.getAllPlayers()`。每玩家一个任务时，只要触发事件的那一刻状态是空的，任务根本不会被创建，且不会留下任何痕迹。
- **任务体整体包 `try/catch (Throwable)` 并 `logger.warn`**：repeating task 抛出一次异常就静默停止，之后所有后续轮询都不再发生——表现和「没启用」一模一样。
- 循环保护：`attempts` 计数 + `gaveUp` 集合；玩家离开 fallback 时两者清零；放弃时只打一次日志，别每 2 秒刷一条。
- **落到目标服的那一刻必须主动清零**：在 `ServerConnectedEvent` 里判断 `name.equalsIgnoreCase(targetServer)` 就 `attempts/held/gaveUp` 一起 remove。不清的话，切服刚发起、`getCurrentServer()` 还是旧值时轮询会再打第二次、第三次 `moving … (attempt 2/3)`，连续重复 connect 可能把刚进去的玩家挤掉——日志表现为「已经 `-> paper has connected`，两秒后又 attempt 2」。
- 验证期把 `debug` 开关放进 config，每轮打「看到谁在哪个服」「本轮几个人」；验收完关掉（`debug=false`）。没有这两行日志的话，上面所有失败模式都无法定位。
- **用户说「停服后玩家还是落进了大厅」时，先分辨这是「重新登录」还是「在线被踢」**——两种路径处置完全不同，搞错会去改一个根本没执行的逻辑：日志里若在 `-> hub has connected` 之前有 `kicked from server <target>: Server closed` + `-> <target> has disconnected`，说明玩家本来就在目标服里、被停服踢出来按规定落到了 fallback，**登录期拦截压根没参与**。真正的登录拦截一定伴随自己打的 `holding in the waiting room` / `skipped waiting room` 行。
- **登录期拦截覆盖不了「已在目标服里被踢」的玩家**：这是需求缺口，不是 bug。要让这类人也停进等待屋，得对已经处于 play 态的玩家再 `spawnPlayer` 一次，属于另一条代码路径——先跟用户确认要不要做，别默认实现。

## 3. 后端「就绪」判定：必须用协议层 status ping，TCP 连通性会提前近 1 分钟放行

**判定错在这里的表现**：玩家被自动送进刚启动的后端，客户端卡在「连接中」界面 30 秒，最后 `Connection Lost / Timed out`；代理侧乐观地打出 `<玩家> -> <后端> has connected`，后端日志里**永远没有** `joined the game`，只有一条 `lost connection: Disconnected`。看起来像 LimboAPI 交接坏了，其实是判定时机。

实测（Paper 26.3，MCSManager 托管，容器重启全程约 76 秒）：

| 探测方式 | 第一次成功时刻 | 与 `Done (75.6s)` 的差 |
|---|---|---|
| TCP connect 到 `<容器IP>:25565` | 启动后约 23 秒 | **早 52 秒** |
| MC status ping（握手+status） | `Done` 之后 1 秒内 | 准确 |

原因：容器/端口在服务端还在加载插件时就已经在监听，TCP 三次握手直接成功；而 status ping 要服务端真正应答，那一步只在 `Done` 之后才发生。

```java
// 就绪判定：只用状态查询，1.5s 超时
public boolean isServerOnline(RegisteredServer server) {
    if (server == null) return false;
    try {
        server.ping().get(1500L, TimeUnit.MILLISECONDS);
        return true;
    } catch (Throwable t) {
        return false;   // 超时/异常一律当「没好」
    }
}
```

- **用 `server.ping()`，不要用 TCP**（早期版本的技能写反了，已实测纠正）。NanoLimbo 这类不自建 status 的落点确实不答 ping，但它只作 fallback，不需要「就绪」判定。
- 轮询间隔（如 2000ms）要不小于 ping 超时（1500ms），否则失败期间会堆积未完成的 future。
- 想知道「探测到底几秒成功」，用宿主侧 python 起 1 秒一次的 status 握手脚本，同时 grep 后端 `logs/latest.log` 里的 `Done (`，两条时间线一对就清楚。注意 `172.18.0.x` 要用 `docker inspect` 确认哪个是代理哪个是后端，别拿代理的 IP 测出「一直 PING_OK」。

宿主跑 Clash TUN 时，容器内 DNS 仍会返回 `198.18.0.0/15` fake-ip（TCP 假在线），若保留 TCP 兜底仍需过滤：

```java
for (InetAddress addr : InetAddress.getAllByName(host)) {
    byte[] a = addr.getAddress();
    if (addr.isLoopbackAddress()) continue;
    if (a.length == 4 && (a[0] & 0xFF) == 198 && ((a[1] & 0xFF) == 18 || (a[1] & 0xFF) == 19)) continue; // fake-ip
    try (Socket s = new Socket()) { s.connect(new InetSocketAddress(addr, port), 1000); return true; }
    catch (IOException ignored) { }
}
```

- Velocity 后端地址是 `isUnresolved()` 的 `InetSocketAddress`，直接 `socket.connect(raw)` 会抛异常 → 用 `getHostString()/getPort()` 重新解析成具体地址再连。
- **不要再用 TCP 探测代替就绪判定**（见上节表格）：TCP 在启动早期就通，会把玩家送进还在加载插件的后端。fake-ip 过滤只对「容器名根本不存在」这类场景有意义。
- **JVM 负缓存**：DNS 解析失败会被缓存 10–18 秒，容器刚起来时可能要多等十几秒才被判在线；status ping 走连接本身，受此影响更小。

## 4. LimboAPI 集成（内存里的等待屋，零额外 JVM）

- `@Plugin(dependencies = @Dependency(id = "limboapi"))`，LimboAPI jar 放 `plugins/`；`LimboFactory.createVirtualWorld(...)` + `createSimpleBlock(...)` 直接铺地板/墙体/光源，**不需要 `.schematic`**（免版本兼容问题）。
- 登录期接管：`LoginLimboRegisterEvent` 里 `event.setLimbo(limbo)`，玩家在 limbo 里是 play 态（能收 JoinGame/chunk/bossbar），不会触发代理的登录超时。
- 就绪后交出：LimboAPI 的 `limboPlayer.disconnect(target)` 走的是「start_configuration → 等客户端确认 → 连后端」流程。这条链路本身是好的——**交接失败时先怀疑 §3 的就绪判定，别先归咎 LimboAPI**；真失败的对照症状见下一条。
  - **失败的首要原因是判定时机，不是交接机制**：2026-12 实测确认为「后端还没启动完就被判定在线」——修法见 §3（status ping）。修好后真实 Java 客户端与 Eaglercraft 网页端都能从等待屋自动跳入。**先怀疑就绪判定，再去怀疑 LimboAPI。**
  - 真交接失败时的现象（供对照）：代理日志给一行乐观的 `-> <后端> has connected`，然后客户端 30 秒无声被读超时踢掉（网页端 `read timed out` / `An internal error occurred in your connection`）；无头探针则在交接瞬间打 `A packet did not decode successfully`，探针日志末尾停在 `[play] start_configuration -> back to configuration`——**这是因为探针不会回 `configuration_acknowledged`，属探针自身限制，不能当作服务端故障证据**。
  - **判定交接成没成，只看后端自己的日志**：`<后端实例>/logs/latest.log` 里 grep `<玩家名> joined the game`。没有这行 = 客户端没进世界。
  - **LimboAPI 的 `setReadTimeout` 必须 ≥ 等待屋最长等待时间**：默认按 60 秒写会让在屋里干等超过一分钟的玩家被静默踢掉（日志 `has disconnected from the … Limbo`，没有任何理由行），而真实后端启动就要 76 秒。本案改为 `setReadTimeout((int) Math.min(3_600_000L, Math.max(60L, waitingRoomMaxWaitSeconds) * 1000L))`（注意 `setReadTimeout` 收的是 `int`）。
  - 只有真实客户端进游戏跑通一次才算验证过；「日志里出现了 `is being moved from the waiting room to X`」不等于切服成功。
- **客户端在登录/配置阶段的发包顺序有限制**：LimboAPI 的 `LoginConfirmHandler` 会在登录期注入确认包，此时客户端额外发配置包会被判 `A packet did not decode successfully (invalid data)`。做测试客户端时，`client_information` 必须等收到第一个 configuration 包之后再发，不能在 LoginSuccess 后立刻发。
- **LimboAPI 与 EaglerXServer（以及任何替换 channel initializer / 改包）的插件在同一条 Netty 管道上互踩**：典型症状是**每一次登录**都打 `[limboapi]: Failed to handle GameProfileRequestEvent` + `java.util.NoSuchElementException: frame-encoder`（`LoginListener.hookLoginSession` 去 `pipeline.remove("frame-encoder")`，而该 handler 已被 EaglerXServer 的 initializer 换掉），连接直接断，客户端只看到一句含糊的断线理由。
  - 修法：`plugins/limboapi/config.yml` 里 `compatibility-mode: true`（上游注释写明要用 EaglerX / ViaVersion / PacketEvents 时必须开），前提是 `save-uncompressed-packets: true`。改完必须重启代理。
  - 这条只能靠真实客户端复验：探针走的是纯 Java 协议，根本进不了 EaglerXServer 的分支，所以「探针能进」不代表网页端/客户端能进。若开了兼容模式仍崩，只能卸 `limboapi` + 关掉等待屋功能，不要让玩家卡在连不上。
  - **按客户端类型分流**只在「存在活着的 fallback 服」时才成立：识别出网页端就不往等待屋里放、直接按 try 列表落 fallback。**一旦 fallback 被移除（`try` 只剩目标服），这段分流代码必须整段删掉**——否则网页端玩家被跳过等待屋、又无处可去，直接连不上；而且它会让「等待屋交接」这条唯一主路在你以为没生效时被绕过。识别用 EaglerXServer 自己的 API，反射调用即可，不要产生编译期硬依赖（插件没装时自动当普通客户端）：

    ```java
    Class<?> api = Class.forName("net.lax1dude.eaglercraft.backend.server.api.velocity.EaglerXServerAPI");
    Object inst = api.getMethod("instance").invoke(null);   // IEaglerXServerAPI<Player>
    // 遍历 getEaglerPlayer 这个方法（泛型擦除后形参可能是 Object），返回非 null 即网页端
    ```

    相关类和语义用 `javap -classpath <jar> net.lax1dude.eaglercraft.backend.server.api.velocity.EaglerXServerAPI` / `…api.IEaglerXServerAPI` 现查，别猜方法名。判定的时机放在登录期的 hold 决策处，此时 EaglerXServer 已经知道客户端类型。
- **换 LimboAPI 版本前先 `cp` 备份当前 jar，换完必须回读 `Loaded plugin limboapi`**：上游 dev-build 在这套环境里可能初始化即崩（`Can't create plugin limboapi` 配 `ProvisionException` + `ClassCastException: LinkedTreeMap → LinkedHashMap` / `Unsupported class file major version`），而且依赖它的自研插件会一起被判为加载失败——症状是「等待屋凭空消失、日志里连 holding 行都没有」。看到 `Can't create plugin` 就立刻从 `.bak` 还原并重启，别在插件没加载的状态下继续测。判据只信启动日志，`plugins/` 目录里 jar 在不在、大小对不对都不算数。

## 4.5 代理层配置键：按 jar 里的 `default-velocity.toml` 核对，别信旧版记忆

Velocity 4 改过若干配置键名，**写错键名不会报错，直接被忽略**，于是你会对着「已经改过」的配置反复踩同一个坑。核对方法：

```bash
wsl.exe -e bash -lc 'docker cp <代理容器>:/server/velocity-4.3.1-45.jar /tmp/v.jar && \
  python3 -c "import zipfile;print(zipfile.ZipFile(\"/tmp/v.jar\").read(\"default-velocity.toml\").decode())" | grep -n -A2 -i <关键字>'
```

已知差异：**4.3.1 的登录频率限制是 `[advanced] login-ratelimit = 3000`（毫秒，0=关闭），不是 3.x 的 `connection-throttle`**。玩家连太快被拦时会看到 `You are logging in too fast, try again later.`；一个卡住的登录（比如 LimboAPI 抛异常）同样会占住这个窗口，导致后续重连一律被拒——所以看到这句先查代理日志里有没有别的异常，别只盯着节流。

**客户端看到的那句断线话，去语言文件里找归属**：Velocity 4 把提示文本搬到了服务器目录的 `lang/messages.properties`（键名形如 `velocity.error.logging-in-too-fast=…`），class 文件里已经搜不到原文。定位流程：

1. `docker exec <代理容器> grep -rn "<那句话的片段>" /server/lang/messages.properties` → 命中即代理自己发的，键名就说明是哪个子系统。
2. 没命中再扫插件 jar：把 `plugins/` 拷出来，用 Python `zipfile` 逐 class 搜字节串（`grep` 对压缩的 jar 无效）；`unzip` 在代理容器里通常没装。
3. 同时看 `docker logs --since 15m` 里与被踢时间**同一秒**的 `ERROR/WARN` 行——用户报的时间点比任何猜测都准。

## 5. 部署回路（MCSManager 托管实例）

```bash
cp build/libs/<plugin>.jar <DATA_ROOT>/mcsmanager/daemon/data/InstanceData/<velocity-uuid>/plugins/
# 面板：POST /api/protected_instance/stop → 轮询 status==0 → POST .../open
# 等代理日志出现 Listening on /0.0.0.0:25565，再 sleep 5s 抓插件行
docker logs --since 60s <代理容器> | grep -iE "<plugin>|limboapi"
```

- **绝不用 `docker restart`**：面板实例的容器停即删，`restart` 等于停服且不重建；只用面板 `stop` → `open`（细节与坑见技能 `mcsm-instance-ops` §4）。
- 所有 docker 命令在宿主一律 `wsl.exe -e docker …`。
- 配置改动（`config.json`、`velocity.toml` 的 `[servers]`）同样要重启代理才生效；插件配置目录在 `plugins/<plugin>/`。
- 验收行：`Loaded plugin <plugin> <ver> by <author>` + 自己打的 enable 行（如 `Waiting room built (19x19 interior)`、`Auto-return armed: …`）。只有前者说明 `onProxyInitialize` 里提前 return 了。

## 6. 验证边界：无头探针能验到哪一步

自写协议客户端（`login` → `configuration` → `play`）的实测能力边界：

- **能进 LimboAPI 的虚拟世界**：收到 JoinGame + chunk + bossbar，能证明「等待屋真的存在且玩家站得住」。
- **进不了 Paper / NanoLimbo 的 configuration 阶段**：它们要完整的 registry / known_packs 交互，探针停在 config 里直到超时。因此「玩家在真实后端 play 态」的场景（自动回送、跨后端切换）**探针验不了**。
- 诚实结论模板：插件加载/等待屋生成/拦截日志/`is being moved from the waiting room to <target>` 全部有据可查；最后一跳请用户进游戏验证，别把「发出了切服指令」写成「切服成功」。
- 能间接证明后端确实连上的，是代理自己的日志：`[server connection] <玩家> -> <后端> has connected`。出现这行 = 键存在且 TCP 连得上；被后端白名单/维护踢掉也算通过（那是后端的事）。
- 探针构造细节（`login_acknowledged`、config 阶段包 id、压缩前缀、`start_configuration` 回包处理）→ `references/velocity-headless-client-probe.md`。
- **测「等待屋能不能独立成立」时先把 fallback 也停掉**：只要 fallback 还活着，交接失败会静默落到 fallback（玩家看起来正常在大厅），你会误判成「切服成功」或「等待屋没用」。停掉 fallback 后同一场景只剩两种可见结果——要么被送进目标服，要么报 decode/read timeout 当场断开。

## 7. 架构取舍：轻量优先，只把验证过的链路当主路
这个用户对大厅类需求的原话是「以最小成本、最小资源占用实现」，并对多套机制叠在一起很敏感（会直接问「这不是把部署搞复杂了吗」）。落到做法：

- **先数机制再写代码**：代理内 limbo（0 额外 JVM）+ 独立大厅容器（NanoLimbo ~100MB）+ Paper 后端，三者同时存在时玩家会落在哪一条链路上是不确定的。能一条链路解决就不要两条。
- **主链路选真实客户端验证过的那条**。经验顺序：先修「就绪判定」，再验「等待屋交接」——本案里判定时机一修，两条链路（等待屋直入 / fallback 自动回送）就都通了，不需要为「交接不可靠」做降级设计。
- 上游不兼容（如 LimboAPI × EaglerXServer 的交接）不要自己造协议层补丁；给用户列清楚选项（只留 fallback+自动回送 / 分客户端类型分流 / 等上游修）让他拍板，然后只实现他选的那条。

## 8. 抽库与交接：写进父仓库，不要另写独立文件

- **交接的落点不是工程目录旁的 `HANDOVER.md`，而是本机 OrzMC 父仓库**（`E:\dev\OrzMC`），按它的约定四处齐写：`docs/<插件名>-handover.md`（正文，头部标 状态/最后更新）→ `HANDOFF.md` §1.-1「下一次开工的第一件事」表加一行 → `HANDOFF.md` §5 顶部追加会话日志 → `docs/README.md` 索引表加行。用户要接手时只读 `AGENTS.md` + `HANDOFF.md`，写在工程旁边等于没交接。
- **插件模板就在父仓库 `tools/PluginTemplate`**（Paper 生态：`scripts/init_project.py` 生成、自带 CI/release.yml/docs/provenance），不要去 GitHub 另找通用模板。它默认 dry-run、要求模板是干净 checkout、输出目录须在源仓库之外。生成后必须做平台层替换：velocity-api 单模块、删 `plugin.yml` 改 `@Plugin`、MockBukkit/Folia 验收换成协议探针验收。
- **新插件 = 组织自研仓 + 父仓库子模块 `tools/<name>`**，并在 `AGENTS.md` §4 登记表与 `docs/README.md` 索引里登记。父仓库只 bump 指针、禁用 `git add -A`、一次提交只 bump 一个子模块；main 受保护就走 PR。
- **用脚本改 `HANDOFF.md` 这类几万行文件后，用 `git diff --stat` 复核**：只该有几行改动；若显示整文件重写，是被换行符转换了（读时默认换行翻译 + 写回 `\n`），改写时带 `newline="\n"` 再提交。
- **抽库时注意「clone 下来编不过」**：LimboAPI 1.2.0 不在官方 maven（只到 1.1.27），要么把 `libs/limboapi-*.jar` 提交进私有仓库，要么让 CI 从 GitHub Release 下载——两者必须写进 README，否则接手方第一步就卡住。

## 验证清单

1. `Loaded plugin …` + 自己的 enable 行都在。
2. 目标服离线时进服 → 日志出现「holding in the waiting room」/「connected to the … Limbo」。
3. 目标服启动 → 日志出现「is being moved from the waiting room to <target>」。
4. 真实客户端进一次游戏，确认最后一跳与渲染；基岩端与网页端（`:18443` / EaglerXServer）各单独试一次——探针绿灯**不能**替代这两条，它们走的是插件/代理特有的分支。
5. 交付前把 `debug` 关回 `false`，并把当前配置值完整贴给用户。
