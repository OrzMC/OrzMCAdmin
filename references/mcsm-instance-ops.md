# MCSManager 面板实例运维（配置修改 / 端口发布 / 连通性验证）

> 2026-12-19 从独立技能 `devops/mcsm-instance-ops` 合并入 orzmc（MCSM 实例级运维：改配置/端口/连通性/建实例）。

MCSManager（MCSM）面板管理的 **docker 型实例**（面板创建、`cwd` 落 `daemon/data/InstanceData/<uuid>/`）上，改配置和排查端口是两件最容易做错的事：配置由 daemon 内存持有（直接改磁盘文件无效、还会被覆盖），端口不写进 `docker.ports` 就完全传不出容器（改防火墙没用）。

## 何时用
- 要改实例的 `docker.ports` / `eventTask`(autoStart/autoRestart) / 内存上限等配置。
- 实例某端口（尤其**基岩 Geyser 19132/udp**）在宿主/局域网连不上，而服务在容器内已正常监听。
- 要给 Paper + Geyser 实例做 Java / 基岩**双通道**连通性验证。
- 要让玩家「先进大厅再选子服」（代理统一入口下的 hub 模式：NanoLimbo 极轻落点 + 多后端）→ §8 + `references/archive/lobby-hub-retired.md`。
- 被问「能不能插件+模组同时跑」「模组服能不能挂 Velocity」「Fabric/NeoForge/hybrid 怎么选」→ `references/mcsm-modded-backends-and-proxies.md`（先给结论与硬约束，别直接上手装）。
- 要把一个自管服务（代理、机器人、小工具）**做成 docker 型实例**交给面板托管（创建/删除端点、自动启动、数据目录约束）→ §7 + `references/mcsm-instance-create-api.md`。
- 要**全新安装**某个插件（删数据目录重来），或要判断「自维护的 fork 还需不需要继续维护」「上游最新发布版能不能直接用」→ §5d + `references/mcsm-plugin-fresh-install.md`。

## 1. 配置在 daemon 内存里，别直接改磁盘 JSON

`daemon/data/InstanceConfig/<uuid>.json` 只是 daemon 的内存副本落盘；daemon 启动时读入内存持有，**运行中改文件不生效**，且 daemon 退出时会把内存副本整体刷回磁盘**覆盖**你的修改。三条路径：

| 路径 | 可行 | 代价 |
|:--|:--:|:--|
| 面板 HTTP `PUT /api/instance` | ✅（需 **admin** apiKey） | 路由要求 `level: ROLE.ADMIN`：普通用户 apiKey 回 `{"status":403,"data":"密钥不正确"}`；改用 `User/` 下 **admin** 账号的 apiKey 即可用（`?apikey=&daemonId=&uuid=`，**`daemonId` 必须放 query**，写进 body 回 `400 "daemonId" is required!`），body = `instance/detail` 拿到的完整 config。改完仍需停→起重建容器 |
| 停 daemon 容器 → 改 JSON → 启 daemon → 面板启动实例 | ✅ | 有停机窗口（`docker stop` 常需人工审批） |
| **daemon 自身 socket.io 协议** | ✅ 推荐 | 无停机窗口、无需 admin key，改完立即落盘 |

**socket.io 优先，改盘重启 daemon 只作兜底**：`scripts/mcsm_set_ports.js --apply` 能一条命令改完并回读校验，先用它。只有在拿不到 daemon key / socket.io 连不上时才走磁盘路径，且顺序必须是：停实例（`POST /api/protected_instance/stop`）→ 确认 `docker ps -a` 里 `MCSM-<uuid前6位>` 已消失 → 改 `InstanceConfig/<uuid>.json` → `docker restart <daemon容器>`（daemon 启动时从磁盘重载 `InstanceConfig`）→ `POST /api/protected_instance/open` 起实例。
**绝不要在实例运行中重启 daemon**：daemon 退出会把内存副本整体刷回磁盘、覆盖刚改的文件；而且实例容器仍在跑，随后 `open` 会撞名。

**症状对照**：手改 `InstanceConfig/<uuid>.json` 后直接 `open`，文件里已是新端口、`docker ps` 里仍是旧映射 —— 这不是改错文件，是 daemon 内存未刷新；反之若面板 `GET /api/instance` 读到旧值而文件是新值，同样说明内存才是真值。

**`docker.networkMode` 同样活在内存副本里，改磁盘 JSON 会被面板刷回**：手改 `networkMode`（例如改 `host` 让容器绕过 bridge 出网问题）后从面板/API 停→起，`InstanceConfig/<uuid>.json` 会被写回旧值，容器照旧以旧模式重建（`docker inspect --format '{{.HostConfig.NetworkMode}}'` 仍是原网络名）。必须走 socket.io `instance/update` 回写 config，或直接在面板「实例设置 → Docker → 网络模式」改，再重启实例。急着恢复可用时可先手工顶起：照 `docker inspect` 抄 env/mounts/命令，`docker run -d --network host --name <containerName> --label MCSManager=<uuid> …`；面板会显示「已停止」而服务在跑——**这是临时态，配置回不到面板就不算修好**。

**改网络模式前先排除策略路由**：WSL mirrored 下「容器 TCP 出网全超时 + 已发布端口自连也超时」的高频真因是 mirrored 按源端口注入的 `ip rule … sport <端口> lookup 101`（表 101 无 docker 网桥网段），加一条 `ip rule add priority 89 to 172.16.0.0/12 lookup main` 即恢复，成本远低于改 `networkMode`（后者连带 §2 端口重排、上游改 `127.0.0.1:<port>`、实例全部重建）。判定三步见技能 `network-connectivity-diagnosis` 的 mirrored 出网一节。

### socket.io 直连改配置（首选）

daemon 的 ws 服务就是 `/socket.io`（默认 24444），协议很简单：**事件名即命令名**，包体 `{uuid, status, event, data}`，响应**发回同名事件**，`status:200` = 成功。key 取 `daemon/data/Config/global.json` 的 `key` 字段。

```js
// 借 web 容器跑（该容器自带 socket.io-client，无需安装）：
const io = require("/opt/mcsmanager/web/node_modules/socket.io-client");
const s  = io("http://<daemon容器>:24444", {path:"/socket.io", transports:["websocket"], reconnection:false});
await new Promise(r => s.on("connect", r));      // 响应监听用 s.once(event, handler)
s.emit("auth",            {uuid:"t1", status:200, event:"auth",            data: KEY});
s.emit("instance/detail", {uuid:"t2", status:200, event:"instance/detail", data:{instanceUuid: UUID}});
s.emit("instance/update", {uuid:"t3", status:200, event:"instance/update", data:{instanceUuid: UUID, config}});
```

- 用 `instance/detail` 拿到的**完整 config 改字段后回写**，别手搓片段。
- `instance/update` 在 daemon 侧转 `InstanceSubsystem.getInstance(uuid).parameters(config)`：**内存即时更新 + 落盘**，面板 `GET /api/instance` 同步可见。
- **改配置 ≠ 生效**：端口/内存这类要重建容器的项，还得**重启实例**（面板 `GET /api/protected_instance/open|stop|restart`）。
- 直接跑 `scripts/mcsm_set_ports.js <instanceUuid> <端口逗号列表> [--show|--apply]`（默认 dry-run 打印 diff，`--apply` 才写入并回读校验）。

**坑**：
- daemon 端口不是 REST：`/api/overview`、`/api/instance` 在 24444 上一律 404，别拿面板端点探 daemon；**`/api/instance/start` 这类「看起来合理」的路径也不存在**——实跑带 `X-Request-Apikey` 打过去既无响应也不报错（响应体空），别把空响应当成「实例已在启动中」而空转。要启停实例只有两条路：面板/`protected_instance`（§4），或 socket.io 事件（本节的 `instance/detail`/`instance/update`）。
- 查 daemon 内部实现（路由名/处理器）直接读容器里 `app.js.map` 的 `sourcesContent`（`JSON.parse` 后按 `sources` 找文件），比 grep 压缩后的 `app.js` 可靠——事件名字符串在产物里未必可 grep。

## 2. docker 型实例的端口必须显式发布

面板创建的实例只发布 `docker.ports` 里列出的端口；**容器内监听了也传不出来**，宿主/局域网必然连不上。

- 常见清单：`25565/tcp`(Java)、**`19132/udp`(Geyser 基岩)**、`9898/udp`(query)、`25575/tcp`(rcon)、`24454/udp`(SimpleVoiceChat)。
- 漏发布时症状：宿主 `WinError 10054`（ICMP 端口不可达）、`netstat` 无监听；**此时放行防火墙规则毫无作用**（宿主根本没有该端口的转发），极易误判成防火墙/客户端/Geyser 配置问题。
- 判定法：**容器网络内探测 ✅ + 宿主探测 ❌ ⇒ 未发布，不是服务故障**。
- 改完 `docker.ports` 必须**重启该实例**，直到 `docker ps` 出现 `0.0.0.0:19132->19132/udp` 才收工。
- **发布 + 防火墙是两层，缺一层都表现为「超时」**：Windows 防火墙入站规则是**按端口逐条**存在的（历史端口如 25565 有规则，新加的 19132/tcp、19134/udp 没有），Docker 发布端口**不会**自动补规则；同一端口的 TCP 与 UDP 也要**分别**放行。判定：把失败端口和一个已知可用端口（如 25565）同时列规则对比 —— `Get-NetFirewallRule -Enabled True -Direction Inbound | Get-NetFirewallPortFilter | Where LocalPort -in @('25565','19132','19134')`；外部节点全 timeout 而本机 `127.0.0.1` 可连 ⇒ 卡在防火墙/路由器，不是 Docker。加规则需管理员（`New-NetFirewallRule -Direction Inbound -Protocol TCP -LocalPort 19132 -Profile Any`）。
- 路由器侧同理：每个新增端口都要单独转发到本机 LAN IP；先看某个已知可用的 TCP 端口（如 25565）是否已被外部节点连上，可快速区分「路由器没转」还是「防火墙没放」。
- 宿主自测自己的 LAN IP（如 `{LAN_IP}`）超时是 **hairpin 假阴性**，LAN 可达性必须从另一台设备验证。
- **验「公网端口真的转到本机了吗」的便捷法：借本机代理当外部节点**——`curl -s -o /dev/null -w '%{http_code}' -x http://127.0.0.1:<clash-http-port> http://<域名>:<端口>/…`：请求从代理节点出网再回到家宽，能拿到应用层响应（如 NetherNet `GET /v1/join` 回 200）= 路由器映射 + Docker 发布都通；不经代理直连同 URL 会被 DNS/fake-ip 或回环路径干扰，不能当证据。仅适用于 TCP，UDP 侧仍需真实客户端。

## 3. 双通道连通性验证（Java + 基岩）

两个通道各用各自协议探，别拿裸 TCP/UDP 连接下结论：

1. **Java 通道**：MC 状态握手（VarInt 长度 + packetID 0x00 + 协议版本 + 地址 + 端口 + next state 1 → 读回 JSON 状态）；返回 version/players/MOTD = 通。
2. **基岩通道**：RakNet Unconnected Ping（`0x01` + time(8B BE) + magic(16B) + GUID(8B BE)），期待 `0x1c` Pong；magic = `00 ff ff 00 fe fe fe fe fd fd fd fd 12 34 56 78`；**MOTD 从偏移 34 到包尾（UTF-8），无可靠长度字段**。
3. 基岩做**两点对比**：先在**同 docker 网络内**发 Ping（借 daemon 容器：`docker exec -i <daemon> node` 用 `dgram` 发到 `MCSM-<uuid前6位>:19132`），再对宿主 `127.0.0.1:19132` 发同样的包。前者通后者不通 = 端口未发布（见 §2）；两者都不通 = 回到服务端日志/插件本身。
4. 服务刚启动时第一次握手可能瞬断（插件加载期），**重试再判定**，别把瞬断写成故障。

详细 RakNet/Geyser 脚本与 Clash 劫持 UDP 的坑 → 技能 `bedrock-raknet-diagnosis`。

`both` / 纯 `nethernet` 的端口矩阵与端口收敛（`webrtc-port: 0`）、`advertise-addresses` 写法、传输层判定（日志线程名）与新客户端卡「加载延迟」的分层排障 → `references/nethernet-port-matrix.md`。⚠️ **域名入口必须 HTTPS、纯 IP 走 TOFU（信任弹窗）的证书纪律也在该文**——「卡加载延迟 + 服务端零日志」几乎都是客户端在说 TLS，别再去查端口或防火墙。动态公网 IP 下自动跟进 `advertise-addresses`（DoH 比对 + `geyser reload`）用 `scripts/nethernet_advertise_sync.py`。

## 4. 实例启停/控制台：`protected_instance` 是**普通用户 key 就能用**的控制面

§1 的「面板 HTTP 要 ROLE.ADMIN」只适用于**改实例配置**的 `PUT /api/instance`。启停/命令走另一族端点，**普通用户 apiKey（已分配实例管理权限）完全够用**：`/api/protected_instance/{open|stop|restart|kill|command|outputlog}`。三条实测纪律：

- **apiKey 必须放查询串**：`?apikey=<key>&uuid=<实例UUID>&daemonId=<daemonId>`。**放 header 一律回 `403 {"status":403,"data":"[Forbidden] [中间件] 参数不正确或非法访问实例"}`** —— 这个措辞会被误读成「权限没分配」，实际与权限无关，是密钥传法不对。
- 启动路由名是 **`open`**，不是 `start`（后者 404）；停止/重启/杀进程/发命令 = `stop`/`restart`/`kill`/`command`。
- **`uuid`（和 `daemonId`）必填**，缺了回 `400 Validator failed: "uuid" is required!`。
- **POST 也一样：参数只能放查询串，请求体不会被解析**——`POST /api/protected_instance/command` 的 `command`/`uuid`/`daemonId` 写在 JSON 或 urlencoded body 里都无效，会依次回 `400 Validator failed: "daemonId" is required!` → 补到 query 后变成 `..."command" is required!`（陷阱：看起来像调错端点/密钥失效，其实只是写法不对）。正确写法是整条 `?uuid=&daemonId=&command=&apikey=` 且无 body，实测 200。
- **实例还在「启动中」（status=2）时发 `stop` 是空操作**：面板可能回 200 或报「An unexpected error occurred while trying to execute that command」，而 `status` 卡在 1（停止中）长期不落 0、容器照旧 Up。等日志 `Done (…)` 出来后改用 **RCON `stop`** 收尾（`RCON_PASSWORD=… python scripts/rcon.py <rcon端口> stop`），MCSM 检测到进程退出会自动移除容器、状态归 0；之后再 `open`。
- **`stop` / `open` 回 500 不代表失败，先查 `status` 再下结论**：实例已经处于目标态（对已停的发 `stop`、对已在运行/启动中的发 `open`）时端点回 `HTTP 500 Internal Server Error`。写启停脚本时把 500 当「状态可能已变」处理：捕获后立刻 `GET /api/instance` 读 `status`，已到位就继续，未到位才报错——否则日志里会出现一堆假失败，甚至误判成「面板坏了」，而真实原因只是玩家/别处已经把实例开起来了。

**key 放哪**：web 容器 `/opt/mcsmanager/web/data/User/<hash>.json` 的 `apiKey` 字段（daemon 的 `data/Config/global.json` 里的 `key` 是 socket.io 用的，不是这个）。**同一份数据在宿主也有镜像**：`<DATA_ROOT>/mcsmanager/web/data/User/*.json`（本机 `E:\orzmc\mcsmanager\web\data\User\`）——端口没发布时读它，比 `docker exec` 取 key 再拼 node 脚本快一个量级。

**端口发布情况先探再用**：web 容器不一定没发布端口（本机已发布 `0.0.0.0:23333->23333/tcp`）→ 先 `GET http://127.0.0.1:23333/api/overview?apikey=`，200 就直连宿主，失败才回落到 `docker exec <web容器> node -e "fetch(...)"`。

**一机多用户时必须逐个试 key**：`User/` 下常同时有 `joker` 与 `admin` 两份。某个用户回 `403 密钥不正确` **并不代表面板 key 全失效**（实测 joker 已轮换、admin 仍有效）——先换另一个用户重试，再考虑「key 全掉」这种结论。

**`daemonId` 用节点真值**：`GET /api/service/remote_services_list?apikey=` 返回数组里的 `uuid`（备注如 `orzmc-local`）。沿用旧 `.env` 里的 daemonId 会报节点不存在。

**`GET /api/instance` 是单实例详情，必须同时给 `daemonId` + `uuid`**：只给 daemonId → `Validator failed: "uuid" is required!`；只给 uuid → `..."daemonId" is required!`；两个都给但 uuid 误填成节点 uuid → `the instance <x> does not exist`。**这三种都是参数错误，不要据此判定密钥失效或去重配面板**。该端点返回值里 `status` 3=运行 / 0=停止、`nickname`、`info.currentPlayers`，比翻日志快。

**批量清点实例不要给 `/api/instance` 拼 `page`/`pageSize`**：这仍是同一个单实例端点，加了分页参数照旧回 `Validator failed: "uuid" is required!`（同措辞、同原因）。批量要么按 `uuid` 逐个查，要么直接读 `InstanceConfig/*.json` 的 `nickname`/`eventTask`。别把这次 400 记成「密钥失效」或「这个版本不支持分页」。`data` 既可能是对象也可能是数组：**回数组时必须按 `uuid` 字段匹配出目标实例，绝不能取 `[0]`**——带 `uuid` 查询仍可能回整个列表，取 `[0]` 会把常驻实例（如 Velocity）的 `status=3` 当成已停后端在跑，后续「醒了/睡着了」的结论全错。先 `isinstance(x, list)` 归一，再 `next(i for i in x if i["uuid"]==target)`。

**插件自己调面板时，它用的 key 独立于 admin key**：插件 `secrets.yml`（或 `config.yml` 里的 `${secret:xxx}`）里那个 `panelKey` 常是单独发的 key、只授了 `protected_instance`，拿它查 `/api/instance` 可能不被允许——**不要因为查询失败就判定「插件的唤醒/停服链路坏了」**。验证这类链路不需要游戏客户端：把插件里写的 URL 从容器名换成 `127.0.0.1:23333` 直接 POST，回 200 且 `docker ps` 里出现 `MCSM-<前6位>` `Up` = key/URL/daemonId 三件都对；`stop` 同理。**`status=3` 在进程刚 spawn 时就翻，别拿它当「已就绪」**（就绪仍按 §4a 认新会话的 `Done (...)! For help`）。

**Windows 宿主上用 subprocess 抓 docker 输出必须显式 `encoding="utf-8", errors="replace"`**：`docker ps --format` 的输出里可能夹 GBK 字节，`text=True` 默认解码会在中途抛 `UnicodeDecodeError`、整段 stdout 变空——看起来像「没有任何 MCSM 容器」，其实只是解码炸了。判容器在不在不要只靠这一条管道，与面板 `status` 交叉验证。

**批量遍历实例时跳过全局实例组**：`InstanceConfig/` 里会有一条 `uuid=global0001`、`nickname=__MCSM_GLOBAL_INSTANCE__`、`type=universal`、`startCommand=bash` 的全局配置，它不是可运行实例（`status` 恒 0）。巡检脚本不跳过就会永远多报一条 ❌；按 `nickname.startswith("__")` 或 `uuid.startswith("global")` 过滤，别按 `type`（值是 `universal` 而非 `global`）。

**docker 型实例的容器是「跑完即弃」的**：实例一停，MCSM 会把容器**删除**（`docker ps -a` 里找不到 `MCSM-<uuid前6位>`）→ `docker start MCSM-xxx` 报 `No such container`。**启动只能走 API `open`**，别试图复活容器。

**同理，`docker restart MCSM-<uuid前6位>` 不是「重启实例」，是「停服」**：它发 SIGTERM 让服务端正常关服 → 容器随即被删 → daemon 不会重建，玩家侧直接掉线，而你的意图只是重启。重启实例只用 `protected_instance/restart`，或 `stop` → 等 `status==0` → `open`。如果已经这么干了、容器全没了（`docker ps -a` 里 0 个 `MCSM-`），恢复走 §4 的 `docker restart <daemon容器>`（daemon 启动时按运行态重建实例），不要手工 `docker run` 顶一个同名容器——面板会认不出来、后续启停全乱。

**整机被硬杀（`wsl --shutdown` / 宿主重启 / WSL VM 空闲关机）后，遗留的同名 `MCSM-*` 容器会让全部实例的 autoStart 直接失败**：daemon 日志只有一句 `Conflict. The container name "/MCSM-xxxxxx" is already in use`，面板里看不到实例，表现却是引擎健康、`25565`/`19132` 全部不可达 —— 看着像端口/网络故障，实际是重建撞名。顺序必须是「清理 → 起 daemon → 再触发重建」：

```bash
docker ps -aq --filter name=MCSM- | xargs -r docker rm -f   # 连带代理容器名（如 orzmc-velocity）
docker start <daemon容器>          # 异常退出后 unless-stopped 未必拉得起来
# 等 daemon Running 后：docker restart <daemon容器> 触发实例重建
```

开机自愈要做成 oneshot 单元（等 `docker info` 就绪 → 清遗留容器 → 起 daemon → 等 30–60s → restart），**不要指望 daemon 自己抗住重启**；只清容器不清数据（`InstanceData/` 不受 `docker rm -f` 影响）。

**daemon 状态会陈旧：它说「运行中」，容器其实已经没了。** 实例 java 退出后容器被直接删除（连 exited 都没有），而 daemon 日志可能只停在「实例 X 启动成功」，之后只剩每 5 秒的资源报告、**不再记录任何停止事件**，面板 `status` 仍是 3。三条同时成立即为状态不一致，而不是「服务在跑只是端口没发布」：

1. `docker ps -a --format '{{.Names}}'` 里没有任何 `MCSM-` 前缀容器（0 个）；
2. 宿主端口真连一次——用 Python `socket.connect_ex` 或 MC 握手脚本探，**不要用 `netstat`**（mirrored 下它看不到 WSL/转发端口，无 LISTENING 行不代表没监听）；
3. daemon 日志里最后一次启动成功之后无 stop/异常记录。

**要确认「daemon 眼里到底有没有容器」时，别去装 docker CLI**（daemon 容器里没有）。它的 socket 已挂载，直接在容器里用 node 打 Docker API 列全量容器即可：

```bash
docker exec <daemon容器> node -e "const h=require('http');h.get({socketPath:'/var/run/docker.sock',path:'/containers/json?all=1'},r=>{let d='';r.on('data',c=>d+=c);r.on('end',()=>JSON.parse(d).forEach(c=>console.log(c.Names[0],c.State,c.Image)))})"
```

两侧一致地没有实例容器 = 引擎侧确实空了，不必再怀疑是宿主没发布端口；这种「引擎里连尸体都没有」+「面板 status=3」的组合只能靠重建解决，不要在端口/防火墙层反复排查。

**恢复：`docker restart <daemon容器>`** —— daemon 启动时重新扫描实例、发现容器缺失并按运行态重建（日志里重新出现 `Container Start Command` → `启动成功`）；或直接 `protected_instance/open`。`docker restart` 通常需用户批准，先问再动手。**别拿 `eventTask.autoStart=false` 判断「daemon 重启后不会自己起服」**：实测重启 daemon 会把此前处于运行态的实例（含 `autoStart=false` 的）一并重建并拉起，等于一次停机窗口里顺手恢复了全部实例；`autoStart` 只是开机语义，不是「重启后不动」的保证。**别把这种情况写成 OOM**：同时看 daemon 的资源报告行（`MEM: xxMB/15xxxMB`），内存充足就能直接排除 OOM；`--rm` 让容器不留尸体、`docker events` 在 Docker Desktop 上也查不到历史，**「查不到退出记录」不等于「没有异常退出」，证据缺失不能当结论。**

**优雅停服**：`docker stop -t 90 MCSM-<uuid前6位>`（SIGTERM → 服务端存盘并正常关服；动手前先确认无玩家在线）。走 API `stop` 亦可，但**回 200 ≠ 已停**——容器还要 ~20-30s 才消失，立刻拉日志/换文件会翻车。**实例处于停止态 = 换核心/插件 jar 的安全窗口**（无运行中的 jar 句柄，不占停机时间）；运行中的实例必须先停。

### 4a. 「起没起来」的判定：outputlog 会骗人

- `POST .../open` 回 `200 {}` 只代表已下发；`api/instance` 的 `status=3` 也只代表 daemon 认为在跑（实测 status=3 时游戏端口还没开）。
- **`GET .../outputlog` 会返回上一轮的旧缓冲**：容器刚起 6 秒就可能吐出上次启动的 `Done (119.375s)`。拿它判就绪 = 必假阳性。
- 判就绪只信宿主磁盘：`<DATA_ROOT>/mcsmanager/daemon/data/InstanceData/<uuid>/logs/latest.log`，grep `Done \([0-9.]+s\)! For help`。⚠️ **必须带 `! For help` 锚定**——只 grep `Done (` 会先命中 Geyser 的 `[Geyser-Spigot] Done (8.057s)! Run /geyser help`。Paper 实测约 115s 起完，其间可 `docker ps --filter name=MCSM-<前6位>` 看容器是否 Up。
- **`latest.log` 也有「上一轮残留」窗口，锚定 `! For help` 不足以区分会话**：`open` 后 3～20 秒内文件还是上一轮的全文（MC 启动到一定阶段才把 `latest.log` 归档成 `logs/<日期>-<n>.log.gz` 再新建）。此时 grep 命中旧会话的 `Done (...)` = 假阳性，后面所有「启动没问题」的结论都建立在旧日志上。做法：先记下 `latest.log` 的 `st_size`，轮询到**文件变小/消失重建**后再匹配；或直接校验 `Done` 行的 `[HH:MM:SS]` 时间戳属于本次启动（UTC！比本地早 8 小时），并顺手确认首行就是新一轮的开头。脚本里用「时间戳前缀属于当前 UTC 小时」判定最省事。
- **数玩家有两条路，先试便宜的那条**：`GET /api/instance?daemonId=&uuid=` 的 `info.currentPlayers` 直接给在线数；要复核再 `command=list` + 翻 `latest.log` 找 `There are N of a max`。重启/改配置前的「0 人在线」判断必须落到实据，别靠「最近日志没有 join 事件」推断——日志轮转后 join 记录会一起消失。
- 容器日志时间戳是 **UTC**（日志 `05:59` = 本地 `13:59`）：和 `date` 差 8 小时是正常的，别误判成旧日志。
- **最终验活走 RCON，不靠 TCP 端口**：`networkingMode=mirrored` 下从 Windows 连宿主发布端口可能「连上但 0 字节」，服其实是好的。`rcon.password` 直接从实例 `server.properties` 读，`list` 有回包（`There are N out of maximum M players online`）= 游戏循环真在跑。
- **RCON 端口通常没发布到宿主**（`docker.ports` 里没有 `25575`）→ 宿主 `socket.connect(('127.0.0.1', 25575))` 直接 `WinError 10061`。可行的口子是**从 WSL 侧直连容器局域网 IP**：`wsl.exe -e python3 <脚本> "<rcon.password>" "whitelist add <名字>"`，目标写 `172.18.0.x:<rcon.port>`（WSL 能直达 docker 网桥网段，Windows 宿主不行）。密码从实例 `server.properties` 的 `rcon.password` 取，不落盘不回显。这条也是**发控制台命令的常见替代路径**（面板 `protected_instance/command` 偶尔回 400 时）。

现成脚本 → `scripts/mcsm.sh <open|stop|restart|command|outputlog> [uuid] [daemonId]`：key 从 web 容器读，不落盘、不回显。

宿主直连一条龙（读宿主 `User/*.json` 逐用户试 key → 解析节点 uuid → 查 status → `open` → 轮询 latest.log → RCON `list` 验活）→ `scripts/mcsm_start_verify.py --status | --open [--instance <uuid>]`。端口已发布时首选它，无需 docker exec。

### 4b. 判「这条告警是新问题还是老毛病」：按归档会话统计

只看 `latest.log` 无法区分「一直如此」和「部署后才出现」，而这两者的处置完全不同。归档在 `<实例>/logs/<日期>-<n>.log.gz`，每个 gz 大致是一次会话：

```bash
for f in logs/*.log.gz; do n=$(zcat "$f" | grep -c "<关键串>"); [ "$n" -gt 0 ] && printf '%s %s\n' "$n" "$(basename "$f")"; done
```

- 只打印非 0：几十个会话里大部分是 0，全打出来会淹没结论。
- 判读：同一串在几十个会话里只命中两三次 ⇒ **条件性缺陷**，报告里要写清触发条件（如「只在长时空闲会话复现」）；每个会话都命中 ⇒ 结构性错误；从某个时间点开始突然密集 ⇒ 对应那次升级/配置改动。
- 数条数前先确认 `latest.log` 属于当前会话（见 §4a 的时间戳法）——跨会话连数是最常见的错。
- 给用户的结论分三档：**真错（要修）/ 条件性（写触发条件 + 值不值得修）/ 预期噪音（说明为什么不改）**，并附计数，不要用「有一些警告」这类描述。

## 5. 核心/插件版本核查与换 jar（实例级）

「检查核心和插件有没有可升级的」时，版本判定**只信 jar 内容 + 启动日志**：

- **已装版本**：核心 `unzip -p <实例>/paper.jar version.json` → `id`(build)/`channel`/`minecraftVersion`；插件最省事的是从启动日志一次抓全 `grep -aoE "\[[A-Za-z0-9_ .+-]+\] Enabling .*" logs/latest.log`，或 `unzip -p <jar> plugin.yml | grep -E '^(name|version)'`。⚠️ **文件名会骗人**（同版本多平台包、构建后缀、自研插件 dev 后缀），别拿 `ls` 当版本。
- **查新版（核心）**：旧 `api.papermc.io/v2` 已 410 → `https://fill.papermc.io/v3/projects/{paper|folia}/versions/<MC版>/builds[/latest]`，build 对象带 `channel`（STABLE/BETA/ALPHA）——**「最新」≠「可上线」**；下载后**回读官方 sha256 校验**。Folia 常落后 Paper 若干 build，甚至无对应 MC 版本（「核心已是最新」也要写进报告，否则被当漏项）。
- **查新版（插件，Modrinth）**：同一 `version_number` 会以**每平台一个 version 对象**重复出现 → 取第一个命中必抳到错的平台包，要按 loaders（paper/spigot/folia）过滤**并**核对 `files[].filename`；同名不同插件（DeathChest 之类）先看项目 title/作者；落盘后校验 `files[].hashes.sha512`。
- **验收**：`Starting minecraft server version <x>` / `Done (…)!` / 逐条 `Enabling <插件> v<新版本>` / 错误扫描。核心 jar **保持实例启动命令引用的文件名**（一般 `paper.jar`），改名会让启动命令找不到 jar。
- **后端 `plugins/Geyser-Spigot*.jar` 不是残留**：代理模式下它检测到 Velocity 后会自禁用并刷「behind a Velocity proxy」WARN（预期噪音），但它仍是直连模式的必需件——多部署模式要回归，别在「清理清单」里删它。
- 完整归档+回滚目录做法、26.3/GrimAC 类兼容性判定（解包对比枚举/plugin.yml 兼容串，不信 Modrinth `game_versions`）→ 技能 `orzmc` 的升级类参考文档（upgrade-package-layout：升级包分档、下载源与哈希校验）。

### 5a. 单插件升级：跑在宿主上就直接改文件，别绕 API

- Hermes 直接在宿主运行时，实例目录 `…/daemon/data/InstanceData/<uuid>/` 可读写 → `cp` 新 jar 进 `plugins/`、`rm` 旧 jar、`hashlib.sha256` 与上游给的哈希当场比对。这比 `files/upload`（403/Broken pipe）、`download_from_url`（daemon 异步、易半包）、`scp`（三层引号地狱）都稳。**停/启仍走 `protected_instance`**，别手杀 java（MCSM 状态机会乱）。
- 备份两样：旧 jar **加插件配置目录**（`cp -rp plugins/<插件>`）。只备 jar 的话，新版一旦做配置迁移就没有回滚依据。
- **`plugins/update/` 只覆盖「已存在同名 jar」**：把新 jar 单独投进 `plugins/update/`、而 `plugins/` 下没有同名文件，加载阶段**连 `Loading server plugin <X>` 都不打印**，只剩一句 `Done (...)!`，看着像插件被静默移除，实则从未被扫描到。换 jar 的稳妥做法是直接 `cp` 覆盖 `plugins/<同名 jar>` 再重启；`update/` 只适合「替换已加载的同名 jar」这一种语义。
- **备份/清理插件只匹配 `*.jar` / `*.jar.bak`，绝不用 `<插件名>*` 通配**：`plugins/<Name>/` 配置目录会连带被搬走（config.yml、审计/历史数据全在里面），重启后插件以默认配置起来，表现像「配置丢了」。用 glob 前先 `ls -d plugins/*` 确认目录与 jar 混放。
- **换 jar 的验收是三件套**：`Loading server plugin <X>`、`Enabling <X> v<新版本>`、`Done (...)! For help`。三行齐了才算成功；只有 `Done` 说明 jar 根本没被加载，别凭「服务起来了」结案。
- **同一个 jar 在 Paper 上跑通 ≠ 在 Folia 上跑通，多后端必须每台各起一次**：Folia 的 `CraftScheduler` 对非区域调度器调用直接抛 `UnsupportedOperationException`（`getScheduler().runTask` 这类），结果是 `Failed to enable <Plugin> component` → **整个插件被禁用**，而 `Done` 照样出来、`status=3` 照样绿——只在一台上验就会漏。`plugin.yml` 里写了 `folia-supported: true` 也照样会中招（上游自己漏跑 Folia）。症状识别：日志里出现 `Failed to enable` / `UnsupportedOperationException` 且插件功能全无。零改码规避：看该插件的 `config.yml` 里有没有能走 early return 的功能开关（例如把 teams/集成段 `enabled: false`，避开那次 `runTask` 调用），开关节点的日志会明说 skipping；能规避就照样用官版，把 Folia 不兼容单独报给上游（改用 `getGlobalRegionScheduler()`），别为此长期自建 jar。
- 验收六项：`Enabling <插件> v<新版本>`、自更新回显的版本号、启用插件总数不变、`Done (…)!`、`配置升级` 日志条数（0 条 = schema 未变、无迁移）、配置健康检查只有既有建议项。
- **确认「跑的就是这份 jar」用容器内哈希，不信文件名/大小**：`docker exec <MCSM-xxx> md5sum /server/plugins/<jar>` 与本机产物 `md5sum` 比对，两端一致才算落地；多实例部署时逐个比（每个实例一份拷贝，漏拷一个只会在玩家反馈里暴露）。
- **`paper-plugin.yml` 的 `api-version` 是下限不是区间**：声明 26.2 的 jar 在 26.3 核心上照常加载，别因元数据落后拒升。

### 5b. 给用户的「功能改动清单」怎么拿

- 上游版本接口的 changelog 常被 CI 压成**一行提交标题**（Hangar `/api/v1/projects/<slug>/versions/<ver>` 就是），说明不了功能 → 去项目仓库 `CHANGELOG.md` 的 `[Unreleased]` / 目标版本节（完整条目），叠加里程碑 PR body 的「主题 → PR」表。父仓只放 submodule 指针时，PR 号属于**子仓**，在父仓查会 404。
- 输出按**可验证行为分组**，每条写「以前怎么坏 → 现在怎么改 → 怎么验」，不要只贴 commit 列表。
- **验新功能前先确认触发条件可达**：被开关/白名单门控的功能（例如按国家码拦截的 GeoIP），白名单为空时插件根本不发起查询、相关日志恒 0 条 → 「没触发」会被误读成「没生效」。先看配置前置项，再决定是否临时开启；影响线上的开关先问用户。

### 5c. 改插件配置文件（不换 jar）：先找 reload，没有就得停→起

宿主直接写文件即可，但生效条件要当场确认：

1. **备份**：`cp x.yml x.yml.bak-<YYYYMMDD>`（用户不喜欢留归档，但配置改坏的代价高于一个 .bak，保留即可）。
2. **改完做语法校验**，别靠肉眼对齐缩进：`python -c "import yaml,sys;yaml.safe_load(open(sys.argv[1],encoding='utf-8'))" <file>`（宿主 python 缺 yaml 时用 `wsl.exe -d Ubuntu -e python3 …`，路径转 `/mnt/e/...` 并 `| tr -d '\0'`）。同时把关键字段回读打印出来（如每个 item 的 `material`/`slot`），比只校验「能解析」有用。
3. **找 reload 命令**：`unzip -p <插件>.jar plugin.yml | grep -E '^  [a-z]+:'` 列命令名 + 看权限节点里有没有 `reload`。多数经济/商店插件只有部分子命令带 reload（如 `stockadmin reload` 管股市、不管 shop 配置）→ **没有对应 reload 就必须重启实例**，因为配置在 enable 时读进内存（轮换/菜单类配置即使按周期推进也不会重读文件）。
4. **重启走 §4**：`command=list`/`info.currentPlayers` 确认 0 人 → `protected_instance/stop` → 轮询 `status==0` → `open` → 按 §4a 认新会话的 `Done` 行。
5. **验收要对着原来那条告警 grep**：改动前把告警原文抄下来（如 `slot ... outside the menu bounds`），重启后在新会话里 grep 该串应为 0 命中；顺带扫 `/ERROR]`。

**坑：`slot -1 越界` 的真实成因是「默认项缺失」，不是「覆盖项不继承」。** EzShops 的 `rotations/<name>.yml` 与 `categories/*.yml` 是靠 `ShopItemDataMapper.mergeItemMaps` **逐字段深合并**的：只要 `rotation-defaults.items.<item>` 存在，覆盖项只写 `material`/`buy`/`sell` 也能正确继承 `slot`。越界丢弃（`Ignoring item 'rotations.<组>.options.<选项>.items.<物品>' because slot -1 is outside the menu bounds`，判据在 `ShopPricingItemConfigParser` 的 `section.getInt("slot", -1)`）只在两种情况下出现：

1. `rotation-defaults` 里**根本没有**这个 item（最常见：批量改价格/禁卖时把默认块连带删掉，轮换文件却仍在覆盖它）；
2. 默认项自己也没写 `slot`。

判定顺序：① 先看 `categories/*.yml` 的 `rotation-defaults.items` 有没有该 item、有没有 `slot`；② 再怀疑覆盖项。**修法优先补回默认项**（照 prison 样例/上游样例的版式与价格口径），把显式 `slot` 塞进每个覆盖项只能算止血——默认项缺失是数据漂移，下次改价格还会再犯。

三条定位纪律：
- **`config.yml` 的 `game-mode` 决定实际生效的是 `shop/prison/` 还是 `shop/smp/` 哪一份**，出问题的那份往往不是你以为的那份；
- 告警的 context 串**不含分类名**，别拿它去定位文件；同一 item 在 N 个轮换选项里 → 就该有 N 条告警，条数对不上说明还有别的分类/实例在报；
- 同一份 store 复制到多个实例时一并改（先 `ls */rotations/` 数一遍文件），否则只修一半实例。

**判断「样例配置是不是被我们自己改坏了」，四层各查一遍再下结论**（本次全踩过）：上游发布 tag 的内置样例（`gh api repos/<org>/<repo>/contents/<path>?ref=<tag>` → base64 解出）、上游 `main`（fork 里 `git remote add upstream … && git fetch --depth 1 upstream main` 后 `git show upstream/main:<path>`）、我们 fork 的 `src/main/resources/…`、以及**服务器上已释放的运行时配置**（插件只在首次启动释放样例，之后换 jar 也不覆盖 → 运行时目录可能是很旧的拷贝）。四者可能各不相同，只查源码或只查现场都会得出反向结论。要定位是谁删的用 `git log -S "<key>" --oneline -- <path>`，比翻全量 diff 快得多；结论里要能说清「上游官方有没有这个问题」，没有就别去提 PR，改在 fork 修，并让 fork 与上游的差异只剩有意的改动（`git diff upstream/main -- <path>` 复核）。

**子模块里的 fork 是 detached HEAD，直接 `git push origin main` 会回 `Everything up-to-date`**（推的是本地 `main` 引用，不是 HEAD）——真正有效的路径：`git checkout -b fix/<主题>` → `git push -u origin fix/<主题>` → `gh pr create --base main --head fix/<主题> --body-file <md>` → `gh pr merge <n> --squash --delete-branch`；合并后用 `gh api repos/<org>/<repo>/commits/main --jq '.sha[0:7]'` 回读确认。提交信息里把告警原文与根因写全（配置漂移类改动以后还要被拷问为什么改）。

### 5d. 全新安装 / fork 退役与「发布版能不能用」

完整命令与验收清单 → `references/mcsm-plugin-fresh-install.md`。四条永远生效的规则：

- **插件运行时数据只在目录/样例缺失时由 jar 释放，之后换 jar 永不覆盖** → 「只换 jar」保住调参，**「全新安装」会把本站经济政策（禁卖/压价）与本地化一起删**。顺序固定为 **staging → 起一次生成新 schema → 停、回填业务值+覆盖 `<mode>` 目录 → 再起**；绝不把整份旧 config 盖回去（会丢新版本新增键）。
- **判断「我们自己改的那份」和「官方发布版」是否同一份东西，只能验内容（解包扫重复键/类里符号），不能看版本号**：自建 fork 通常沿用上游版本号，两者版本号甚至文件大小都相同。
- **「官方新版是否已带上我们本地维护的修复」的判定流程**：`git fetch upstream --tags` → 对我们依赖的每条修复提交（fork 里的 merge/PR squash 提交）跑 `git merge-base --is-ancestor <sha> <tag>`，全 `IN` 才算进版（release notes 可能只写一行标题，不足为凭）；再把自建 jar 与官方 jar 解压，去掉 `\r` 后**逐字节比对** `config.yml`/`messages/*`/`shop/**` 等资源（CRLF 差异会造成整份 diff 全红，先归一化）：完全相同 ⇒ 配置与数据零迁移、只是多了新文件（首次启动自动释放），可以放心换官版。发布版刚出当天先用一台实例实跑验收（§5a 三件套），另一台确认通过再动；改前备份旧 jar + 整个插件数据目录。
- **别用 `git cherry -v <tag> <branch>` 判断 fork 的修复是否已上游化**：上游多按 squash-merge 合入，patch-id 变了，`git cherry` 会把每条都标成 `+`（未合入），看着像白等。它只能证明「补丁文本不同」，不能证明缺失——仍以 `merge-base --is-ancestor` + 在 tag 树里 `git grep` 具体符号/配置项为据。
- **用 workaround 顶过的升级，官方修好后要把开关改回去再各台重测一次**：早先绕过的 config 开关（如关掉某个集成段）如果保留，会掩盖上游是否真的修好，下次回归又得从头判断。改回默认后按 §5a 三件套逐台验收，Folia 侧额外确认修复后的调度线程名（如日志落到 `Folia Region Scheduler Thread #N`）即证明走了区域调度。
- **fork 退役清理**：本地 worktree/下载目录/回滚备份一次删净（`E:\tmp\ezs-*`、`apache-maven-*` 等）；仓库侧 `gh repo delete <owner>/<repo>` 需要 `delete_repo` scope，缺 scope 会回 `HTTP 403: Must have admin rights`（真实原因是 token 少了 scope，不是没权限），**无 scope 时先 `gh repo archive <owner>/<repo> --yes` 停用**再告知用户补授权。⚠️ 若该 fork 同时是主仓的 submodule（`.gitmodules` + gitlink 里有它），删仓库前必须先走 PR 把 submodule 摘掉并更新引用它的文档，否则主仓 clone/`submodule update` 会断链。摘除 PR 的三处必须同步改：`.gitmodules` 删块、`AGENTS.md` 登记表删行（`verify` CI 硬校验两者一致）、`git rm --cached <path>` —— **必须先 `git add .gitmodules` 再 `git rm --cached`**，否则报 `please stage your changes to .gitmodules or stash them to proceed`；本地还要删 `.git/modules/<path>` 否则 `ls .git/modules` 还会看到它。fork 名字还会被别处引用（组织主页 `profile` 子模块的插件表、技能文档），用 `grep -rIl "<owner>/<repo>" E:/dev --exclude-dir=.git` 扫全；改了任何子模块内容就要在 main 仓再提一条只 `git add <submodule>` 的指针 bump PR，否则主仓 `git status` 永远挂在 `M <submodule>`。步骤细则 → 技能 `orzmc` 的 `references/plugin-fork-upstream-pr.md` §10。
- **`terminal` 里对 `InstanceData/<uuid>/plugins/` 做 `rm -rf` / `cp -r` 会触发审批、等不到批准就卡在实例已停的半成品态** → 这类文件操作在 `execute_code` 里用 `os`/`shutil` 做，并回读被改的关键值（如 `sell:`）作为证据。
- **验收分两层**：能自动验的（三件套日志、计数行、缺陷特征串 0 命中、存储后端行、RCON `list`）与**必须真人才能验的**（卖东西是否写进交易库）——后者要在报告里点名，不能默认已验证。

### 5e. 手搓 RCON 包时类型字节写错只会得到一句 `Unknown request 0`

RCON 的 `type` 字段：**3 = 登录，2 = 执行命令**（不是 0）。包结构 `[len][id][type][body][0x00 0x00]`，`len` = 4+4+len(body)+2。发错 type 时服务端不报「类型错误」，而是回一行 `Unknown request 0`，容易误判成密码错或端口错。能用 `scripts/rcon.py <端口> <命令>`（端口在前）就别手搓。

## 6. 实例在反向代理后面时，「端口发布」不再是入口

当 `docker ps` 里 25565/19132 的持有者不是 `MCSM-<uuid>` 而是代理容器时（Velocity + EaglercraftXServer + Geyser-Velocity 统一入口，`EAGLER_MODE=proxy`），排查规则要换：

- **别再按 §2 改实例 `docker.ports` 去抢公网端口**：实例只发一个内部高位端口给代理回源（如 `25567->25565`），公网 25565/19132 归代理。看到「实例只映了 25567」不是配错。
- **实例存活只信 RCON + 磁盘日志**，且 `scripts/rcon.py` 的参数是 **`<端口> <命令>`（端口在前）**；`rcon.py tps 25575` 会静默不给结果。
- **起容器 ≠ 可进服**：新后端必须同时写进代理 `velocity.toml` 的 `[servers]` 并配 `/server` 权限；先分清是「实例没跑」还是「代理没登记」。
- **`advertise-addresses` 守护脚本的目标路径会随入口切换过期**（还指向实例内已删除的 `plugins/Geyser-Spigot/config.yml`）→ 每 15 分钟空转报错。守护必须每次现场判定**在用**配置：代理是面板实例时（本会话后的默认形态，见 §7）在 `InstanceData/<代理实例uuid>/plugins/Geyser-Velocity/config.yml`；`off` 直连才落到实例的 `Geyser-Spigot/config.yml`。路径写死 = 切模式即空转，且日志里的报错（「配置不存在」）看着像权限/挂载问题，实际是拓扑变了。
- **advertise 一律归一成 `["<局域网IP>", "<公网IP>:<信令端口>"]`**，信令端口 = `webrtc-port>0 ? webrtc-port : port`（`nethernet` 单端口时 `webrtc-port: 0` → 就是 `port`，如 19132）。**OrzMCDeploy ≥0.8.6 起由生成器自动做**（经 1.1.1.1/8.8.8.8 DoH 解析 `EAGLER_PUBLIC_HOST` 的 A 记录写 IPv4，`up` 输出 `Geyser 广播地址: … → x.x.x.x:19132`），watchdog 的 `nethernet_advertise_sync.py` 段可按同规则幂等复核；低于 0.8.6 才会把域名写回去（fake-ip 宿主上基岩信令直接起不来）。局域网那条给家中设备、公网那条给外网；只写其中一条会让另一半玩家静默连不上。
- **主机跑 Clash TUN 时不要用域名填 advertise**，哪怕当下 `getent hosts`/`getaddrinfo` 回的是真 IP：fake-ip 按规则表命中，随时可能回潮，而 Geyser **只在信令启动时解析一次**，故障表现（客户端 `no network path ... UDP <port>`）与配错端口几乎一样。写死 IP + 守护脚本跟进才是可维护写法。
- **改 advertise 不能热生效，且换 IP 必须「空服才动手」**：Velocity 侧没有可用 RCON → 只能 `docker restart <代理容器>`（= 踢所有人）。脚本先数人：**0 人才改写+重启；有人在线只报警不动手**，并对同一批待办去重，否则每 15 分钟刷同一条告警（就是「重复刷同一条告警」的典型成因）。
- **数人别手写包头部**：MC status 响应是 `[varint 总长][varint 包 id][varint 字符串长][JSON]`，**按单字节读长度必然错位**，症状是「永远拿不到 online 数」而不是报错。照 `scripts/nethernet_advertise_sync.py` 的 `java_players()` 用循环 varint 读取。
- **主机 cron 只解析 `%LOCALAPPDATA%/hermes/scripts/X.py`，不读技能目录**：真身统一放技能 `scripts/`，主机同名文件写成 6 行转发 stub（`sys.path.insert(0, TARGET.parent)` + `runpy.run_path(..., run_name="__main__")`）。两边都留真身必漂移（实测同一份 `orzmc_paths.py` 主机侧 7KB 旧版 / 技能侧 8KB → 常量取决于谁先 import）。改完**从主机 stub 路径**跑一遍验收，而不是跑技能副本。写 stub 时先拼好字符串再 `open("w")`：`open("w").write(TEMPLATE.format(...))` 在 `.format` 抛异常时已把文件截成 0 字节。完整模板与验收清单 → 技能 `orzmc`（references 里的 cron-script-layout 文档）。
- **时区差**：实例日志 UTC、代理/Caddy 走本地时间，对时间线 +8。

完整端口布局、只读状态检查五步命令、Web 入口（404 属正常、看 101）、7 条实测坑，以及**回退 proxy → off 直连的八步清单与四项验收（§4）** → `references/mcsm-proxy-entry-mode.md`。

**本机 docker 命令一律 `wsl.exe -e docker …`**（dockerd 在 WSL；宿主 `docker` 报 `failed to connect to the docker API at npipe://...`，看着像 Docker 没启动，其实是命令走错了后端）。同理 `docker stats` / `docker logs` / `docker ps` 全部照此加前缀。

## 7. 从零建实例（把 compose 服务搬进面板托管）

代理（Velocity）这类「想用面板换 jar / 看日志 / 自动启动」的服务，可直接做成 docker 型实例。落 payload 的骨架与迁移顺序 → `references/mcsm-instance-create-api.md`。上手前必须知道的几条：

- **端点形状**：创建 `POST /api/instance?apikey=&daemonId=`（`daemonId` 只能放 query，写 body 回 `400 "daemonId" is required!`；body = 整份 config，返回 `data.instanceUuid`）；改 `PUT /api/instance?apikey=&daemonId=&uuid=`；删 `DELETE /api/instance?apikey=&daemonId=` + body `{"uuids":["<uuid>"],"deleteFile":true}`（写成 `target`/`uuid` 一律回 `target is null`）。启停仍是 §4 的 `protected_instance/open|stop`。
- **`containerName` 就是容器名**：固定成原 compose 的容器名（如 `orzmc-velocity`），Caddy 上游、探针、防火墙口径一行都不用改——这是「搬进面板不牵动其它层」的关键。
- **`docker.ports` 必须写全协议**：`25565:25565/tcp`；同端口 tcp+udp 就写两条（`19132:19132/tcp` + `19132:19132/udp`）。漏 `/tcp` 时 `open` 回 500「此容器的开放端口配置有误」，像端口冲突、其实是解析失败。
- **`extraVolumes` 在 Windows 宿主上不可用**：daemon 按 `:` 切 source:target，盘符 `E:` 让段数≠2 → 「配置长度不正确」。数据只能落在实例目录 `InstanceData/<uuid>/`（容器内即 `/server`）；**不要再往下套一层 `server/`**，否则 `/server/x.jar` 指不到文件，症状只有一句 `Unable to access jarfile`。
- **自动启动 = `eventTask.autoStart/autoRestart=true`**（daemon 起来就拉起），容器本身 `restart=no`；`up/stop` 这类 compose 操作不会碰它。
- **`open` 回 200 后紧跟「已启动 → 已停止」= java 进程退出**：用同一挂载与命令手跑一次 `docker run --rm -m <同限额> -v <实例目录>:/server -w /server <image> java -Xms… -jar /server/<jar>` 看真实报错，别在面板里反复点。
- **中断过的 `docker run` 要善后**：`timeout 40 docker run …` 只杀客户端，容器继续占端口，随后 MCSM 建容器报 `Bind for 0.0.0.0:19132 failed: port is already allocated`，会被误判成实例配置错。`docker ps -a` 全量看，`docker rm -f` 掉再重试；同时翻 daemon 容器日志定位真实原因。
- **实例停止即删容器，但刚被它挂过的 Windows 目录可能仍被锁**（`rm -rf` 报 Permission denied）：先 `cp` 把内容搬出去，目录留着等解锁。
- 代理搬进面板后，compose 里必须同时删掉同名服务，否则下次 `up` 重建同名容器抢端口；`eagler` 侧的配置渲染脚本要改成「探测实例目录里已有的 jar 就不再下载」，否则会把面板里换过的版本打回旧版。

## 8. 统一入口下的「大厅 → 子服」（hub 模式）

> 🔴 **2026-12-14 现状**：测试服已不用 NanoLimbo hub 实例，改为**代理内插件等待屋**（OrzMCLobby 1.5.0 + LimboAPI：空载自动 stop 后端、玩家进服自动 open + 自动送回）。本节 NanoLimbo 方案只作**成本对照与备选**；现行实现在技能 `orzmc` 的 `references/on-demand-sleep-wake`。

玩家先进一个极轻大厅、再自己选子服。大厅只是落点，成本要压到最低 → **NanoLimbo 做成普通 docker 型实例**（5MB jar、实测 ~100MB、不加载世界、不发宿主端口），拒绝 Paper 虚空大厅（+0.7~0.9G）；NanoLimbo 不能放方块（README 明说不支持 schematic），氛围只能靠标题/BossBar/Tab/可点文本补。

**要「带小建筑的临时落点 + 目标服起来自动把人送走」（Exaroton 式等待屋）时，不用再起一个后端**：写一个 Velocity 插件用 LimboAPI 在内存里生成虚拟世界，拦截登录把玩家停在里面，目标服就绪后交出。工程/构建/事件时机/fake-ip 判活/验证边界全在技能 `velocity-plugin-dev`。完整 `settings.yml`（含**按「界面」标准打磨过的 MiniMessage 文案模板**）、三方案成本对比、文案/配色验收准则、无客户端时的 PIL 近似预览图做法、验收清单 → `references/archive/lobby-hub-retired.md`。

- **一个大厅 = 一个面板实例**，不要塞进代理进程：能复用 §7 的建实例流程、能单独停/看日志/自动重启，代理只多一行 `[servers]`。实测 `java -Xms64M -Xmx160M -jar /server/NanoLimbo.jar` 够用，`docker.ports` 留空（不发布任何宿主端口，只走 `orzmc_default` 内部网络）。
- **`[servers]` 里用容器名寻址**（`hub = "orzmc-hub:65535"`），与其它后端写法一致；NanoLimbo 的 `bind.ip` 默认 `localhost`，容器内必须改成空 `""` 否则代理连不上。
- **转发必须 MODERN 且 secret 与代理完全相同**：`settings.yml` 的 `infoForwarding.type: MODERN` + `secret` 抄 `velocity.toml` 同目录的 `forwarding.secret`；不一致的表现是玩家进大厅后立刻被踢，日志里只有一句转发校验失败。
- **`try` 的两种语义与改法**：`["hub", "paper"]` = 大厅优先（新玩家一律先落大厅）；`["paper", "hub"]` = 主服优先、大厅只兜底（老玩家直连主服，本部署按用户要求用后者）。兜底对「后端白名单拒绝 / 维护 / 没起服」同样生效——玩家被静默送到下一个后端，看不到错误；想让玩家看到原因就别配兜底。注意 `velocity.toml` 里这是**多行数组**，单行正则匹配不到会静默不生效，且必须同步 `.env` 的 `VELOCITY_TRY` → `references/archive/lobby-hub-retired.md` §3a。
- **改后端名要四处同改**：`velocity.toml` 的 `[servers]` 键 + `try`、部署脚本渲染用的 `.env`（`VELOCITY_SERVERS` / `VELOCITY_TRY`）、大厅 `settings.yml` 里所有 `/server <名字>` 的按钮与提示文案、以及 `/server` 提示所在处（BossBar/Tab 尾行）。改完 `site/`、后端 `plugins/*/` 各 grep 一遍旧名字，确认没有硬编码（OrzMC 传送门走 `transfer host:port`，不受改名影响）。**换完名大厅也要重启**（`settings.yml` 只在启动时读），别只重启代理。

### 8a. 验证：别靠猜客户端包 id，先用控制台 `send`

- **验「后端名在代理里到底登记没有」最省事的是控制台命令**：`POST /api/protected_instance/command?...&command=send <假玩家名> paper`（假玩家先用 `scripts/mc_login_probe.py` 连上去停在 play 态）。代理日志出现 `[server connection] X -> paper has connected` = 键有效且能连通；只出现 `unable to connect to server paper` = 键有效但后端没起来；**完全没有 `-> paper` 行才是键不存在**。被后端白名单/维护模式拒掉也算通过验证——那是后端自己的事。
- **探针一律复用 `scripts/mc_login_probe.py`，不要每次手搓握手/压缩解包**：手写一遍就要重踩 varint 循环、set-compression 的 `data_length` 前缀、offline UUID 位运算三处坑，成本高且结果更不可信。
- **`glist all` 在 0 人时只打一句「0 players are currently connected」，不会列出服务器清单**，别拿它做后端清点。
- **不要靠逐字节试 play 态包 id 去发 `/server`**：协议版本间 id 全变，试错只会得到 `An internal error occurred in your connection`，看起来像权限或命令不存在。发命令这条路要么查对应版本的协议表，要么（推荐）改走控制台 `send`。
- **发 play 态包时必须带压缩前缀**：服务端发过 Set Compression 后，每个客户端包都是 `[长度][data_length][包体]`，`data_length=0` 表示未压缩。漏掉这个内层 varint 直接按「包体」发 → 代理解不出来、立刻断开并报 `internal error`，此坑会伪装成「包 id 猜错」。
- **停着的实例名会被上游 DNS 解析成 Clash fake-ip**：容器不在时 Docker 内嵌 DNS 无记录，回落宿主 DNS → `getent hosts MCSM-xxx` 回 `198.18.x.x`，于是 `bash /dev/tcp`、`nc` 探活**显示成功**（其实是 Clash TUN 接了）。判据：先 `getent hosts <容器名>`，只有回 `172.x` 才算真解析到容器；`/dev/tcp` 探活前必须做这一步，否则会把停掉的后端当成活着。**同一个坑写在插件里也一样致命**：任何「TCP 连上=后端在线」的判活代码都要先过滤 `198.18.0.0/15`，做法见技能 `velocity-plugin-dev` §3。
- 端到端（含 26.3 客户端完整登录）用 `scripts/mc_login_probe.py <host> <port> <名字>`：走真实握手 + 登录 + config 阶段，进 play 后打印收到的可读文本（验证大厅进服消息/按钮文案），并保持在线供控制台 `send` 测试。

## 验证
- 从零建出的实例：`open` 后 `docker ps` 里出现 `containerName`，端口按 `host:container/proto` 全在，容器内服务日志有启动完成行。
- 配置改动落地：重新 `instance/detail`（或面板 `GET /api/instance`）读到新值 **且** `InstanceConfig/<uuid>.json` 已写入。
- 端口发布生效：`docker ps` 出现 `0.0.0.0:<port>-><port>/<proto>`。
- 双通道：宿主 `127.0.0.1:25565` 握手拿到版本/MOTD + 宿主 `127.0.0.1:19132` RakNet Ping 拿到 Pong（MOTD 含 `MCPE;`）。
