# 换插件 jar 并重启测试服实例

OrzMC 测试服的每个实例是 WSL2 Ubuntu 里一个独立容器，由 MCSManager daemon 起，
**不在 Windows 进程列表里**。换 jar、重启、查日志都按下面的路径走。

## 1. 先确认实例在跑、jar 在哪

```bash
wsl.exe -d Ubuntu -e sh -c 'docker ps --format "{{.Names}}\t{{.Image}}"' | tr -d '\0'
```

容器名 = `MCSM-<实例UUID 前 6 位>`（如 `MCSM-716c2f` = Paper lobby、`MCSM-8A932D` = Folia survival）。

宿主机数据目录直接就是挂载源：

```
/mnt/e/orzmc/mcsmanager/daemon/data/InstanceData/<UUID>  ->  /server   (容器内)
```

所以换 jar 就是改宿主机 `.../InstanceData/<UUID>/plugins/<Plugin>-<ver>.jar`，
再用 `docker exec <容器> ls -l /server/plugins/...` 确认容器内看得见同一个文件。

> 坑：`tasklist | grep java` / `Get-CimInstance Win32_Process java.exe` 在宿主机上是**空的**，
> 因为 JVM 跑在 WSL 容器内。判断服务在不在，只看 `docker ps`。

## 2. 备份（换 jar 前必做）

```bash
cp -p $D/$i/plugins/X.jar $D/$i/plugins/X.jar.bak-<日期>
tar -czf $D/$i/plugins/X-shop-backup-<日期>.tgz -C $D/$i/plugins X/shop
```

第二个是为了防**新 jar 重新释放样例配置覆盖运行时改动**（插件把 `resources/` 下的样例
写到 `plugins/X/` 时，有时是覆盖而不是“不存在才写”）。重启后对比一次，被盖了直接从 tgz 还原。

## 3. 重启（**必须走面板，不要 `docker restart`**）

调用面板 API：`POST /api/protected_instance/stop` → 轮询 status 变 0 → `POST /api/protected_instance/open`（面板 `127.0.0.1:23333`，凭据抳取方式同 `references/mcsm-backend.md`，不在文档里写实例值）。

- 🔴 **`docker restart`/`docker stop`/`docker rm` 对面板托管容器是禁忌**：daemon 认为状态不一致会去「纠正」，
  表现为「此容器的开放端口配置有误」、端口 already allocated，清理失败时直接删容器、实例变 stopped，入口整段消失。
  **换 jar 场景的正确顺序是「面板 stop → 覆盖文件 → 面板 open」**（实例停止态才能安全覆盖 jar）。
- `open` 返回 200 只代表已下发，就绪看日志 `Done (`（Paper/Folia 均 ~110s）。
- `daemonId` 必须是 `/api/service/remote_services_list` 返回的 `uuid` 字段（写错会得到「初始化失败，远程节点不存在」）。

## 4. 验证

```bash
# 启动完成（Paper ~107s、Folia ~85s）
grep -a "Done (" $D/$i/logs/latest.log | tail -1
# 插件自身问题
grep -a "EzShops" $D/$i/logs/latest.log | grep -aiE "warn|error|exception|outside the menu" | tail -20
```

换版验收至少看四项：插件 enable 无异常、菜单能打开且缺失项回位、写盘类功能（交易/统计）
真的产生记录、日志里原有的告警消失。回滚 = 把 `.bak-<日期>` 改回原名再走面板 stop→open。

## 5. 实例“自己停了”的取证顺序

刚验收完的实例过几分钟变成 stopped、容器也不在，先分是**人停的**还是**崩的**：

1. `grep -aE "System chat: Stopping the server|Stopping server" <实例>/logs/latest.log | tail`
   —— 有 `System chat: Stopping the server` = **有人往控制台敲了 `stop`**（面板 console 或命令行），
   不是 OOM/崩溃/资源被抢；真崩溃会带 `Exception`/`OutOfMemory`/`Killed` 或缺少正常停机行。
2. `$DATA_ROOT/mcsmanager/daemon/logs/current.log` 里找 `/instance/stop` 的**发起会话**
   （形如 `会话 …(::ffff:172.18.0.4)/instance/stop`，该网段 = 面板 web 容器，即面板发起的操作）。
3. **web 侧 `web/logs/current.log` 不记 API 调用**，别在那里找证据，会空手而归。

判读纪律：取证不到发起人时，如实写「某次面板/控制台 stop，未归因」，把实例拉起来 + 重跑验收；
**不要把它当成自己流程的 bug 去重做安装**（安装流程早已验收通过，停机是独立事件）。
