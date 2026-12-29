# Eaglercraft 服务端 / 客户端自建（源码构建 + 新 MC 版本适配）

> 何时看：用户问「eaglerxserver 怎么用」「MC 出新版本要不要重编 eaglerxserver.jar」「网页客户端是怎么产生的 / 能不能自己做一个适配新版本的客户端」。
> 生产服走 EaglerXPaper（`eaglerxpaper.md`）；测试服代理 `orzmc-velocity` 装的是上游 `EaglerXServer.jar`（官方 v1.1.1，8,787,134 B）。

## 1. 上游 `lax1dude/eaglerxserver` 是什么

- **协议翻译插件**：把 Eaglercraft 的 WebSocket + 私有握手翻成普通 TCP 连接，游戏阶段包原样中继 → 后端仍是原版 Paper，不需要改服务端。
- **一个 jar 同时是三平台插件**：jar 内同时有 `plugin.yml`、`bungee.yml`、`velocity-plugin.json`（Spigot 插件 / BungeeCord 插件 / Velocity 插件），不需要按平台另编。
- 依赖：Java 17+；后端需 ViaVersion + ViaBackwards（1.8 客户端另需 ViaRewind）。
- 配置：`plugins/EaglercraftXServer/settings.cfg` + `listeners.cfg`（全字段见仓库 `CONFIG.md`）。两条硬语义：`inject_address` 必须等于代理/服务端真实监听地址；`forward_ip=true` 时缺 `X-Real-IP` 头的连接会被直接拒掉（反代下本机 curl 验不通是预期）。
- 同仓可选模块：`EaglerXRewind`、`EaglerMOTD`、`EaglerWeb`、`EaglerXBackendRPC`、`EaglerXPlan`、`EaglerXSupervisor`。
- 与 `PlanetDogeCodes/EaglerXPaper` 的区别（同端口双栈、Paper 插件、不支持 Folia、不能当 Velocity 插件）→ `eaglerxpaper.md`。

## 2. 自己产出 eaglerxserver jar（已实测跑通）

```bash
git clone --depth 1 https://github.com/lax1dude/eaglerxserver.git
cd eaglerxserver
export JAVA_HOME="C:/Users/WangA/.gradle/jdks/eclipse_adoptium-17-amd64-windows.2"
./gradlew core:shadowJar --no-daemon   # 约 2~3 分钟，36 个 task → core/build/libs/EaglerXServer.jar
```

- 🔴 **必须用 JDK 17 启 Gradle**：本机默认 `java` 是 25，仓库自带 Gradle 8.5 读不了 major 69 的字节码 → `BUG! exception in phase 'semantic analysis' in source unit '_BuildScript_' Unsupported class file major version 69`（`BUILD FAILED in 46s`）。修法是把 `JAVA_HOME` 指到本机唯一那份 JDK 17（`~/.gradle/jdks/eclipse_adoptium-17-amd64-windows.2`，`/c/Program Files/Java`、`/c/Program Files/Eclipse Adoptium` 都不存在）；**不要升 wrapper**，上游 CI 用的就是 8.5，升了产物与官方 Release 不可比。
- 其它 target：`shadowJarBukkit` / `shadowJarBungee` / `shadowJarVelocity`；一次出全部 7 个 jar 用 `./build_all.sh`（Windows `build_all.bat`）。
- 产物自证三件：大小 ≈ 8.79MB；`unzip -l core/build/libs/EaglerXServer.jar | grep -E 'plugin.yml|bungee.yml|velocity-plugin.json'` 三份齐；自建 8,787,888 B vs 官方 Release v1.1.1 资产 8,787,134 B（同源不同时刻编译，差几十字节正常）。
- 改版本号：仓库 `gradle.properties` 的 `eaglerxserver.version`。
- 依赖源：mavenCentral / papermc / spigotmc snapshots / codemc + 仓库内 `gradle/local-libs`（hexagonmc `spigot-annotations 1.2-EAGLER`，离线也有）。

## 3. MC 出新版本要不要重编这个 jar：**不需要**

- 它跟的是 **Eaglercraft 客户端协议**，不是 MC 版本号。`settings.cfg > protocols` 默认值：`min_minecraft_protocol=3`、`max_minecraft_protocol=340`（v4 / 1.12.2）、`max_minecraft_protocol_v5=-1`（v5 客户端不设上限）。
- 实证：测试服 26.3 客户端探测出 `eagler_protocol=5 minecraft_protocol=777`，承载它的就是现版 1.1.1。
- 新 MC 版本来靠后端 **Paper + ViaVersion / ViaBackwards** 跟进；只有 Eaglercraft 握手或扩展协议本身变了、或要给旧端补翻译时，才需要动这个 jar。

## 4. Eaglercraft 客户端是怎么产生的

- 拿真实 MC Java 源码，**替换平台层**：OpenGL → WebGL2、输入 → Gamepad、音频 → WebAudio、文件 → IndexedDB、TCP 网络 → WebSocket + Eagler 私有握手；再用 TeaVM（lax1dude fork）编成 JS（Gen1）或 Wasm-GC（Gen2，26.x）。
- 1.8 workspace `Eaglercraft-Archive/EaglercraftX-1_8-workspace`（约 192MB）：`src/game/java` 有 1463 个已打补丁的 MC 1.8 源文件（13MB），另有 `src/lwjgl`（浏览器版 LWJGL 实现）、`src/teavm`、`src/wasm-gc-teavm`、`src/protocol-game`、三个 target 工程；仓库自带反编译工具与 patch，**不需要自备 MC jar / 资源**。
- 构建任务（`target_teavm_javascript/build.gradle.kts`）：`./gradlew makeMainOfflineDownload` → `javascript/classes.js` + `assets.epk`；`./gradlew makeMainWasmClientBundle` → `javascript_dist/assets.epw`。

## 5. 能不能自建适配新 MC 版本的客户端

- **同版本自改自编：可以**，按上面两条 gradle 任务产出，流程成熟。
- **追新 MC 版本：等于重做一次平台移植**（渲染层从固定管线改 WebGL2/shader、网络层未定），不是改个版本号。
- 官方客户端源码仓 `lax1dude/eaglercraftxclient` 不公开；社区 26.x 仓（`kingjoeishere/Eaglercraft-26.2-Workspace`、`brebathe/Eaglercraft-26-1-1-src`、`APPLEPIE6969/eaglercraft-26.1.2`）未验证可编；`mfgeeky/EaglercraftX-1.12.2-workspace`、`mil1dude/source-code` 已遭 DMCA（`gh api` 返回 **HTTP 451**）→ 克隆任何社区 workspace 前先 `gh api repos/<owner>/<repo>` 看是不是 451。
- 本机 `E:/orzmc/webmc/versions/{1.8.8,1.12.2,26.2,26.3}` 已有官方离线客户端（`client.html` + `meta.json`）；结论口径：等官方或社区出新版本，服务端只需 ViaVersion 跟上。
- 26.x 相关：客户端 workspace 与 EaglerXPaper 都要 Java 25+。
