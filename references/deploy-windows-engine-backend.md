# Windows 双引擎后端：Docker Desktop vs WSL 原生 dockerd

适用：Windows 宿主上跑 compose 栈，可能用 Docker Desktop（HNS/winNat 端口代理）或 WSL 内原生 dockerd。
后端由 `DATA_ROOT/.env` 的 `DOCKER_BACKEND=desktop|wsl` 决定（缺省 `desktop`）。

## 为什么需要区分

- `desktop`：容器跑在 Desktop 的 LinuxKit VM，端口由 `com.docker.backend` 做代理，宿主侧源 IP 被改写成网关地址。
- `wsl`：容器跑在 WSL 发行版自己的 dockerd（配 `networkingMode=mirrored` + `userland-proxy=false`），端口由内核 DNAT，
  **能拿回真实局域网源 IP**。代价是 Windows 侧**没有 docker 可执行文件**。

判断当前实际是哪种：

```bash
docker info --format '{{.Name}} | server={{.ServerVersion}} | os={{.OperatingSystem}}'
# 名字是宿主/Desktop VM、OS 是发行版名（如 Ubuntu 26.04）→ WSL 原生 dockerd
```

## 必须做的三件事

1. **compose 走 WSL**：`compose_cmd()` 拼好命令后交给 `wsl_run()`（`wsl.exe -d "$WSL_DISTRO" -e bash -lc "$*"`，
   distro 为空则 `wsl.exe -e bash -lc`）。另派生一份 WSL 视角的 env 文件（`DATA_ROOT` 从 `E:/x` 改成 `/mnt/e/x`），
   `chmod 600` 且**不得提交**；宿主侧脚本（backup/restore/doctor）仍继续用 Windows 路径。
2. **非 compose 的 docker 调用全部转 WSL**：`docker network create` / `docker run`（daemon 容器）/ `docker rm -f` /
   `docker inspect` / `docker ps` / `docker exec` / `docker pull`。不转就会**静默失败**（多数后面跟 `|| true`，看不出来）
   或误判（doctor 里「没有 orzmc-* 容器」）。
3. **doctor 的判据按后端分支**：`wsl` 后端下不要要求宿主有 docker CLI，用 `dkr` 探；daemon 不可达时分别提示
   「WSL 里 dockerd 没起 / 没开 TCP 2375」与「Desktop 没启动（在会话 0 里会起不来）」。

## `dkr()` 包装（关键实现细节）

```sh
dkr() {
    if is_wsl_backend; then
        local cmd a out rc
        cmd="docker"
        for a in "$@"; do cmd="$cmd $(printf '%q' "$a")"; done   # 逐参 %q，别拼成 "$*" 后靠引号碰运气
        out="$(wsl_run "$cmd")"
        rc=$?
        printf '%s\n' "$out" | tr -d '\015'                        # wsl.exe 会注入 CR
        return $rc                                                  # 必须显式回传
    fi
    docker "$@"
}
```

两个坑必须同时满足，否则包装会被当成「永远成功」：

- **退出码**：`… | tr` 的 `$?` 是 `tr` 的，`if dkr info …` / `dkr ps | grep -q` 会恒真。所以先存 `rc` 再 `return $rc`。
- **CR**：`wsl.exe` 输出夹 `\r`（有时还夹 NUL，需要 `tr -d '\0'`），格式化比较（`grep -qx`、`[ "$x" = "y" ]`）会莫名不匹配。
  写这条命令时用八进制 `'\015'`，不要用 `'\r'` —— 经某些编辑/补丁工具往返后 `\r` 会变成真 CR 字符，语法直接断。

## 验收姿势（真机，不接受「语法过就算」）

改前先跑一次留基线，改后同一命令对比计数：

```
改前：[FAIL] 找不到 docker CLI / [WARN] 没有 orzmc-* 容器：平台层从未启动过 / FAIL 1 / WARN 1 / OK 10
改后：[ OK ] docker CLI（WSL 后端，经 wsl.exe 调用）: 29.10.0 / daemon 29.10.0 / compose 5.8.0
      [ OK ] 容器 5/5 在运行 / 端口 25565·19132·23333·18091 已发布 / WARN 1 / OK 18 —— 无阻断项
```

剩下的那一条 WARN（面板托管的 `orzmc-velocity` 没有 compose 标签）属预期，不要为了「零 WARN」去改判据。
另外：`dkr` 类的改动一定要在同一个后端上验证两件事 —— ① 只读子命令（doctor/status）结论正确；
② `up` 跑一遍确认**没有容器被意外重建**（输出全是 `Container xxx Running`）。
