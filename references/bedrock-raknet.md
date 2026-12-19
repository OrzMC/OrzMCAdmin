# 基岩版 Geyser (RakNet UDP) 连通性诊断

> 2026-12-19 从独立技能 `devops/bedrock-raknet-diagnosis` 合并入 orzmc；诊断脚本见 `scripts/bedrock/`。

排查 Minecraft 基岩版入口连不上时用。诊断脚本在 `skills/gaming/orzmc/scripts/bedrock\`（含 `bedrock_host_check.sh`、`bedrock_host_check.ps1`、`基岩诊断脚本_使用说明.md`）。

## 核心认知
- 基岩版走 **UDP**（RakNet 协议），TCP 通 ≠ UDP 通
- RakNet Unconnected Ping: `0x01` + time(8B BE) + magic(16B) + clientGUID(8B BE)，期待 `0x1c` Pong 响应
- magic = `00 ff ff 00 fe fe fe fe fd fd fd fd 12 34 56 78`

## 第一步：先证明「连的地址」是对的，再碰服务器

客户端的连接错误（如 `InitialConnection-149`）在「域名指错」和「服务根本没起」两种情况下**一模一样**。跳过这一步会白查几小时。

1. `grep -rn '<域名>' <部署目录>` —— **部署配置里不存在的域名，不许拿去让用户测**。凭上下文记忆复述的地址必须现场核。
2. 逐跳看解析链：`nslookup <域名> 1.1.1.1`，跟家宽实际公网 IP 对比（本机 Clash TUN 会污染 DNS，见下节 DoH 方法）。
3. **查该记录是否被 CDN 代理**（Cloudflare 橙云 / `proxied=true`）。典型陷阱：zone 里有一条 `*.example.com → <id>.cfargotunnel.com proxied=true` 的通配符，任何没显式定义的三级域名都会静默走 Cloudflare，而 **CF 只转发 HTTP(S)，游戏端口全部到不了**，同时服务端每条检查都是绿的。查法：CF API `/zones/<zid>/dns_records?per_page=100`，同时看 `proxied` 与 `created_on`（判断是不是早期 tunnel 时代遗留）。
4. 改 DNS 前先确认这条记录有没有通配符兜底、是谁建的。**给用户加一条他方案里不存在的记录 = 引入计划外变更**；宁可让他换用已有的灰云（直连）域名或直连 IP。

## 第三种「连不上」：Geyser 启动前必须能访问 443

`InitialConnection-149` 在「域名指错」「服务没起」「服务起了但端口不通」三种情况下长得一模一样。Geyser 是第三种里最容易误判的：它**启动时必须拉 discovery data**（`api.minecraftservices.com:443`），拉不到就直接放弃，**19132 根本不会监听**——客户端看到「连不上」，服务端看到的是插件加载失败，于是端口/防火墙/路由器怎么查都是通的。

判据只在容器日志里。正常启动必须出现两行：
```
Built-in signaling started on http://0.0.0.0:<port>
Done (N.NNNs)! Run /geyser help for help!
```
只有 `Geyser failed to start` / HttpsClient 超时 = 出网问题，别去查端口映射。

出网自检必须在**同一个容器**里做，宿主通不代表容器通：
```bash
docker exec <代理容器> sh -c 'timeout 8 bash -c "echo > /dev/tcp/223.5.5.5/443" && echo OK || echo FAIL'
docker run --rm --network host <同一镜像> bash -c 'timeout 8 bash -c "echo > /dev/tcp/223.5.5.5/443" && echo OK || echo FAIL'
```
第二个 OK、第一个 FAIL ⇒ 容器出网不通，但**别直接改 `--network host`**：先在 WSL 里打 `ip rule | grep -E 'lookup 101|sport'`——若出现 `from all ipproto tcp sport <已发布端口> lookup 101`（表 101 没有 docker 网桥网段），真因就是这个策略路由，`ip rule add priority 89 to 172.16.0.0/12 lookup main` 即可让 bridge 出网恢复、容器名与端口发布全部保持原样。实测修完同一容器内 `api.minecraftservices.com:443` 立即 OK、Geyser 的 `Unable to fetch discovery data` 消失。改 host 是退路：容器名解析失效、上游全改 `127.0.0.1:<port>`、端口要重排。完整判据见技能 `network-connectivity-diagnosis`（mirrored 出网一节及其 references 的 `wsl-mirrored-network-instability.md` §5.0）。

配套两条：**ICMP 不能当判据**（容器 ping 网关全 FAIL 而 TCP 正常是常态），**超时 ≠ 拒绝**（`curl` 用 `-w 'code=%{http_code} err=%{errormsg}'` 把两者分开报）。

## 探测手法：必须能区分「没人听」与「听了但拒答」

- **`/proc/net/{tcp,tcp6,udp,udp6}` 的端口列是大写十六进制**（19132 = `4ABC`）。`grep ':4abc'` 永远 0 命中，会得出「没有监听」的假结论。用 `grep -i`，且 **tcp / tcp6 / udp / udp6 分文件统计**——`/proc/net/tcp` 与 `tcp6` 是两套独立 socket 表。
- **别用 `/dev/tcp` 空连接当存活判据**：Geyser 的 built-in signaling 对非 HTTP 连接直接关，`/dev/tcp` 成功或失败都不说明服务好坏。用 `curl -sS -o /dev/null -w 'code=%{http_code} err=%{errormsg}'`，把「超时」与「连不上」分开报。
- **分层收敛，一层一层排除**：同网络兄弟容器 → 容器 IP → 宿主 LAN IP → 公网。兄弟容器 `docker exec <proxy> wget -qO- -T4 http://<容器IP>:<port>/` 拿到任何 HTTP 应答（**404 也算通**）= 应用层健康；此时代理通而宿主不通，才是「端口发布/转发层」的问题；两层都不通就是应用没起，别去动防火墙。
- **全套端口同时失效（含之前好用的、非本服务的端口）⇒ 先怀疑 WSL VM 卡死**（`vmmemWSL` 打满 / dockerd 发布状态坏了），不要修端口发布。

## Geyser `transport: nethernet` 的端口形态

- 19132 上跑的是**两件不同的事**：TCP = built-in signaling（日志只有 `Built-in signaling started on http://0.0.0.0:19132`）；UDP = WebRTC 媒体，端口取自 `webrtc-port`（`0` = 复用 `port`）。
- 所以 `/proc/net/udp{,6}` 里看不到常驻 19132 监听，**不能单独作为故障证据**（媒体 socket 可能按需创建）。要定性必须有**真实基岩客户端**打进来，并在它连接的那一刻同时抓 `/proc/net/udp{,6}`、`docker logs` 与 `tcpdump -i any port 19132`。没有这段现场证据就说「UDP 没监听」，是把假设当结论。

## 已修复的脚本 bug（2026-08-15）
1. **bash 版握手静默失败**：`command -v python3` 优先选中 `C:\Users\WangA\AppData\Local\Microsoft\WindowsApps\python3` = **Microsoft Store 占位 stub**（AppInstallerPythonRedirector.exe），运行无输出即退出 → `OUT=` 空 → 误报 FAIL。修复：`find_real_python()` 跳过 `*WindowsApps*` 路径，并验证 `python -c 'import sys'` 能跑。真实解释器是 `python` (3.10.4)。
2. **bash 版 `ignored null byte` 警告**：第 60 行 `MAGIC=$(printf '\x00...')` 含 NUL 触发警告，且该变量从未被使用（python 内硬编码 magic）→ 直接删除。
3. **bash 版本机模式 Traceback 泄漏**：握手失败时 python 报 `ConnectionResetError` 未捕获 → 加 `except OSError as e: print(f"SOCKET_ERROR|{e}")`。
4. **PS 版 ParserError（编码+语法）**：① `.ps1` 是 UTF-8，PS 5.1 按 ANSI 读中文乱码 → **加 UTF-8 BOM**（`ef bb bf` 文件头）；② 第 91 行 `$HostAddr:$Port` 中 `$Var:` 被当驱动器解析 → 改 `${HostAddr}:${Port}`。乱码仅在 git-bash 终端显示层（GBK 显示 UTF-8），文件本身 UTF-8 正确，**用 pwsh 7 跑 + 重定向到文件再读**最干净。
5. **PS 版 MOTD 为空**：原解析 `data[32]<<8|data[33]` 读错偏移（得到 0/30720）。Geyser Pong 响应 **MOTD 从 offset 34 一直到包尾（UTF-8）**，无可靠长度字段 → 改为 `$data[34..]` 全部剩余字节 + `[Text.Encoding]::UTF8.GetString`。bash 版同步改为 `data[34:].decode('utf-8')`。
6. **bash 版进程检查可移植性增强（2026-08-15）**：原用 `pgrep -f -i`，但本机 MSYS git-bash **无 pgrep**（实测 `command -v pgrep` 空）。改为跨平台 `find_proc()`：有 pgrep 用 `pgrep -f -i`，否则回退 `ps aux || ps -ef`，再由 `ps_lines()` 统一 `grep -i -E` 匹配 + 过滤 `grep -i` 自身。兼容 busybox/精简 Linux/MSYS。已用"匹配 bash 进程"验证回退路径真实有效（pgrep 不可用机器上仍能查到进程）。

   **⚠️ 后续修正（用户反馈，更重要）**：v1.1 最终版废弃了"pgrep 输出做二次 grep"的写法。因为 **pgrep 只输出 pid 数字**，`ps_lines()` 再对 pid 做 `grep -E "paper.*jar"` 文本匹配永远匹配不到进程名 → 误报"未找到"。macOS/BSD 的 `pgrep -af` 同样只给 pid（不支持 `-a` 输出命令行）。**正确做法**：进程匹配**统一走 `ps aux || ps -ef` + `grep -i -E`**（ps 输出含完整命令行），pgrep 仅作快速存在性判断、不参与输出匹配。这是通用教训：**别对 pid 数字做进程名 grep**。

## 跨设备依赖审计（评估结论）
- **bash 版**：必需 bash(+`[[ ]]`)、握手需 python(有降级 SKIP)、端口用 ss/netstat(二选一)、进程 pgrep/ps(已做双回退)；其余 grep/sed/cut/head/tr 均 POSIX。
- **PS 版**：纯 Windows 自带（PowerShell 5.1+、netstat、tasklist、Get-NetFirewallRule 需管理员已降级），跨 Windows 兼容好；**文件须保持 UTF-8 BOM**。
- 双轨设计（bash→Linux/macOS, PS→Windows）合理，薄弱点是降级路径质量而非跑不起来。

## 本机关键坑：Clash TUN 劫持 UDP
- 本机装 Clash (clash-verge-service + verge-mihomo) 的 **TUN 模式**，虚拟网卡 `198.18.x.x`
- **所有公网 UDP 出站被劫持**：连 8.8.8.8:53、223.5.5.5:123、任何公网 UDP 全部超时
- **局域网 UDP 不受影响**（到 {LAN_IP} 直连正常）
- **DNS 也被劫持**：nslookup 任何域名返回 198.18.x.x 假 IP → 用 **DoH 拿真实 IP**：
  ```python
  import urllib.request, json
  data = json.loads(urllib.request.urlopen(
      urllib.request.Request("https://223.5.5.5/resolve?name=DOMAIN&type=A",
          headers={'Accept':'application/dns-json'}), timeout=5).read())
  # Answer[].data 是真实 IP
  ```
  阿里云 223.5.5.5 DoH 实测可用（1.1.1.1 被代理 SSL 干扰 EOF）。

## 实测结论（2026-08-15）
- 内网 `{LAN_IP}:19132` **PASS**，MOTD = `qMCPE;PaperMC Server | welcome;2168;26.40;0;60;17568164528665596947;Another Geyser server.;Survival;1;19132;19132;`
- 域名 `{SERVER_HOST}` 真实公网 IP = **218.79.67.66**（DoH 取得），但公网各端口超时——受本机 Clash UDP 劫持影响，**不能据此判定服务器不可达**；须在免代理环境或手机基岩客户端验证。

## 验证脚本是否真的在握手（不靠脚本自报）
用直接 python socket 发 RakNet ping 到目标端口，看是否收到 `0x1c`：
```python
import socket,struct,time
magic=bytes([0x00,0xff,0xff,0x00,0xfe,0xfe,0xfe,0xfe,0xfd,0xfd,0xfd,0xfd,0x12,0x34,0x56,0x78])
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.settimeout(4)
s.sendto(b'\x01'+struct.pack('>Q',int(time.time()*1000))+magic+struct.pack('>Q',0x1234567890ABCDEF),(host,port))
data,addr=s.recvfrom(4096)  # data[0]==0x1c 即成功
```
