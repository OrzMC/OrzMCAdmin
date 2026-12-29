# 入口探针 / 周巡检 运维手册（分层判定 + 退出码 + 三态自测）

> 适用：本机 Windows Hermes 上的 `orzmc_entry_probe.py` —— 2026-11-17 起它作为 **`orzmc-watchdog`**（`330d431ac384`，每 5m）的
> `tick%6==0` 段运行，约 30m 一次（此前是独立 job `orzmc-entry-probe` `f198dd2a7e95`，已并入删除）；
> 以及 `orzmc_weekly_patrol.py`（cron `orzmc-monday-report` 第 4 段，周一 09:15；也可单跑）。
>
> 🔴 **2026-12-14 起「入口」的兜底不是 hub 而是等待屋**：paper/folia 大概率处于休眠（面板 `status=0`），玩家仍能连 25565 进 Limbo 等待厅，因此「后端没起」**不再等于入口故障**；入口探针只判 velocity/25565/19132/网页是否可达，休眠实例按 💤 报（见 `on-demand-sleep-wake`）。
> `%LOCALAPPDATA%\hermes\scripts\`，状态/日志在 `%LOCALAPPDATA%\hermes\{state,logs}\`。

## 1. 探针检查项与「三层」语义

入口链路有层级，告警措辞必须落在正确的那一层，否则老板会去查错东西：

| 层 | 检查 | 红了的含义 | 正确措辞 |
|:--|:--|:--|:--|
| **引擎层** | `docker inspect` 两个入口容器 | Docker Desktop / WSL2 挂了 | 「Docker 引擎不可用 —— 容器与端口全部无法核实」**只报这一条**，跳过其余检查 |
| **入口层** | `orzmc-velocity` / `orzmc-caddy` 状态、Java 25565 状态包、NetherNet `GET /v1/join`、网页 443（TLS+SNI，期望 404 且 `Server: EaglercraftXServer`） | 玩家真的进不来 | 「入口/通道不可用」 |
| **后端层** | `docker ps -a` 查 `MCSM-716c2f` / `MCSM-8A932D` 容器状态；running 才打 RCON 25575/25576 | 实例没起（`autoStart=false`，老板要人工启动） | **2026-11-16 老板决策后：实例 stopped/missing 归「提示项」**——只写本机日志 `INFO 后端 xxx 实例=容器状态 stopped（刻意保持停止…）`，**不进告警集、不进状态文件、不参与 6h 复述、不发飞书**；只有「实例 running 但 RCON 认证失败」才是真故障。绝不能把 RCON 的 ConnectionRefused 说成入口故障 |

要点：
- 引擎层不可用时若继续往下探，会得到 6–7 项全红（同一根因），一屏噪音掩盖真信息 → **先判引擎、后判端口**。
- 实例容器 `missing` 是**正常形状**：MCSManager 以 `--rm` 跑实例，停服即删容器（见 `docker-service-lifecycle.md` §3）。所以「`docker ps -a` 里连容器都没有」≠ 被误删，只说明实例未运行（2026-12-14 起这是**常态**：空载 5min + 起步 10min 后由 OrzMCLobby 主动 stop）。
- `docker inspect` 超时要短（12s 一档）；两处都超时就按引擎层处理，别把 cron 一次跑成 30s+ 的挂起。

## 2. 退出码纪律（no_agent 脚本通用）

| 情形 | 退出码 | 后果 |
|:--|:--|:--|
| 全绿 / 检出业务故障（已投递告警） | **0** | cron 保持绿色，`failure_streak` 不累积 |
| 脚本自身异常 | **2**（`guarded_main()` 打 traceback 前 800 字） | cron 记 error —— 这才是「任务坏了」 |

反例：发现故障就 `return 1` → cron 记 `last_status=error / Script exited with code 1`、`failure_streak` 累加，真故障时反而看不出任务本身是否健康。

状态文件约定（`state/orzmc_entry_probe.json`）：`{fails: [...], last_alert: ts}`；只在「故障集合变化」或「距上次告警 > `REALERT_SECONDS`（6h）」时说话，恢复时发一条 ✅ 并清空。

## 3. 三态自测（改完探针必跑，不碰真实状态）

monkeypatch + 临时 `STATE`/`LOG`，四条路径一次覆盖：

```python
import os, tempfile, io, contextlib
import orzmc_entry_probe as p
d = tempfile.mkdtemp(); p.STATE = os.path.join(d,'s.json'); p.LOG = os.path.join(d,'l.log')

# ① 引擎层：容器探测返回 docker 超时 → 应只有一条「Docker 引擎」
p.container_running = lambda n: (False, "docker 调用失败: TimeoutExpired")

# ② 后端层：容器 stated 非 running → 应报「后端 xxx 实例 容器状态 stopped」
p.container_running = lambda n: (True, "running"); p.instance_containers = lambda: {"paper":"stopped","folia":"stopped"}

# ③ 恢复：全部 mock 成通 → 应输出 ✅ 并清空状态
p.instance_containers = lambda: {"paper":"running","folia":"running"}; p.rcon = lambda *a, **k: (True, "ok")

# ④ 崩溃：让某个检查抛异常 → guarded_main() 返回 2
```

同一脚本连跑两遍必须「第二遍静默」（去重生效）。验证完删掉临时目录即可，真实 `state/` 不受影响。

## 4. cron 结果核对（别只看上次输出）

```bash
cd "$LOCALAPPDATA/hermes" && PYTHONPATH="" python -c "
import json; d=json.load(open('cron/jobs.json',encoding='utf-8'))
j=[x for x in (d['jobs'] if isinstance(d,dict) else d) if x['id']=='330d431ac384'][0]
for k in ('last_status','failure_streak','last_run_at','next_run_at','last_error','last_delivery_error'): print(k,'=',j.get(k))"
```

- 注意：`330d431ac384` 是 watchdog，`last_status` 反映**四段合并后的整体**（任一段 exit≠0 即 1）；要看单段明细去 `logs\orzmc-watchdog.log`（每段一行，含 tick 与 rc）。
- 关注 `last_status` / `failure_streak` / `last_delivery_error`（投递失败也会留在这里），`next_run_at` 空才是调度停了。
- 让调度器立刻跑一轮并刷新状态：`cronjob_manage(action='run', job_id=...)`，跑完 `last_status=ok / failure_streak=0` 即修复确认。

## 5. 停机事故的取证顺序（Docker Desktop 掉线这类）

1. `docker ps -a --format '{{.Names}}|{{.Status}}|{{.RunningFor}}'` —— 谁回来了、谁没回来。
2. 实例日志判「正常停机 vs 崩溃」：`logs/latest.log` 尾部出现 `Saving all player data` + `All RegionFile I/O tasks to complete` + `Awaiting termination of worker pool` = **优雅停机，数据安全**；出现栈/`OutOfMemory` 才是崩溃。
3. Docker 侧时间线：`%LOCALAPPDATA%/Docker/log/vm/init.log*` 的轮转时间戳 ≈ VM 重启时刻；`powershell -c "(Get-CimInstance Win32_OperatingSystem).LastBootUpTime"` 与 `Get-Process 'Docker Desktop' | select StartTime` 用来排除「整机重启」这个错误假设。
4. 结论要分层写清：入口是否全绿 / 后端是否在跑 / 数据是否安全，然后**问老板要不要手动拉起实例**（不自动拉起是老板的明确要求）。

## 6. 周一总报告聚合器（cron 报告怎么写才有人看）

`scripts/orzmc_monday_report.py` = 配置审查 + 版本巡检 + 周巡检三段串行聚合。老板的口径只有一句：**10 秒内判断要不要动手**。所以报告是两层：

- **正文（≈1–1.5KB，投递到飞书）**：标题+日期 → 一行状态（`🔴 N 项待处理 · M/3 段完成 · 总耗时`）→ 结论一览（三段 ✅/⚠️/🔴 + 耗时）→ **待办**（按「玩家能不能进服 > 版本落后 > 配置漂移 > 日志噪声」排序，后端没起永远第一条）→ 运行态/版本/配置三张小表 → 末行指明细文件绝对路径。无待办时第一行写 `✅ 无需动手`，别写「3/3 段成功」这种看不出所以然的话。
- **明细**：三段完整输出落 `monday-full.md` + 三份 `<script>.txt`，正文只给指针。原表贴进正文 = 老板还得自己算，等于没做。

### 写作硬规则

- **数字必须解析后重组**：`26.3-246 → 26.3-253`、`5 个 Up 但缺 MCSM-716c2f`、`28 项里 20 最新 / 7 本地构建 / 1 待核`。直接贴 raw 表是失败形态。
- **Markdown 表格单元格里不能出现 `|`**：巡检原文常带 `HTTP/1.1 404 Not Found | Server: xxx`，原样进表会错行、整张表渲染崩掉。统一过 `_cell()` 把 `|` 换成 `，`、换行换空格；长字段（网页入口整行）先抽关键值（`Server: <版本串>`）再进表。
- **新增检查项要同步 `build_todo()`**，否则新异常只出现在表里、不进待办 —— 等于没报。
- **单段失败隔离**：三段各自 `subprocess` + `BLOCK_TIMEOUT`（单段 420s；实测配置 153–159s + 版本 32s + 巡检 14s ≈ 200s，cron 上限 3600s 余量大），某段失败只标该段 🔴 并继续跑完其余段，整体退出码 0。

### 验收顺序

先拿**已落盘的 raw txt** 回放解析（`execute_code` 动态 import 模块，跑 `parse_*` + `render()` 看三张表），确认字段/去重/截断都对，再挂 cron；最后 `cronjob_manage(action='run')` 真跑一轮，回读 `cron/jobs.json` 的 `last_status` 与产物目录才算通。

## 7. 回答「上次总报告执行后有哪些问题」时的复核纪律

报告里的待办是**各段落盘那一刻**的快照，不是当前故障清单。先逐条复核再回答，别照抄：

1. **核心版本落后的待办常属过时**：段序是 配置 → 版本 → 周巡检 → 升级，周巡检（读实例目录 jar 名）在升级段之前跑；升级段随后把核心换了并重启，报告发出时该待办已不成立。复核证据 = 实例目录里的核心 jar 文件名 + `logs/latest.log` 头部的 `Loading Paper <ver>@`；不成立就写「已过时」并给出当下真值。
2. **配置漂移待办要拆成三类**：① 仅本端有 / 仅对端有的文件（测试服独有插件、数据目录）—— 不是漂移，报告里往往占绝大多数；② 两端都有但值不同的键（列键名 + 两边值 + 是不是部署差异）；③ 真错。只有 ②③ 才值得报。
3. **某段 rc≠0 标「无有效结果」时，要报两件事**：该段 raw txt 里哪一行 ❌（找到那条验收 needle），以及**被 `if ok_all:` 类的后续步骤短路掉的动作**（Exaroton 同步、交接包上传 —— 典型后果是线上生产这轮没拿到更新、交接目录缺平台件）。升级同步段其余已知问题见 `version-check-pitfalls.md` 坑 11.1。
4. **保护性检查必须 fail-closed**：「有人在就不重启/不操作」这类前置检查，若探测调用 `try/except` 后返回 `None`、调用方又把 `None` 当「未知=没人」放行，保护就形同虚设。写/改这类检查时：解耦返回值形状（如 `ok, rtt, info = mc_status(...)` 再取 `info["players"]`，别对元组 `.get`）、探测失败一律按「忙」处理，并用三种场景（无人 / 有人 / 探测失败）逐个验证行为。
5. **真源脚本本身也要 `if __name__ == "__main__":` 守卫**（不只宿主 stub）：探测脚本把 `sys.argv` 解析、探测、`print` 写在模块顶层，被别的脚本 `import mc_ping_probe` 时就会拿**调用方的参数**（如 `--require-idle`）当 host 打一圈 DNS，且 Windows `ping` 的 GBK 输出在 `text=True` 下触发 `UnicodeDecodeError`、在 stdout 顶部凭空多出一段探测输出。被 import 的模块只导出函数，CLI 入口收进 `main()`。
6. **RCON 端口拒绝连 ≠ 实例没起**：实例配置里 `enable-rcon=true` 但容器没发布 25575 端口时，探针/巡检拿到的是 `ConnectionRefusedError [WinError 10061]` —— 实例可能正好好跑着。判据一律以容器/面板状态为准：拒绝连类（`10061`/`积极拒绝`/`Connection refused`/`ECONNREFUSED`）记 🟢 并在说明里写「RCON 端口未发布」，不进待办；认证失败、超时等其它 RCON 错误仍 🔴。若顺手发现「实例配置 `enable-rcon=true`」与本技能基线（已关闭）不一致，**只报告、不私自改回** —— 基线差异要老板拍板。
7. **周报已修好的三处口径，再出现老形态就是回归**：① 落后待办与升级段结果交叉核对（本批已升到目标版的不再列落后）；② 配置审计把「对比端缺失（单端独有）」与真实差异分开计数，报告里单列一行、不计入漂移；③ `⚠️ 有更新可用` 条目入表并作为「可升级（非阻塞）」待办项。新增解析分支时同步这三处，别只改渲染。
