#!/usr/bin/env python3
"""无客户端验活：用真实 MC 协议登录代理/服务器，打印收到的可读文本并保持在线。

用途（比开客户端快得多）：
  1. 验「玩家默认落到哪个后端」——同时看代理日志的 `[server connection] X -> <后端> has connected`。
  2. 验大厅/子服的进服消息、可点按钮命令（打印文本里能看到 `/server xxx`、`click_event`）。
  3. 连上后保持在线，供控制台 `send <名字> <后端>` 验后端键是否登记（见 SKILL §8a）。

协议号与包 id 默认按 26.3 (777) 写：config 阶段 0x01 ping / 0x02 disconnect / 0x03 finish / 0x04 keepalive / 0x0F select-known-packs；
play 阶段的包 id 版本间全变，所以本脚本**不解析 play 包 id**，只把包体当文本扫（不做任何要 id 的主动动动作）。
换版本时只要 --protocol 跟着改；config 阶段失败时先怀疑 0x0F/0x03 这两个 id 漂了。

注意：play 态不回 keepalive，约 15s 后必被踢——--hold 别超这个数；要长时间在线就查该版本的 keepalive id。

用法：
  python mc_login_probe.py 127.0.0.1 25565 Probe
  python mc_login_probe.py 127.0.0.1 25565 Probe --protocol 769 --hold 5
退出码 0 = 已完成一次登录尝试（不代表进服成功，看打印内容与代理日志）。
"""
import argparse
import hashlib
import socket
import struct
import sys
import time
import zlib


def vw(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out


def mcstr(s):
    b = s.encode()
    return vw(len(b)) + b


def read_varint_buf(data, i):
    n = shift = 0
    while True:
        b = data[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n, i


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("closed")
        buf += chunk
    return buf


def recv_varint_sock(sock):
    n = shift = 0
    while True:
        b = sock.recv(1)
        if not b:
            raise EOFError("closed")
        n |= (b[0] & 0x7F) << shift
        shift += 7
        if not b[0] & 0x80:
            return n


def read_packet(sock, threshold):
    """读一帧，返回 (packet_id, payload)。threshold 非 None 时去压缩。"""
    data = recv_exact(sock, recv_varint_sock(sock))
    if threshold is not None:
        _, i = read_varint_buf(data, 0)
        body = data[i:]
        data = zlib.decompress(body) if len(body) and data[0] != 0 else body
    pid, i = read_varint_buf(data, 0)
    return pid, data[i:]


def send_packet(sock, pid, payload, threshold):
    body = vw(pid) + payload
    if threshold is not None:
        body = vw(0) + body      # Set Compression 之后每个包都带内层长度（0=未压缩）
    sock.sendall(vw(len(body)) + body)


def offline_uuid(name):
    raw = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode()).digest())
    raw[6] = (raw[6] & 0x0F) | 0x30
    raw[8] = (raw[8] & 0x3F) | 0x80
    return bytes(raw)


def printable(payload):
    txt = payload.decode("utf-8", "replace")
    keep = sum(c.isprintable() or c.isspace() for c in txt)
    return txt if keep > len(txt) * 0.9 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("port", type=int)
    ap.add_argument("name")
    ap.add_argument("--protocol", type=int, default=777, help="客户端协议号，26.3=777")
    ap.add_argument("--hold", type=float, default=8.0, help="进 play 后保持在线的秒数（<15）")
    args = ap.parse_args()

    sock = socket.create_connection((args.host, args.port), timeout=10)
    hs = (vw(0) + vw(args.protocol) + mcstr(args.host)
          + struct.pack(">H", args.port) + vw(2))
    sock.sendall(vw(len(hs)) + hs)
    login = vw(0) + mcstr(args.name) + offline_uuid(args.name)
    sock.sendall(vw(len(login)) + login)
    sock.settimeout(10)

    threshold = None
    pid, payload = read_packet(sock, threshold)
    if pid == 0x00:
        print("DISCONNECT:", payload[read_varint_buf(payload, 0)[1]:].decode("utf-8", "replace"))
        return 0
    threshold, _ = read_varint_buf(payload, 0)      # Set Compression
    read_packet(sock, threshold)                    # Login Success
    send_packet(sock, 0x03, b"", threshold)         # Login Acknowledged -> config 阶段

    state = "config"
    deadline = time.time() + 20
    texts = []
    while time.time() < deadline:
        try:
            pid, payload = read_packet(sock, threshold)
        except (EOFError, socket.timeout):
            break
        if state == "config":
            if pid == 0x0F:                          # Select Known Packs -> 回一份
                send_packet(sock, 0x07, vw(1) + mcstr("minecraft") + mcstr("core") + mcstr("26.3"), threshold)
            elif pid == 0x03:                        # Finish Configuration
                send_packet(sock, 0x03, b"", threshold)
                state = "play"
                deadline = time.time() + args.hold
            elif pid == 0x04:                        # config keepalive -> 原包回
                send_packet(sock, 0x04, payload, threshold)
            elif pid == 0x02:
                print("kick during config")
                break
        else:
            txt = printable(payload)
            if txt and len(txt) > 6:
                texts.append(txt)
                print("[play]", txt.replace("\n", " ")[:400])

    print(f"state={state} play_packets_with_text={len(texts)}")
    if "/server" not in " ".join(texts):
        print("提示：没看到 /server 相关文本。大厅未接入、或 play 包文本在这版协议里不是明文、或被过早结束。")
    sock.close()
    print("保持期间请配合读代理日志：`[server connection] %s -> <后端> has connected`" % args.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
