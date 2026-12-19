#!/usr/bin/env python3
"""
MCSM docker 实例：从宿主直连面板 API 启动实例 + 就绪验收。

为什么不用 curl：需要读多个 User JSON 逐个试 apiKey、解析节点 uuid、
轮询磁盘 latest.log、再用 RCON 验活 —— 一条命令跑完比手工拼快得多。

用法：
  python mcsm_start_verify.py --status
  python mcsm_start_verify.py --open [--instance 716c2f...] [--data-root E:/orzmc]

退出码：0=已运行/启动成功  1=启动失败或超时  2=参数/凭据不可用
"""
import argparse
import glob
import json
import os
import re
import socket
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PAPER = "716c2fb712154c36ba5ab0f1480d3f87"
FOLIA = "8A932DD47F4D42AAAD6A6A9A5FAD2A91"


def http(base, path, key, params=None, method="GET", timeout=60):
    p = {"apikey": key}
    p.update(params or {})
    url = base.rstrip("/") + "/" + path.lstrip("/") + "?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return {"status": e.code, "data": "http error"}
    except Exception as e:
        return {"status": None, "data": repr(e)[:200]}


def candidates(data_root):
    """(userName, apiKey) 列表；先 admin 后其它（实测 joker 可能已轮换）。"""
    pattern = os.path.join(data_root, "mcsmanager", "web", "data", "User", "*.json")
    out = []
    for f in glob.glob(pattern):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        k = (d.get("apiKey") or "").strip()
        if k:
            out.append((d.get("userName") or os.path.basename(f), k))
    out.sort(key=lambda x: 0 if x[0] == "admin" else 1)
    return out


def pick(base, users):
    for who, key in users:
        r = http(base, "api/overview", key, timeout=15)
        if r.get("status") == 200:
            return who, key
        print(f"  key[{who}] rejected: {str(r.get('data'))[:60]}")
    return None, None


def rcon_list(inst_dir):
    props = os.path.join(inst_dir, "server.properties")
    if not os.path.exists(props):
        return None
    d = {}
    for line in open(props, encoding="utf-8", errors="replace"):
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    if d.get("enable-rcon") != "true" or not d.get("rcon.password"):
        return None
    port = int(d.get("rcon.port") or 25575)
    pw = d["rcon.password"]

    def pkt(rid, typ, body):
        payload = struct.pack("<ii", rid, typ) + body.encode("utf-8") + b"\x00\x00"
        return struct.pack("<i", len(payload)) + payload

    try:
        s = socket.create_connection(("127.0.0.1", port), 5)
        s.settimeout(5)
        s.sendall(pkt(1, 3, pw))
        s.sendall(pkt(2, 2, "list"))
        data = s.recv(8192)
        s.close()
        return data[12:].decode("utf-8", "replace").strip("\x00 \r\n")
    except Exception as e:
        return f"rcon failed: {e!r}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=os.environ.get("ORZMC_DATA_ROOT", r"E:\orzmc"))
    ap.add_argument("--base", default="http://127.0.0.1:23333")
    ap.add_argument("--instance", default=PAPER)
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args()

    who, key = pick(a.base, candidates(a.data_root))
    if not key:
        print("no usable apiKey in web/data/User/*.json (or panel unreachable)")
        return 2
    print(f"auth ok as {who}")

    svc = http(a.base, "api/service/remote_services_list", key)
    nodes = svc.get("data") or []
    if not nodes:
        print("no daemon node:", str(svc)[:120])
        return 2
    dn = next((n["uuid"] for n in nodes if n.get("available")), nodes[0]["uuid"])

    inst = http(a.base, "api/instance", key, {"daemonId": dn, "uuid": a.instance})
    d = inst.get("data")
    if not isinstance(d, dict):
        print("instance query failed:", str(inst)[:160])
        return 2
    cfg = d.get("config") or {}
    print(f"instance={cfg.get('nickname')} status={d.get('status')} players={(d.get('info') or {}).get('currentPlayers')}")

    if d.get("status") == 3:
        print("already running")
    elif a.open:
        r = http(a.base, "api/protected_instance/open", key, {"uuid": a.instance, "daemonId": dn}, method="POST")
        print("open ->", r.get("status"), str(r.get("data"))[:80])
        if r.get("status") != 200:
            return 1
    else:
        return 0 if a.status else 1

    log = os.path.join(a.data_root, "mcsmanager", "daemon", "data", "InstanceData",
                       a.instance, "logs", "latest.log")
    t0 = time.time()
    while time.time() - t0 < a.timeout:
        try:
            txt = open(log, encoding="utf-8", errors="replace").read()
        except FileNotFoundError:
            txt = ""
        m = re.findall(r"Done \([0-9.]+s\)! For help", txt)
        if m:
            print(f"ready after ~{int(time.time() - t0)}s: {m[-1]}")
            out = rcon_list(os.path.dirname(os.path.dirname(log)))
            print("rcon list ->", out)
            return 0
        time.sleep(8)
    print("timed out waiting for '! For help' — check latest.log tail")
    return 1


if __name__ == "__main__":
    sys.exit(main())
