# Geyser both 模式的端口矩阵（Docker/NAT 环境）

Geyser 2.x 内置 NetherNet 后，`transport: both` 让**新旧基岩客户端同时进同一个 Java 服**。代价是多占一个 UDP，并且主端口要同时吃 TCP 与 UDP。

## 端口分工

| 用途 | 配置项 | 协议 | 宿主是否要发布 |
|:--|:--|:--|:--|
| RakNet（老客户端） | `bedrock.port`（容器内） | UDP | ✅ |
| NetherNet 信令（新客户端先连这个） | 同 `bedrock.port` | TCP | ✅ |
| NetherNet 游戏流量（WebRTC） | `bedrock.webrtc-port` | UDP | ✅；`both` 时必须 **≠** `bedrock.port`，纯 `nethernet` 可写 `0` 与主端口共用同号 |
| Java | 实例的 `25565` 映射 | TCP | ✅ |

```yaml
bedrock:
  port: 19132            # 容器内
  webrtc-port: 19134     # both 模式必填，另一个空闲 UDP
  transport: both        # raknet(默认) | nethernet | both
  clone-remote-port: false   # true 与内置信令冲突（TCP 被 Java 占了）
  signaling:
    mode: builtin
    builtin:
      advertise-addresses: ["<公网IP>:<宿主 webrtc 端口>"]
```

## Docker 映射示例（一个实例）

```
25565:25565/tcp
19132:19132/udp   # RakNet
19132:19132/tcp   # 信令
19134:19134/udp   # WebRTC（宿主端口与 advertise 里写的必须一致）
```

多实例共存时，第 N 个实例的宿主端口整体平移（如 19133/19135），但**容器内 `webrtc-port` 要与宿主端口号一致**，否则信令广告出去的端口与 NAT 映射对不上。

## 必须写 advertise-addresses 的原因

内置信令默认广告自己看到的本地地址。容器里那是 `172.x`，Docker NAT 后宿主端口也可能不同 → 客户端拿到不可达 endpoint，症状是**服务器列表能刷出来（信令通了），点进去连不上**。写成 `公网IP:宿主端口` 才能直连。

两条硬事实（源码级）：
- **只能写数字 IP 字面量，不能写域名**：`EndpointAddress.parseEndpoint` 对域名直接抛 `Expected a numeric IP address` / `Expected an IP literal, IPv4:port or [IPv6]:port`。留空也不行：留空时取 `bedrock.address`，容器里就是 `172.x`。
- 所以公网 IP 动态时**没有「不写 IP」的 builtin 办法**（除非改用外部信令 Warden/NXS，玩家地址就变成服务商给的）。可行解是自动化：DoH 查动态域名的 A 记录 → 变了就改写 `advertise-addresses` → 发 `geyser reload`（**只重载 Geyser，不踢 Java 玩家**，不要重启整个实例）。现成脚本：`scripts/nethernet_advertise_sync.py`（顶部改 `DOMAIN`/`INSTANCES`/`MCSM_DIR`/`PANEL`，先 `--dry -v` 再挂 cron 每 15 分钟）。

## 验证顺序

1. 容器内/宿主 `127.0.0.1`：RakNet Ping 收 `0x1c` Pong；TCP 能握手并返回任意 HTTP 状态（`GET /` 回 404 属正常）。
   **信令是否活着最快的判据**：`curl -s http://127.0.0.1:<信令端口>/v1/join` → 200 + `{"name":"Geyser","protocol":2193,"transportLayer":2,...}`；`POST /v1/join` 回 405 正常（只收 GET）。
2. `docker ps` 确认四条映射都在，且是 `0.0.0.0:` 而非仅 `127.0.0.1:`；WSL 侧再核一遍监听：`wsl -d <distro> -- ss -ltnp | grep 1913`（Windows `netstat` 看不到 Docker Desktop 的监听是正常的，别据此判定没在听）。
3. 外部 TCP 验证**首选 portchecker.io**（可指定任意端口）：
   `curl -s -X POST https://portchecker.io/api/v1/query -H 'Content-Type: application/json' -d '{"host":"<IP>","ports":[19132,19133,25565],"timeout":4}'` → `check[].status:true` 才算放通。
   两个反例：`api.codetabs.com/v1/proxy` / `api.allorigins.win` 对非标准端口一律回 `error code: 522`（它们自身出站限制）= **假阴性**；`check-host.net` 现在大量返回 `null`（连已知可达的 25565 也是 null）= 不可用，别把 `null` 当通或不通。
   本机 Clash TUN 下对公网 IP 的 TCP 探测会假阳性（TUN 本地接管握手，甚至假 404）。
4. 真实验收只认 **26.40+ 基岩客户端实连**（老客户端另测一次，确认 `both` 没打断 RakNet）。

> **证书纪律（客户端硬行为，抓包实证）**：填**纯 IP** 时客户端允许降级明文 HTTP，首连弹一次「信任此服务器」(TOFU)，点信任即进服；填**域名**时强制 TLS（`0x16 0x03 01` ClientHello、带 SNI 与 `ALPN=h2, http/1.1`），明文信令无法应答并立即 FIN → 玩家卡「加载延迟」且**服务端一行日志都没有**。
>
> | 玩家填的地址 | 需要证书 | 说明 |
> |:--|:--:|:--|
> | `IP:端口` | 不要 | TOFU 弹窗一次，之后正常；实测全链路可进服 |
> | `域名:端口` | 要 | 必须在该端口终止 TLS，且是客户端信任的**公共 CA** 证书；Cloudflare Origin 证书、自签均验不过 |
>
> 为什么 RakNet 不用证书而 NetherNet 要：RakNet 是裸 UDP，身份靠进服后的 Xbox 登录链；NetherNet 的服务器地址是**服务器在信令里告诉客户端的**，明文可被中间人改写 candidate → 引导进伪造服。所以结论是「用域名就必须配，用纯 IP 可以不配」。
>
> 路由器端口转发只解决**可达性**，不解决**可鉴别性**；Cloudflare / Tunnel 只代理标准 HTTP(S) 端口，19132/19134 到不了 CF 边缘，不能替信令做 HTTPS。要域名可用又不想自管证书，只剩外部信令（Warden/NXS），代价是玩家地址变成服务商域名。

## 纯 NetherNet 模式：端口能收敛成一个号

`webrtc-port: 0` 表示与 `bedrock.port` 同号（config 注释 + 源码 `webrtcPort = webrtcPort == 0 ? bedrock.port : webrtcPort`）；「必须用不同端口」的校验**只在 `transport` 含 raknet 时**才触发。

- 纯 `nethernet` + `webrtc-port: 0` ⇒ 只需 **TCP+UDP 同一个端口号**（19132），少一条 UDP 转发、少一条防火墙规则；`both` 则是 2 个端口号 3 条规则。
- 同端口模式下 `advertise-addresses` 可只写 `["<公网IP>"]`，省略端口时取 NetherNet 的 UDP 端口。
- 启动日志判据：`Built-in signaling started on http://0.0.0.0:19132` 后面**没有** `with NetherNet on UDP port 19134` ⇒ 同端口模式；同时不再出现 `Started Geyser on …` ⇒ RakNet 已关。
- 切到纯 nethernet 后 RakNet Ping 应当 `TIMEOUT`——这是「RakNet 真的关了」的证据，不是故障。

## 判定一次基岩登录走的是哪条传输

日志只打 `Player connected with username X (2193)`，**不含传输层信息**。看线程名：`GeyserServerChild-<n>-<n>` 这个线程名只在 `RaknetServer.class` 里定义 ⇒ 该会话走 RakNet；NetherNet 会话不会出现它。排查「新客户端到底有没有用 NetherNet」时先看这一条，比猜端口快。

## 新客户端卡「加载延迟 / 正在连接」的分层排障

1. `GET /v1/join` 回 200 ⇒ 信令活着。此时客户端仍失败，说明它没走到或没走通信令，别再动路由器。
2. 抓入站连接，区分「客户端没发信令」和「发了但卡在 WebRTC」：
   ```bash
   docker exec <容器> sh -c 'cat /proc/net/tcp /proc/net/tcp6 | awk "{print \$2,\$3,\$4}"'   # 19132 = 0x4ABC
   ```
   本地/远端字段出现 `:4ABC` 即有连接；用 2s 间隔循环跑 3-4 分钟覆盖用户重试窗口。
3. `/proc/net/tcp` 轮询会漏短连接（2s 间隔实测 0 命中）→ 抓证据用容器内 tcpdump：
   ```bash
   docker exec <容器> tcpdump -A -s0 -i any -n -l 'tcp port <信令端口>'
   ```
   出现 `0x16 0x03 0x01` + `SNI=<域名>` + `ALPN=h2, http/1.1`、紧接着服务器 `Flags [F.]` ⇒ **客户端在说 TLS，而内置信令只会说明文 HTTP**：域名入口必须配 HTTPS，或让玩家改用纯 IP。此时服务端零日志是**正常现象，不代表流量没到**——「没日志」不能当作「客户端没连」的证据。
4. 要看更多细节：`debug-mode: true` + `geyser reload`（重载即可，不必重启整个实例）。
5. 应用 Geyser 配置改动一律走 **RCON `geyser reload`**（秒级，只踢在线基岩玩家，Java 玩家不受影响）；容器内没装 `mcrcon` 属正常，python3 socket 手写即可（长度/i32/类型/i32/正文/双 NUL，响应可能分包）。⚠️ `docker restart` 因审批或超时失败时不要反复重试，直接走 RCON 或面板。

## 版本行为（实测）

- 26.40+ 客户端支持 NetherNet，但 **26.4x/26.5x 仍默认 RakNet**：`both` 模式下 26.52 客户端稳定走 RakNet（线程名可证）。
- **26.52 客户端在纯 nethernet 模式「加载延迟」的根因已定位**：当时用的是**域名**入口，客户端对域名强制 TLS，明文信令收到 ClientHello 后直接 FIN，所以服务端看不到任何可见连接/日志——不是版本不兼容。同一实例改用**纯 IP** 后立刻弹「信任此服务器」，点信任即进服（`GET /v1/join` 200 → `POST /v1/join/<id>` 200 返回 SDP → UDP DTLS 建立）。判据：**卡加载延迟 + 服务端无日志 ⇒ 先怀疑域名，别怀疑端口/防火墙**。
- 纪律：生产服切纯 nethernet 前，必须用 **26.60+** 客户端实连通过再动手；未验证前保持 `both`。临时切纯 nethernet 做实验时，记得备份原配置并在测试后切回。
