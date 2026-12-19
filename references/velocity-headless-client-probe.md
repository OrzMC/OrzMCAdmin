# 无头 MC 协议探针：构造要点与死角

用 Python 手搓一个假客户端，验证代理侧行为（插件拦截、切服、等待屋）。目标是「能进 play 态 + 能读回服务端消息」，不是完整客户端。

## 关键步骤顺序（26.x / protocol 777 实测）

1. 握手：`varint 包长 + 0x00 + varint 协议号 + 地址 + ushort 端口 + varint nextState`，`nextState=2` 进登录。
2. `LoginStart`：`字符串用户名 + UUID`（离线 UUID = `md5("OfflinePlayer:" + name)` 前 16 字节，按 MC 的位运算置版本位）。
3. 服务端回 `0x03 SetCompression` → 记下 threshold，之后**双向**都走 `[len][data_len][body]`，`data_len=0` 表示未压缩。
4. 服务端回 `0x02 LoginSuccess` → **必须回 `login_acknowledged`（0x03 serverbound）**，否则拿到 LoginSuccess 之后一个包都不会再来，表现为「卡在登录」。
5. 进入 configuration 阶段后，**等收到第一个 configuration 包再发 `client_information`（0x00）**。locate 字段顺序：locale 字符串、view distance byte、chat mode varint、chat colors bool、skin parts ubyte、main hand varint、text filtering bool、server listings bool、particle status varint。
6. 收 `0x03 finish_configuration` → 回发 `0x03` → 进 play。对 `0x04 keep_alive` 原样回声。
7. play 态收到 `0x78 start_configuration`（代理把人切到另一个后端）→ 状态回 configuration，重新走第 5 步。

## 三个会伪装成「服务器拒绝/插件坏了」的坑

- **漏 `login_acknowledged`**：拿到 LoginSuccess 后零后续包，12 秒后自己超时。看代理日志只有一句 `[initial connection] … has disconnected`，没有任何错误 —— 极易误判成 LimboAPI/插件问题。
- **在 LoginSuccess 之后立刻发配置包**：LimboAPI 的 `LoginConfirmHandler` 正在登录期注入确认包，会回 `A packet did not decode successfully (invalid data)`。顺序必须是「先等 configuration 的第一个包」。
- **空 `select_known_packs`（0x07, count=0）**：部分服务端直接断开（CLOSE，无原因）。宁可等服务端主动发 `0x0E known_packs` 再应答。

## 死角：到不了真实后端的 play 态

Paper / NanoLimbo 的 configuration 阶段需要完整的 registry `0x07`（多个大包）、`known_packs` 协商等交互，手搓探针通常停在 config 直到超时。后果：

- 「玩家已在某个真实后端 play 态」的场景（自动回送、跨后端 transfer）**无法用探针验证**；
- 但 LimboAPI 的虚拟世界走的是它自己的发包路径，探针**能**进 play（收到 JoinGame + chunk + bossbar）；
- 所以：等待屋「玩家真的站着」可验，最后一跳交给真实客户端。
- **探针在「从等待屋交出」的那一瞬间会自己报错**：代理日志 `is being moved from the waiting room to X` 之后紧跟 `exception encountered in … LimboSessionHandlerImpl` + `A packet did not decode successfully`，连接直接断。这是探针在 config 切换时发了服务端不收的包，**不等于插件逻辑错**；同一路径上真实客户端的失败长相完全不同（`read timed out` / 黑屏 30 秒）。两种都不算通过，别把探针这个报错当 bug 去改代码。
- 探针也只走**纯 Java 协议**，不经过 EaglerXServer / Geyser 的分支，也不做客户端侧的渲染与包顺序。网页端、基岩端、插件间管道冲突（`frame-encoder` 之类）造成的失败，探针**永远复现不了**——探针能进只证明「这只假客户端能进」。

## 运行位置

代理/后端都在 docker 网段内时，探针从 WSL 侧 `python3` 跑、连 `127.0.0.1:<发布端口>`；容器内通常没有 python。要直接打容器 IP（如 `172.18.0.x:65535`）也从 WSL 跑。
