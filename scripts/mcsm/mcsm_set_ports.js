#!/usr/bin/env node
// 改 MCSManager docker 型实例的 docker.ports：走 daemon 自身 socket.io 协议
// （无需 panel admin apiKey、无需停 daemon）。
//
// 用法（在 web 容器里跑，它自带 socket.io-client）：
//   docker cp mcsm_set_ports.js <web容器>:/tmp/
//   docker exec -i <web容器> node /tmp/mcsm_set_ports.js <instanceUuid> 25565:25565/tcp,19132:19132/udp          # dry-run
//   docker exec -i <web容器> node /tmp/mcsm_set_ports.js <instanceUuid> 25565:25565/tcp,19132:19132/udp --apply  # 写入
//   docker exec -i <web容器> node /tmp/mcsm_set_ports.js <instanceUuid> --show                                # 只看当前值
//
// 环境变量：
//   DAEMON_URL  daemon 地址，默认 http://orzmc-mcsmanager-daemon:24444
//   DAEMON_KEY  daemon key，默认读 /opt/mcsmanager/daemon/data/Config/global.json 的 key 字段

function loadIo() {
  const candidates = [
    '/opt/mcsmanager/web/node_modules/socket.io-client',
    '/opt/mcsmanager/daemon/node_modules/socket.io-client',
    'socket.io-client',
  ];
  for (const c of candidates) {
    try { return require(c); } catch (e) { /* 试下一个 */ }
  }
  throw new Error('socket.io-client 找不到：从 web 容器（/opt/mcsmanager/web）里跑，或 npm i socket.io-client');
}

function loadKey() {
  if (process.env.DAEMON_KEY) return process.env.DAEMON_KEY;
  const fs = require('fs');
  const cfg = JSON.parse(fs.readFileSync('/opt/mcsmanager/daemon/data/Config/global.json', 'utf8'));
  const k = cfg.key || (cfg.global && cfg.global.key);
  if (!k) throw new Error('global.json 里没有 key 字段');
  return k;
}

function parsePorts(s) {
  return String(s).split(',').map(x => x.trim()).filter(Boolean)
    .map(x => (/\/(tcp|udp)$/i.test(x) ? x : x + '/tcp'));
}

async function main() {
  const argv = process.argv.slice(2);
  const apply = argv.includes('--apply');
  const show = argv.includes('--show');
  const rest = argv.filter(a => !a.startsWith('--'));
  const [uuid, portList] = rest;
  if (!uuid) {
    console.error('用法: node mcsm_set_ports.js <instanceUuid> <port,port,...> [--show|--apply]');
    process.exit(2);
  }

  const io = loadIo();
  const url = process.env.DAEMON_URL || 'http://orzmc-mcsmanager-daemon:24444';
  const s = io(url, { path: '/socket.io', transports: ['websocket'], reconnection: false, timeout: 10000 });

  let seq = 0;
  const req = (event, data, ms = 15000) => new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('超时: ' + event)), ms);
    s.once(event, p => { clearTimeout(t); resolve(p); });
    s.emit(event, { uuid: 'c' + (++seq), status: 200, event, data });
  });

  await new Promise((res, rej) => { s.on('connect', res); s.on('connect_error', rej); });

  const a = await req('auth', loadKey());
  if (a && a.status !== 200) throw new Error('auth 失败: ' + JSON.stringify(a));

  const det = await req('instance/detail', { instanceUuid: uuid });
  if (!det || det.status !== 200) throw new Error('instance/detail 失败: ' + JSON.stringify(det));
  const config = det.data.config || det.data;
  const before = (config.docker && config.docker.ports) || [];
  console.log('当前 docker.ports:', JSON.stringify(before));

  if (show || !portList) { s.close(); return; }

  const after = parsePorts(portList);
  console.log('目标 docker.ports:', JSON.stringify(after));
  if (JSON.stringify(after) === JSON.stringify(before)) {
    console.log('无变化，跳过写入');
    s.close(); return;
  }
  if (!apply) {
    console.log('[dry-run] 未写入；加 --apply 才提交（写入后需重启该实例才生效）');
    s.close(); return;
  }

  config.docker = config.docker || {};
  config.docker.ports = after;
  const up = await req('instance/update', { instanceUuid: uuid, config });
  if (!up || up.status !== 200) throw new Error('instance/update 失败: ' + JSON.stringify(up));

  // 写操作必须回读确认（不能只看 status:200）
  const det2 = await req('instance/detail', { instanceUuid: uuid });
  const now = ((det2.data.config || det2.data).docker || {}).ports;
  console.log('回读 docker.ports:', JSON.stringify(now));
  if (JSON.stringify(now) !== JSON.stringify(after)) throw new Error('回读不一致，写入未生效');
  console.log('OK：配置已落盘。重启实例后新端口映射才生效（面板 /api/protected_instance/stop|open）');
  s.close();
}

main().catch(e => { console.error('失败:', e.message); process.exit(1); });
