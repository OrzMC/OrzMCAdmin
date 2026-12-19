# 审计「运行中的部署是不是按最新发布部署的」

回答这类问题不能只看目录里有没有 `CHANGELOG` 顶行 —— 要分四层取证，每层的结论都可能不同，
最后给出「版本对不对 / 是不是原样发布版 / 容器是不是当前树的产物」三个分开的结论。

## 1. 程序树 vs 仓库 / 最新 tag

```bash
gh release list --repo <org>/<repo> --limit 5        # 最新 tag 与发布时间
grep -m3 -E '^## \[' <运行树>/CHANGELOG.md           # 树自称的版本
gh api "repos/<org>/<repo>/commits?per_page=3" -q '.[] | .sha[0:8] + " " + .commit.committer.date + " " + (.commit.message|split("\n")[0][0:50])'
gh api "repos/<org>/<repo>/tags?per_page=3" -q '.[] | .name + " " + .commit.sha[0:8]'
```

⚠️ **main 可能领先最新 tag**：tag 之后常有一条「打 tag 才发现」的修复提交，运行树如果是在 main 上
装的，比「最新 Release」还新是正常的 —— 别把「树比 Release 多内容」直接判成篡改。先确认树对应
哪个提交，再谈漂移。

## 2. 拿 tarball 做 diff，拿到精确的本地补丁清单

```bash
cd <临时目录> && gh api repos/<org>/<repo>/tarball/main > main.tar.gz
mkdir maintree && tar xzf main.tar.gz -C maintree
R=$(ls maintree)                                  # 包内根目录名 = <org>-<repo>-<sha前7位>
diff -r --brief maintree/$R <运行树> | grep -v '\.tar\.gz'
```

判读（**方向比差异条数重要**）：

| 现象 | 含义 |
|:--|:--|
| `Files … differ` | 树与仓库不同 → 逐文件数方向确定谁多 |
| `Only in <运行树>: X` | 本地新增（未上游）；也可能是 `install.sh` 没删的旧文件 |
| `Only in maintree/…: X` | 树缺件：漏装，或仓库新增而树未升级 |

逐文件判方向（`>` = 树多出，`<` = 树缺少）：

```bash
for f in <差异文件列表>; do
  a=$(diff <(tr -d '\r' < "maintree/$R/$f") <(tr -d '\r' < "<运行树>/$f") | grep -c '^>')
  b=$(diff <(tr -d '\r' < "maintree/$R/$f") <(tr -d '\r' < "<运行树>/$f") | grep -c '^<')
  echo "$f 树多出=$a 树缺少=$b"
done
```

- `tr -d '\r'` 必加：Windows 上仓库副本 CRLF、线上 LF 时 `diff` 会报满屏差异，全是行尾。
- 多数文件「树多出 1 行」+ 一个文件「树多出几十行」= 典型的**本地功能补丁**（一个实现文件 + 各入口
  一行调用），把实现文件的 diff 读一遍就能说清补丁是什么。
- 「树缺少 N 行」才是危险信号：说明树落后或被人回退过。
- `Only in maintree: .github/ .mailmap tests/*.sh` 属打包排除项，不是缺件。

**结论必须落到「这套本地补丁会不会在下次 `install.sh` 蒸发」**：只存在于运行树的改动 = 下次发版必丢，
要推回仓库（走分支 → PR），或至少当场备份。

## 3. 容器 vs compose 文件

```bash
# compose 里 pin 的镜像
grep -nE '^\s+image:' <运行树>/compose.yaml
# 容器实际镜像 ID 与创建时间
for c in <容器列表>; do
  docker inspect "$c" --format '{{.Config.Image}} | {{.Image}} | {{.Created}} | {{index .Config.Labels "com.docker.compose.project.config_files"}}'
done
```

- `@sha256:` pin 的镜像，容器 `ImageID` 前 12 位应与之相同；不同 = 确实跑着旧镜像。
- **`Created` 时间要和脚本 mtime 对照**：容器建得比脚本最后一次修改还早 → 容器不是当前树的产物
  （脚本侧改动没进容器）。镜像/挂载/端口一致时通常不影响服务，但如实说明，别含糊成「已是最新」。

## 4. `config-hash` 不匹配 ≠ 版本漂移

```bash
docker compose -p <project> --env-file <数据根>/.env -f compose.yaml -f <override> config --hash="*"
```

与容器 label `com.docker.compose.config-hash` 比对，常见不匹配原因（都不是版本问题）：

- **数据根写法不同**：`.env` 写 `E:/orzmc`，容器创建时用的是 WSL 视角 `/mnt/e/orzmc`（脚本做了路径转换）
  → 挂载源字符串不同，hash 必然不同。
- 派生 env 文件：入口脚本会生成一份换过路径的 env 再 `up`，裸 `docker compose config` 复现不了。
- 创建后 `.env` 被改过（TZ、邮箱、token 之类）。

判据顺序：先比 **image / mounts / ports / env 的实际差异**，若这些等价，就只是渲染上下文差异。
副作用要说明：直接手跑 `docker compose up` 会因为「配置变了」重建全部容器，等于一次意外停机 ——
启停统一走 `orzmc.sh`。

## 5. 顺带体检（这几项每次都能捞出东西）

- 运行树里出现形如 `<盘符>:` 的怪目录（`E:\deploy\orzmc\E:\orzmc`）= `install.sh -d` 吃了 Windows
  路径的残留，确认是空目录后删。
- 数据/前端旁的服务（音乐、站点、机器人）若由独立 deploy 目录管，版本自洽即可，别混进本次结论。
- 临时分析产物（下载的 tarball、解包目录、`cfg.json`、`insp_*.json`）用完立刻删，别留在 `E:\deploy\tools`。
