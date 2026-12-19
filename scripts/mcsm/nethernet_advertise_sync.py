#!/usr/bin/env python3
"""同步 Geyser builtin 信令的 advertise-addresses 到当前公网 IP。

背景：公网 IP 来自动态域名（DDNS）时，必须有人盯着 A 记录变化并改写配置——Geyser
只在信令启动时解析一次地址，运行中不会自己跟。

**为什么写 IP 不写域名**：配置注释确实允许 hostname，但本机跑 Clash TUN 时系统 DNS
可能把域名解成 198.18.x 假 IP（按规则表命中，随时可能回潮），一旦如此下发出去的就是
死地址；写数字 IP 不依赖运行时解析，故障面最小。

用法：
  python nethernet_advertise_sync.py --dry -v   # 只报告
  python nethernet_advertise_sync.py            # 变更时改写 + geyser reload
配置：改下面的 DOMAIN / INSTANCES / MCSM_DIR 三处。

⚠️ 本副本对应 **off 直连拓扑**（`EAGLER_MODE=off`，Geyser 跑在各实例的
`plugins/Geyser-Spigot/`，可用 `geyser reload` 热重载）。入口切到代理模式
（`orzmc-velocity` + Geyser-Velocity）后必须改三点，否则会静默空转：
  1. 目标路径 → `<DATA_ROOT>/eagler/proxy/plugins/Geyser-Velocity/config.yml`；
  2. advertise 写 `["<局域网IP>", "<公网IP>:<信令端口>"]`（端口 = `webrtc-port>0 ?
     webrtc-port : port`），而不是单条 `ip:port`；
  3. 没有可用 RCON → 重新拉起信令只能 `docker restart <代理容器>`，**先数人、0 人才动**
     （有人在线只报警，并对同一批待办去重，否则每 15 分钟刷同一条告警）。
另外 `java_players()` 类函数读 status 包时必须循环读 varint 长度，按单字节读会错位、
永远拿不到 online 数。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

DOMAIN = "example.com"                       # 指向本机公网 IP 的动态域名
MCSM_DIR = r"E:/orzmc/mcsmanager"
PANEL = "https://mcs.example.com"
INSTANCES = [
    # (昵称, 实例 UUID, advertise 用的宿主 webrtc 端口)
    ("instance-a", "<uuid-a>", 19134),
    ("instance-b", "<uuid-b>", 19135),
]


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}")


def resolve_a(domain: str) -> str:
    """DoH 查 A 记录。Clash TUN 会把普通 DNS 变成 198.18.x，必须走 DoH。"""
    for url, qs in (
        ("https://1.1.1.1/dns-query", {"name": domain, "type": "A"}),
        ("https://dns.alidns.com/resolve", {"name": domain, "type": "1"}),
    ):
        try:
            req = urllib.request.Request(
                url + "?" + urllib.parse.urlencode(qs),
                headers={"accept": "application/dns-json", "User-Agent": "nethernet-sync/1.0"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode())
            ips = [a["data"] for a in data.get("Answer", []) if a.get("type") == 1]
            ips = [ip for ip in ips if not ip.startswith("198.18.")]
            if ips:
                return ips[0]
        except Exception:  # noqa: BLE001
            continue
    raise RuntimeError("DoH 解析失败（1.1.1.1 / alidns 均无 A 记录）")


def config_path(uuid: str) -> str:
    return f"{MCSM_DIR}/daemon/data/InstanceData/{uuid}/plugins/Geyser-Spigot/config.yml"


def read_advertised(path: str) -> str | None:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r'^\s*advertise-addresses:\s*\[\s*["\'](.*?)["\']', text, re.MULTILINE)
    return m.group(1) if m else None


def write_advertised(path: str, value: str) -> None:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new, n = re.subn(
        r"^(\s*advertise-addresses:\s*).*$",
        lambda m: f'{m.group(1)}["{value}"]',
        text,
        count=1,
        flags=re.MULTILINE,
    )
    if n != 1:
        raise RuntimeError(f"未找到 advertise-addresses 行：{path}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)


def mcsm_credentials() -> tuple[str, str]:
    key = ""
    for p in glob.glob(f"{MCSM_DIR}/web/data/User/*.json"):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if d.get("apiKey"):
            key = d["apiKey"]
            break
    if not key:
        raise RuntimeError("找不到面板 apikey")
    daemons = glob.glob(f"{MCSM_DIR}/web/data/RemoteServiceConfig/*.json")
    if not daemons:
        raise RuntimeError("找不到 RemoteServiceConfig（daemonId）")
    return key, os.path.splitext(os.path.basename(daemons[0]))[0]


def geyser_reload(key: str, daemon_id: str, uuid: str) -> str:
    """只重载 Geyser（不重启实例），普通用户 apikey 即可；key 必须放查询串。"""
    url = f"{PANEL}/api/protected_instance/command?" + urllib.parse.urlencode(
        {"daemonId": daemon_id, "uuid": uuid, "command": "geyser reload", "apikey": key}
    )
    req = urllib.request.Request(
        url,
        data=b"{}",
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "Mozilla/5.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return f"HTTP {r.status}"
    except Exception as exc:  # noqa: BLE001
        return f"失败: {exc}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    ip = resolve_a(DOMAIN)
    if args.verbose:
        log(f"{DOMAIN} -> {ip}")

    changed: list[tuple[str, str]] = []
    for name, uuid, port in INSTANCES:
        path = config_path(uuid)
        want = f"{ip}:{port}"
        cur = read_advertised(path)
        if cur == want:
            log(f"OK   {name}: {want}")
            continue
        changed.append((name, uuid))
        if args.dry:
            log(f"DRY  {name}: {cur} -> {want}")
            continue
        write_advertised(path, want)
        log(f"WROTE {name}: {cur} -> {want}")

    if args.dry or not changed:
        return 0
    key, daemon_id = mcsm_credentials()
    for name, uuid in changed:
        log(f"RELOAD {name}: {geyser_reload(key, daemon_id, uuid)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
