#!/bin/bash
# MCSManager 实例启停/命令/控制台日志（docker 型实例）
# 用法: mcsm.sh <open|stop|restart|kill|command|outputlog> [uuid] [daemonId] [命令...]
#
# 关键事实（实测）：
#   - apiKey 必须放【查询串】(?apikey=)，放 header 一律 403 [Forbidden] 参数不正确或非法访问实例
#   - 启动路由是 open，不是 start；uuid / daemonId 必填（缺 uuid 回 400 Validator failed）
#   - docker 型实例停止后容器被删除 → docker start 无效，只能走 API open
#   - web 容器通常不发布端口 → 必须从容器内部发请求（docker exec node）
set -u

ACTION="${1:-open}"
UUID="${2:-}"
DAEMON="${3:-}"
shift 3 2>/dev/null || shift $#
CMD="$*"

WEB="${MCSM_WEB_CONTAINER:-orzmc-mcsmanager-web}"
PORT="${MCSM_WEB_PORT:-23333}"

if [ -z "$UUID" ]; then
  echo "用法: mcsm.sh <open|stop|restart|kill|command|outputlog> [uuid] [daemonId] [命令...]" >&2
  exit 2
fi

# 从 web 容器的用户 JSON 读 apiKey（不打印、不落盘）；管理员 key 在 daemon 的 Config/global.json
exec docker exec -e ACTION="$ACTION" -e UUID="$UUID" -e DAEMON="$DAEMON" -e CMD="$CMD" -e PORT="$PORT" "$WEB" node -e '
const fs = require("fs");
const dir = "/opt/mcsmanager/web/data/User";
let key = null, daemon = process.env.DAEMON;
for (const f of fs.readdirSync(dir)) {
  if (!f.endsWith(".json")) continue;
  const u = JSON.parse(fs.readFileSync(dir + "/" + f, "utf8"));
  if (u && u.apiKey) { key = u.apiKey; if (!daemon && u.daemonId) daemon = u.daemonId; }
}
if (!key) { console.error("未在 web 容器 " + dir + " 找到 apiKey"); process.exit(1); }
if (!daemon) { console.error("缺 daemonId（第三参或用户 JSON 的 daemonId）"); process.exit(1); }

const a = process.env.ACTION;
const qs = new URLSearchParams({ apikey: key, uuid: process.env.UUID, daemonId: daemon });
let path = "/api/protected_instance/" + a;
if (a === "command") { path = "/api/protected_instance/command"; qs.set("command", process.env.CMD); }
if (a === "outputlog") { path = "/api/protected_instance/outputlog"; }
const url = "http://127.0.0.1:" + process.env.PORT + path + "?" + qs.toString();
fetch(url).then(async r => { console.log(r.status, (await r.text()).slice(0, 4000)); })
  .catch(e => { console.error("请求失败:", e.message); process.exit(1); });
'
