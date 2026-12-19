# 实例在反向代理后面（Velocity / Eaglercraft / Geyser 统一入口）

> 当前置代理接管了公网端口（本机是 `.env` 的 `ENABLE_VELOCITY=true` + `ENABLE_EAGLER=true`；旧写法 `EAGLER_MODE` 已废弃），**实例的 `docker.ports` 不再是入口**：实例只发布一个内部高位端口给代理回源，公网 25565/19132 由代理容器持有。
> 判据：`docker ps` 里 25565/19132 的持有者不是 `MCSM-<uuid>`。

## 1. 端口与配置布局（本机实测形状）

| 组件 | 容器 | 发布端口 | 配置根 |
|:--|:--|:--|:--|
| 代理 | **`orzmc-velocity`**（Velocity + Geyser-Velocity + EaglercraftXServer） | 25565/tcp、19132/tcp、19132/udp（`transport: nethernet` + `webrtc-port: 0` = 单端口，**不再有 19134**） | `E:/orzmc/mcsmanager/daemon/data/InstanceData/e09d92431092412b940e1e77f307e946/` |
| paper 实例 | `MCSM-716c2f` | 仅 25575/tcp(rcon)、24454/udp(语音)；**Java 端口 25565 不对宿主发布**（代理走 docker 网络直连容器名） | `…/daemon/data/InstanceData/716c2fb712154c36ba5ab0f1480d3f87/` |
| folia 实例 | `MCSM-8A932D` | 仅 25576→25575/tcp(rcon)；同上不发布 Java 端口 | `…/InstanceData/8A932DD47F4D42AAAD6A6A9A5FAD2A91/` |
| 反代 | `orzmc-caddy` | 80/443/18443 | `E:/orzmc/site/Caddyfile` |

- 代理侧：`velocity.toml` 的 `[servers]` 指向**容器名**（`lobby = "MCSM-716c2f:25565"`、`survival = "MCSM-8A932D:25565"`，由 `.env` 的 `VELOCITY_SERVERS` 生成，`try` 由 `VELOCITY_TRY` 决定），不是 `host.docker.internal`；`forwarding.secret` 必须等于实例 `config/paper-global.yml` 的 `proxies.velocity.secret`；基岩真实生效的是 `plugins/Geyser-Velocity/config.yml`。
- 实例侧：`plugins/Geyser-Spigot` 在代理模式下被停用 —— ⚠️ **但目录/配置常被切换流程直接删掉，不是“只停用、jar 留着”**。回退直连前必先 `ls <实例>/plugins/Geyser-Spigot/`：目录不在则 Geyser 会以**全默认值**启动（`advertise-addresses` 空、`webrtc-port` 不是 19134）→ 基岩服务“看起来已启动”却不可用，且 advertise 同步脚本持续报「配置不存在」。重建法：拷另一实例的 `config.yml` → 改 `bedrock.port`、`webrtc-port`、`advertise-addresses`。
- 切换/回滚清单：`E:/orzmc/eagler/CUTOVER-20261112.md`、`eagler/instance-setup.md`；总开关 `E:/orzmc/.env` 的 `ENABLE_VELOCITY` / `ENABLE_EAGLER`（`EAGLER_GEYSER_TRANSPORT=nethernet`、`EAGLER_GEYSER_WEBRTC_PORT=0`、`EAGLER_PUBLIC_HOST` 也要一起看）。⚠️ 每次 `orzmc.sh up` 都会用 `EAGLER_PUBLIC_HOST` 重写 `advertise-addresses`（写成裸域名），必须靠 cron 同步改成数字 IP。

## 2. 状态检查（只读，按此顺序）

```bash
# ① 谁持有公网端口
docker ps -a --filter name=MCSM- --filter name=eagler \
  --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'
# ② 实例真实存活（端口不可信，走 RCON；密码读 server.properties 的 rcon.password）
RCON_PASSWORD=<pwd> python scripts/rcon.py 25575 tps     # 注意：端口在前，命令在后
RCON_PASSWORD=<pwd> python scripts/rcon.py 25575 list
# ③ 就绪判据只信磁盘日志，且要锚定 paper 自己的 Done
sed -E 's/\x1b\[[0-9;]*m//g' <实例>/logs/latest.log | grep -E 'Done \([0-9.]+s\)! For help'
# ④ 三通道一次性实测（DNS 自动绕 Clash TUN）
python scripts/connectivity_check.py --host <域名> --java 25565 --bedrock 19132
# ⑤ Web 入口看 Caddy 访问日志里的 101，而不是 GET 状态码
docker exec orzmc-caddy tail -5 /data/access-eagler.log
```

判读：
- Java 握手回来的是**代理**版本（如 `Velocity 1.7.2-26.3`、`0/500`），不是核心版本 → 正常。
- `GET https://<域名>:18443/` 返回 **404（Server: EaglercraftXServer/…）是正常的**：该端点只接 WebSocket upgrade，101 才算活着。
- 实例停没停：`docker inspect <容器> --format '{{.State.ExitCode}}'` = 0 且日志尾部有 `Saving all player data` ⇒ 人为 stop；非 0/日志截断才查崩溃。

## 3. 坑

1. **代理日志与实例日志时区不同**：MCSM 实例日志是 **UTC**，代理/Caddy 是本地时间 → 对照「几点断的」必须 +8，否则把几小时前的事当刚发生。
2. **`stun-discovery` 在多出口主机（Clash TUN）上必错**：日志 `STUN discovery … maps this host to <代理出口IP>:<随机端口>, a different port than udp/<webrtc-port>` + 域名 A 记录 ≠ `curl ifconfig.me` ⇒ `advertise-addresses: []` 下发死地址；必须显式写 `["<公网IP>:<webrtc-port>"]`。
3. **`nethernet_advertise_sync.py` 现在按入口自动选目标**（`ENABLE_VELOCITY=true` 且存在代理 Geyser 配置 → 改写 `E:/orzmc/mcsmanager/daemon/data/InstanceData/e09d92431092412b940e1e77f307e946/plugins/Geyser-Velocity/config.yml`；否则回落实例内 `Geyser-Spigot`），局域网条目取 `.env` 的 `LAN_HOST_IP`；检查 `tail %LOCALAPPDATA%/hermes/logs/nethernet-advertise-sync.log`。
4. **Windows 自带 curl 用 schannel，IP 直连不发 SNI**：`curl https://127.0.0.1:18443` 报 `SEC_E_INTERNAL_ERROR` 是客户端限制；用 `curl -sk --resolve <域名>:18443:127.0.0.1 https://<域名>:18443/`。
5. **网页客户端被 keepalive 超时踢**：代理 `disconnect.timeout` + 实例 `kicked due to keepalive timeout` 同时出现，而 TPS 满、CPU 低 ⇒ 浏览器标签页在后台节流，不是服务端卡。
6. **快速重连报 `LoginSecurity 此用户已经在线`**：旧会话未清，等几秒重连；不是白名单/权限问题，也不是代理转发坏了。
7. **起容器 ≠ 可进服**：新后端必须同时登记到 `velocity.toml` 的 `[servers]`，并配 `/server <name>` 权限；只 `open` 实例，玩家永远进不去（典型：folia 容器停着且代理未登记 = 两重不可达，排查时先分清是「没跑」还是「没入口」）。
8. **发布端口进来的连接看不到真实客户端 IP**：`orzmc-caddy`/`orzmc-velocity` 由 docker 端口映射收流，`remote_ip`/`client_ip` 一律是 docker 网关（`172.18.0.1`），网页客户端、基岩、Java 全一样。⇒ 按 IP 封禁、限流、`X-Real-IP` 溯源、"谁在连" 的日志分析全部失效，**别把 `172.18.0.1` 当玩家 IP 或攻击源**。真要真实 IP 得让反代直接持有宿主端口（host 网络 / 非容器反代）并配 trusted proxies，不是改 Caddy `header_up` 能解决的。
9. **技能 `scripts/nethernet_advertise_sync.py` 是分发模板，不是 cron 副本**：里面 `DOMAIN = "example.com"`、实例 UUID 都是占位符，与 `%LOCALAPPDATA%/hermes/scripts/` 下的权威副本内容完全不同。改逻辑只改权威副本并手跑一次校验；**不要用技能副本覆盖它，也别 `md5` 比对两者"看是否漂移"**（必然不一致，看到差异不等于有人改坏了）。

## 4. 入口相关的定时任务（本机 Windows 端）

审「测试服变化后 cron 还对不对」时先认清：**本机 Hermes 只有 4 个 job**（`%LOCALAPPDATA%\hermes\cron\jobs.json`）：advertise 同步 15m、WSL 路由守卫 10m、网关会话守卫 5m、技能 bisync 60m。

- **advertise 同步是唯一与入口拓扑耦合的 job**：入口一换，它的目标路径/重启方式就失效（代理无 RCON → 只能 `docker restart orzmc-velocity`，且必须先数人、0 人才动）。改完必须手跑一次确认输出「已是最新」而不是「找不到配置」。
- **周巡检/版本巡检/配置审计不在本机**：那套多段检查的脚本只存在于 Mac 端 Hermes，本机 `scripts/` 下没有对应文件。测试服已整搬迁到本机 ⇒ 周巡检等于在监控空机器，不要因为 Mac 端 `jobs.json` 里有 job 就认为本机也在盯。重建时按代理拓扑改写检查项（连通性目标、容器名、advertise 一致性、双实例 RCON）。
- **入口存活没有看门狗**：advertise job 只校验 advertise 内容，不探 25565/19132/18443 是否活着；入口是单容器，挂了只有玩家发现。要做就做成 no_agent 探针：Java 握手 + NetherNet `GET /v1/join` + 18443 的 101 + 两口 RCON，全绿静默。
- 每次 `orzmc.sh up` 都会把 advertise 写回裸域名，最长一个同步周期基岩不可用 ⇒ 部署收尾立刻手跑一次同步脚本，别等 cron。

## 5. 回退 proxy → off（直连）清单

前置：**0 玩家在线**；`E:/OrzMCDeploy` 若正被其他 agent 改动，**不要跑它里面的 `orzmc.sh`/`compose.yaml`**，按下面手工做。逐件备份 `.env`、`site/Caddyfile`、`InstanceConfig/<uuid>.json`、`paper-global.yml`、`spigot.yml`、`server.properties`。

1. `.env`：`ENABLE_VELOCITY=false`、`ENABLE_EAGLER=false`（其余 `EAGLER_*` 保留无害）。状态判定要三者一致：`.env` + `docker ps -a | grep eagler` + `grep -c 'dev.{SERVER_NAME}' site/Caddyfile`。
2. 停实例：`protected_instance/stop`；启动中/命令报错则用 RCON `stop`（见 SKILL.md §4）。MCSM 停后会删容器，端口随之释放。
3. 端口回直连：实例配置改成 `25565:25565/tcp` + `19132:19132/udp` + `19132:19132/tcp`（语音 24454/udp、RCON 25575/tcp/25576 保留；`webrtc-port: 0` 单端口模式不需要 19134）→ **stop → open 重建容器**（端口映射不可热改，`restart` 不够）。
4. 关转发：`config/paper-global.yml` 的 `proxies.velocity.enabled: false` + `secret: ''`（用切换前 `.orzmc-bak-*` 覆盖最稳）。
5. 重建 `plugins/Geyser-Spigot/config.yml`（见上节）；`advertise-addresses` 写 `["<公网IP>:19134"]`（端口 = `webrtc-port`）。
6. Caddy：用切换前 `site/Caddyfile.orzmc-bak-*` 覆盖（删 `dev.{SERVER_NAME}.cn` 站点块）→ `docker restart orzmc-caddy`。
7. `docker stop orzmc-velocity && docker rm orzmc-velocity`。
8. `protected_instance/open` 起实例，等日志 `Done (…)s)! For help`。

验收（四项全过才算完）：① 日志 `Started Geyser on UDP port 19132` + `Built-in signaling started on http://0.0.0.0:19132`（单端口模式不会出现 19134）；② `connectivity_check.py --host <域名> --java 25565 --bedrock 19132` → Java ✅ / RakNet ✅ / NetherNet ✅ / 模式 `both`；③ RCON `tps`+`list`；④ `nethernet_advertise_sync.py` 手跑一次输出「无变化」（而不是「配置不存在」）。

预期现象：`dev:18443` 返回 000/TLS 握手失败 = 网页入口已下线（正确）；只要 `mcs:18443` 仍 200 就是面板正常。切换期间为网页客户端减负而改的参数（`view-distance`、`spigot.yml` `timeout-time`）要一并回退，并在报告里点明哪些是刻意保留。
