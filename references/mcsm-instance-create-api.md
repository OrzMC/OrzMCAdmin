# 用面板 API 建 / 删 docker 型实例（把 compose 服务搬进面板）

适用：想把某个自管服务（如 Velocity 代理）交给面板托管，好让「换 jar / 看日志 / 开机自启」不再依赖发版脚本。

## 1. 端点与写法（实测）

| 动作 | 请求 |
|---|---|
| 读实例 | `GET  /api/instance?apikey=&daemonId=&uuid=` |
| 建实例 | `POST /api/instance?apikey=&daemonId=`，body = 整份 config，回 `data.instanceUuid` |
| 改实例 | `PUT  /api/instance?apikey=&daemonId=&uuid=`，body = 改过的整份 config |
| 删实例 | `DELETE /api/instance?apikey=&daemonId=`，body `{"uuids":["<uuid>"],"deleteFile":true}` |
| 启动 / 停止 / 日志 | `POST /api/protected_instance/open|stop`、`GET .../outputlog`（参数全在 query，见 SKILL §4） |

- `daemonId` **只能在 query**：写进 body 一律回 `400 "daemonId" is required!`，看着像缺参数、其实是位置错。
- 删除的 body 字段名是 **`uuids`（数组）**：写 `target` 或 `uuid` 回 `target is null`（这一族校验器读的是 `target` 这个内部形参，不是字段名，别照着猜）。
- 建/改都要 **admin apiKey**；启停用普通用户 key 就够（两族端点权限不同，别混）。

## 2. 最小可用 payload（docker 型）

```json
{
  "nickname": "Velocity",
  "startCommand": "java -Xms256M -Xmx768M -jar /server/velocity-4.3.1.jar",
  "stopCommand": "shutdown",
  "type": "universal",
  "processType": "docker",
  "ie": "utf-8", "oe": "utf-8",
  "eventTask": {"autoStart": true, "autoRestart": true, "autoRestartMaxTimes": -1, "ignore": false},
  "docker": {
    "image": "eclipse-temurin:25-jre",
    "containerName": "orzmc-velocity",
    "networkMode": "orzmc_default",
    "workingDir": "/server",
    "changeWorkdir": true,
    "memory": 1024,
    "ports": ["25565:25565/tcp", "19132:19132/tcp", "19132:19132/udp"],
    "extraVolumes": []
  },
  "pingConfig": {"ip": "", "port": 25565, "type": 1},
  "enableRcon": false, "crlf": 1, "fileCode": "utf8", "terminalOption": {"pty": true}
}
```

要点：

- `containerName` 决定容器名。沿用原 compose 的容器名，反代上游（如 Caddy 的 `host:25565`）就不用改。
- `ports` 条目**必须带 `/tcp` 或 `/udp`**；同一数字要两种协议就写两条。漏写协议时 `open` 回 500「此容器的开放端口配置有误」。
- `extraVolumes` 在 Windows 宿主上**没有可用写法**（daemon 按 `:` 切割 `source:target`，盘符 `E:` 让段数≠2 → 「配置长度不正确」）。把数据放进实例目录即可：`InstanceData/<uuid>/` 在容器里就是 `/server`。
- 内存上限与 JVM 参数要对得上（`memory: 1024` 配 `-Xmx768M`）；上限给得太紧 java 会被 OOM 杀，症状同样是「已启动 → 已停止」。
- 跑非 Minecraft 的常驻服务时 `pingConfig` 留空/端口填服务端口即可，它只影响面板上的在线状态显示。

## 3. 迁移顺序（零停机窗口最小化）

1. 建实例（此时不启动，端口还是旧的占用者）。
2. 把数据复制进 `InstanceData/<uuid>/`（**直接放根目录**，不要再套 `server/`）。
3. 停并删除旧 compose 容器（`docker stop X && docker rm X`），释放端口与容器名。
4. `POST /protected_instance/open` 起实例；`docker ps` 看到 `containerName` + 端口映射即为接管成功。
5. 立刻验证入口：HTTP/WS 探测（如 `101 Switching Protocols`）、RCON / status ping。
6. **同步改仓库里的 compose**：删掉同名服务与相关 override，否则下次 `up` 会重建旧容器抢端口；配置渲染脚本改成「实例目录里已有 jar 就不再下载」，避免把面板里换过的版本打回旧版。

## 4. 失败对照

| 现象 | 真因 |
|---|---|
| `open` 回 500「此容器的开放端口配置有误」 | `ports` 条目缺 `/tcp`、或格式不是 `host:container/proto` |
| `open` 回 500「配置长度不正确」 | `extraVolumes` 用了带盘符的 Windows 路径 |
| `open` 200 → 马上「已停止」 | 容器内 java 退出：jar 路径不对（多套了一层目录）、内存上限过小、启动命令写错 |
| `Bind for 0.0.0.0:<port> failed: port is already allocated` | 旧容器没删，或自己探针时的 `docker run` 被 `timeout` 打断后仍在跑 → `docker ps -a` 全量看并 `docker rm -f` |
| `docker ps --filter name=X` 空但实例说在跑 | 建容器有延迟；用 `docker ps -a --format` 全量确认，别据此判失败 |
