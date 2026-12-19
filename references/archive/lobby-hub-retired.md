# 大厅（hub）怎么做：选型、配置、验收

> ⚠️ **2026-12-14 起本方案已退役**：测试服入口改为 **OrzMCLobby 1.5.0 + LimboAPI 等待屋**（跑在 velocity 里，自动唤醒/自动停服），Hub 实例（`39f8c190…`/NanoLimbo）已删除、`velocity.toml` 的 `try` 只剩 `["paper"]`。本文仅作**历史方案对照与成本口径**保留；现行架构见 `on-demand-sleep-wake`（orzmc 技能 `references/`）。

玩家先进极轻大厅，再 `/server <子服>` 进后端。核心要求是「临时落点，资源与成本最低」，所以默认答案是把 **NanoLimbo 做成普通 docker 型实例**（§7 的建实例流程），而不是往代理里塞插件、也不是再起一台 Paper。

## 1. 选型对比（按资源/兼容性/能否放建筑）

| 方案 | 额外内存 | 能否放方块/建筑 | 客户端版本覆盖 | 结论 |
|:--|:--|:--|:--|:--|
| **NanoLimbo**（面板实例） | **~100MB**（实测 100MB/256MB 限额，CPU 0.03%） | ❌ 纯虚空（README：*The limbo is empty; there is no ability to set a schematic building*） | 1.7.X–1.21.11 + 26.1~26.3 多版本 | ✅ 默认选它；氛围靠 MiniMessage 补 |
| LOOHP/Limbo + `spawn.schem` | +150~250MB | ✅ 真小岛平台、正版皮肤 | ❌ **单一客户端版本**（26.3 / 26.4 各一个 jar），老客户端落大厅即被踢 | 要覆盖多版本还得再套 ViaProxy，链路不值 |
| Paper 虚空大厅（超平坦/`view-distance 4`/`-Xmx512M`） | +0.7~0.9GB | ✅ 石台、牌子、GUI、全息字 | ✅ 跟后端一样由 ViaVersion 系覆盖 | 升级档；内存宽裕或玩家抱怨「太空」时再上，只改 `hub` 一行 |
| LimboAPI 挤在代理进程内 | +50~150MB | ❌ | 取决于代理 | 省不了多少还多一个首次连接拦截插件，与 EaglercraftXServer 同进程风险未知 |

判断口径：先问「大厅要撑多少内存」而不是「要什么功能」。100MB × 24/7 与 0.9GB 的差别，远比少一块牌子重要；真需要建筑时再换成 Paper 虚空大厅，拓扑不变（只改 `[servers]` 里 `hub` 指向的新实例）。

## 2. NanoLimbo 实例落地（面板 + 实例目录）

1. 建实例（§7 / `references/mcsm-instance-create-api.md`）：`nickname=Hub`、`type=universal`、`processType=docker`、镜像 `eclipse-temurin:25-jre`、`containerName=orzmc-hub`、`networkMode=<代理所在网络>`、`workingDir=/server`、`startCommand="java -Xms64M -Xmx160M -jar /server/NanoLimbo.jar"`、`stopCommand=stop`、`eventTask.autoStart/autoRestart=true`、`autoRestartMaxTimes=-1`、**`docker.ports` 留空**。
2. 把 `NanoLimbo.jar` 放进 `InstanceData/<uuid>/`（宿主直接 `cp`，别走上传端点）。
3. 写 `settings.yml`（宿主直接写，然后用 WSL python 校验 YAML）：

```yaml
bind:
  ip: ""            # 默认 localhost，容器内必须清空
  port: 65535
maxPlayers: 200
ping:
  description: "<gradient:#0ea5e9:#7dd3fc><bold>OrzMC</bold></gradient> <dark_gray>·</dark_gray> <gray>大厅"
  version: "<gray>OrzMC <dark_gray>· <gray>大厅"
  protocol: -1      # -1 = 按客户端版本回显，保命项：别写死
playerList:
  enable: true
  username: "OrzMC 大厅"
headerAndFooter:
  enable: true
  header: "<gradient:#0ea5e9:#7dd3fc><bold>OrzMC</bold></gradient> <dark_gray>·</dark_gray> <gray>大厅"
  footer: "<dark_gray>/server paper <dark_gray>· <dark_gray>/server folia"
dimension: OVERWORLD     # 天光虚空比末地天空好看
gameMode: 3              # 观察者，挡住“怎么走不动”
joinMessage:
  enable: true
  text: |-
    <dark_gray>──────── <gradient:#0ea5e9:#7dd3fc><bold>OrzMC</bold></gradient> <dark_gray>· <gray>大厅 <dark_gray>────────
    <color:#1e293b>请选择要进入的世界：
    <click:run_command:'/server paper'><hover:show_text:'<gray>Paper 服 · 主世界'><bold><color:#16a34a>» 主世界</color></bold></hover></click>        <click:run_command:'/server folia'><hover:show_text:'<gray>Folia 服 · 生存'><bold><color:#d97706>» 生存服</color></bold></hover></click>
    <dark_gray>或直接输入 <gray>/server paper <dark_gray>· <gray>/server folia
infoForwarding:
  type: MODERN
  secret: "<抄 velocity.toml 同目录 forwarding.secret 的值>"
brandName:
  enable: true
  content: "OrzMC 大厅"
secureProfile: false
```

4. 代理 `velocity.toml`：加 `hub = "orzmc-hub:65535"`，`try` 按需要的语义排（大厅优先 / 主服优先见 §3a）。备份成 `velocity.toml.bak-<YYYYmmdd-HHMM>` 再改。
5. 同时改 `.env` 的 `VELOCITY_SERVERS` / `VELOCITY_TRY`（`up` 重渲染时不会把大厅丢掉；已存在的 `velocity.toml` 一般不被覆盖，但漂移迟早反噬）。
6. **两个实例都按面板流程 `stop` → 轮询 `status==0` → `open` → 轮询 `status==3`**：代理读 `velocity.toml`，大厅读 `settings.yml`，少重启哪个都只生效一半。不要用 `docker restart`。

`/server` 权限：Velocity 内置 `velocity.command.server` 默认对所有人生效，点 `run_command` 按钮不需要额外装权限插件。NanoLimbo 只注册 root 命令节点，所以 `/server` 不在 tab 补全里，但**能执行**——别把它当成实现缺陷。

## 3. 验收（每条都要实据）

| 要验什么 | 怎么验 |
|:--|:--|
| 玩家默认落大厅 | `python scripts/mc_login_probe.py 127.0.0.1 25565 Probe` → 代理日志 `[server connection] Probe -> hub has connected` + 大厅日志 `Player Probe connected [V26_3]` |
| 大厅界面/按钮文案 | 探针在 play 态打印收到的可读文本，确认含 `/server paper`、`click_event: run_command` |
| 后端键有效且能连 | 探针保持在线，控制台 `send Probe paper` → `[server connection] Probe -> paper has connected`（被后端白名单拒也算通过） |
| 资源占用 | `docker stats --no-stream` 看 mem/cpu；大厅应远低于限额 |
| 兜底顺序真的生效 | 探针登录 25565，代理日志按 `-> <后端> has connected` 出现顺序读（见 §3a） |

未验就明说：基岩（Geyser-Velocity）与网页端（EaglercraftXServer）都把玩家伪装成 Java 客户端送进来，理论上兼容，但没有真实客户端时别写「已支持」。

### 3a. `try` 顺序：两种语义，改法有坑

- `try = ["hub", "paper"]` = **大厅优先**：新玩家一律先落大厅再从按钮/命令选服。
- `try = ["paper", "hub"]` = **主服优先、大厅只兜底**：老玩家直连主服，主服不可用才落大厅（本部署最终采用这一种，用户明确要求「优先进 paper，hub 兜底」）。
- 兜底对**一切「连不上」都生效**，包括后端白名单拒人、维护模式、实例没起：玩家不会看到错误页，只会被静默送到下一个后端。想让玩家看到失败原因就别配兜底。
- **`try` 在 `velocity.toml` 里是多行数组**（且常由部署脚本按 `.env` 渲染）：

```toml
try = [
    "paper",
    "hub",
]
```

  单行正则（`re.sub(r'^try\s*=\s*\[.*?\]', …, flags=re.M)`）**匹配不到、也不报错**——文件原样、重启后行为不变，很容易被判成「改了没生效」。要整段替换成多行块，或用 `patch` 定点改那三行。
- 改完必须同步 `.env` 的 `VELOCITY_TRY=paper,hub`，否则下次 `up` 按 `.env` 重渲染会把顺序改回去。
- 验收：探针登录后日志应是 `-> paper has connected` 在前，`-> paper` 被拒（白名单等）后才出现 `-> hub has connected`；顺序对了即算通过，被后端拒绝属后端自己的事。

### 3b. 重启代理后别立刻探活

`open` 回 200 / `status==3` 时 Velocity 的端口**还没在 listen**：插件（EaglercraftXServer、Geyser）加载完才打 `Listening on /0.0.0.0:25565`，实测约 5–6 秒。这段时间从宿主连 25565 得到 `ConnectionRefusedError`（端口映射早已存在，是服务端没 bind），极易误判「代理起崩了」。做法：`wsl.exe -e docker logs orzmc-velocity | grep "Listening on"`，或连接重试 2–3 次（间隔 3 秒）再下结论。

## 4. 回滚

`try` 改回 `["paper"]`（或 `.env` 的 `VELOCITY_TRY=paper`）→ 面板停 Hub 实例，约 30 秒；大厅实例留着不碍事，随时能再切回来。

## 5. 文案与视觉：虚空大厅的全部氛围都在这里

NanoLimbo 不能放方块，玩家看到的就是 **一个天空 + 几行 MiniMessage**，所以这几行必须按「界面」而不是「公告」来做。用户对这类观感的验收标准很明确，按下面写一版就过：

| 项 | ❌ 会被嫌难看的写法 | ✅ 写法与理由 |
|:--|:--|:--|
| 选服入口 | `[ 进入 Paper 服 ]` 亮色方括号 + `dark_aqua`/`gold` MC 老色板 | `» 主世界` / `» 生存服`，低饱和语义色，前缀 `»` 提示可点；`dark_aqua`/`gold` 一眼像老宣服 |
| 详情 | 全写进同一行（服名+类型+命令） | 收进 `<hover:show_text>`，常态只留 `» 主世界` |
| 正文色 | `gray`/`white` | 亮天空背景上的灰白几乎糊掉 → 正文用深色 `<color:#1e293b>`，装饰/次要信息才用 `dark_gray` |
| 结构 | 3 行长短不一的句子挤在一起 | `──────── 品牌 · 大厅 ────────` 分隔线 + 一句提示 + 按钮行 + 一行小字命令 |
| 重复 | BossBar / actionbar / 聊天栏各讲一遍「怎么选服」 | **三者只留一个主要出口**；BossBar 一行短句（如「点聊天栏里的按钮选服」），actionbar 关掉 |
| 配色体系 | 每条消息各自挑颜色 | 品牌色固定一组渐变（`#0ea5e9→#7dd3fc`），语义色固定两个（绿 `#16a34a` 主世界 / 琥珀 `#d97706` 生存），全站只出现这三种色 |

- **用 `────────`（大量 box-drawing 字符）做分隔线**，比 `====`、`----` 或纯空行稳；客户端字体对它是等宽的。
- `footer` 只放 `/server paper · /server folia` 这种短命令，别写成中文长句——Tab 列表底部空间窄。
- 玩家回大厅后还会看到**上一个服务器留下的聊天历史**（如 Essentials 的 `Welcome`、`/login` 提示）。那不是大厅发的，别去大厅配置里找；回复用户时要点明来源，否则会被当成「大厅文案还没改好」。
- 点按钮切到停着的后端时，客户端只看到一句 `unable to connect to server folia`（约 1 秒回大厅）——这是**预期**，说明按钮和键名都对，只是后端没起。

### 没有真实客户端时怎么让用户验收

交付观感改动时，**必须给图**（`MEDIA:<绝对路径>` 直接发），不能只用文字描述色值。用 PIL 按 MC 布局画近似图即可（`msyhbd.ttc` 做粗体标题、`msyh.ttc` 正文；聊天区在下半屏左侧、背景 `rgba(0,0,0,0.37~0.4)` 且**宽度贴内容**、标题居中、BossBar 在顶部居中）：

- 画完自己先看一眼再发——常见翻车是聊天框被画成整屏宽的大黑块、标题压在聊天框上（真实客户端里标题居中、聊天在左下，两个不会重叠）。
- 图只是**布局与配色近似**，别声称「这就是客户端截图」；同时用探针抓包证明色值/`click_event`/`hover_event` 真的在包里。

## 6. 改完生效与复验（含编辑坑）

1. 备份 `settings.yml` → `settings.yml.bak-<YYYYMMDD-HHMM>`。
2. 改文件，然后**必须做 YAML 校验 + 关键字段回读**：`wsl.exe -d Ubuntu -e python3 -c "import yaml,sys;d=yaml.safe_load(open(sys.argv[1],encoding='utf-8'));print(d['joinMessage']['text'])" /mnt/e/.../settings.yml`。中文/`<>` 混排的 YAML 最容易在块标量缩进上坏掉，肉眼看不出来。
3. 面板 `stop` → 轮询 `status==0` → `open` → 轮询 `status==3`（`settings.yml` 只在启动时读，热改无效）。
4. 复验：`python scripts/mc_login_probe.py 127.0.0.1 25565 StyleChk` 打进 play 态，确认收到的包里有新的十六进制色值、`click_event: run_command`、`hover_event: show_text`。

**编辑坑（都真踩过）**：

- **别用跨行贪婪正则改 YAML**：`re.sub(r'description: ".*"', …)` 的 `.` 不跨行但 `.*` 配 `re.S`/贪婪时会一路吃到文件尾，把整块配置吃掉。YAML 一律用 `patch` 定点替换，或整份重写。
- **`write_file` 覆盖已存在的长路径文件可能被拒**（报 `Refusing to overwrite …`，路径还被截断到看不清）→ 换 `patch`；整份重写就在 `execute_code` 里 `open(p,'w',encoding='utf-8',newline='\n')` 直接写，然后回读长度/首尾行确认。
- 中文标点与全角空格在 MiniMessage 里没问题，但 **`<click:...>` 里包中文字符串时冒号/引号要成对**，单引号包 `run_command`、双引号包 `hover:show_text`，混用会让整条消息渲染失败（表现为玩家看到原始标签文本）。
