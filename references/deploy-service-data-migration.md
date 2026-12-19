# 服务搬到新主机（数据搬家 / 旧机下线）

以 OrzMusic 从本机迁到 ECS 为例；判据与坑对不同服务通用。

## 0. 先证明「对面真的在服务」，别信健康接口

- **同版本同 commit 不能证明是谁在答**：两端都跑同一镜像时，`/api/health` 的 `version`/`commit` 完全一致。
- Clash/TUN 环境下 `nslookup` 返回 `198.18.x` 假地址，看不出归属 → 用 DoH 读真实 A 记录：
  `curl -s "https://223.5.5.5/resolve?name=<域名>&type=A"`（备用 `https://doh.pub/dns-query?name=…&type=A`）。
- 直连源站验证不经过代理：`curl -s --resolve <域名>:443:<ip> https://<域名>/api/health`。
- **真正的判据是数据量**：`/api/songs?limit=1` 的 `metadata.total`。新机 `0` 而本机 `5533`，说明只是服务起来了、库没搬。

## 1. 盘点真实数据源（部署目录里的 data 常常是空的）

- `MUSIC_DIR` 指向的源目录可能是 0 字节空壳，真实内容在容器卷里 → `find <dir> -type f | wc -l` 先数一遍再决定搬什么。
- OrzMusic 0.1.x 存储解剖：
  - DB：容器 `orzmusic-db-1`，账号/库名在 `docker-compose.yml` 里 **`vapor_username` / `vapor_database`**（不是 `postgres`，用错直接 `role does not exist`）。
  - CAS 卷：`orzmusic_cas_data`，布局 `<sha256前2位>/<sha256>.<ext>`，一个对象一份原始文件（5575 文件 ≈ 5533 曲 + 冗余）。
  - `songs` 表只有 `sha256 / file_format / title / artist_id / album_id`，**没有路径列** —— DB 与 CAS 只能靠 sha256 关联。
  - 先数 `albums` / `playlists` / `playlist_songs`：为 0 时「只重建曲库不导 DB」不会丢用户内容，这个结论要在汇报里写明。
- 目标机要能装下约 **2 倍体积**：上传一份 + 新机扫描后在 CAS 再存一份。

## 2. 源目录已空时：从 CAS + DB 元数据重建平铺曲库

`scripts/orzmusic_rebuild_library.sh`（本技能自带）：导出 `sha256/format/title/artist` TSV → 按 `Artist - Title.ext` 从 CAS 复制成可重扫目录。

- 导出必须走 `COPY … WITH (format text)`，且**不要用 `E'\t'`**：经 `wsl -e docker exec … -c "…"` 这种嵌套引号传下去会被吃掉（报 `type "e" does not exist`）。用 `regexp_replace(col,'[\t\n\r]+',' ','g')` 清掉制表符/换行。
- 导出后校验列数恒定：`awk -F'\t' '{print NF}' /tmp/map.tsv | sort -u` 只有一个值才继续，否则 `while IFS=$'\t' read` 会整体错列。
- 文件名要清掉 `/ \ : * ? " < > |` 与控制字符、截断到可读长度、同名加 `-2`（Windows/EXT4 大小写与非法字符都不同）。
- 复制完打印 `copied/missing` + `du -sh`，再用扩展名直方图与 `/api/songs/formats` **逐项比对数量相等**——这是「一份没漏」的唯一硬证据。

## 3. 推送到新主机

- **git-bash 没有 rsync**：推送在 WSL 里做；把命令写进 `.sh` 再 `wsl -e bash /mnt/c/…/push.sh`，比在 `wsl -e bash -lc "…"` 里堆引号可靠。
- 受限入站（`command="rrsync -wo /opt/x",restrict`）：远端路径写 `.`；`rrsync` 报路径非法就改成 `root@host:`（冒号后留空）。这种 key 只能写、不能读/开 shell，别设计成需要远端 `ls` 的流程。
- 密钥：**在 WSL 里原生 `ssh-keygen` 生成**（`~/.ssh` 700、私钥 600）。从 `/mnt/c/...` 拷私钥不成立——drvfs 挂载给不 600，ssh 会以 bad permissions 拒绝；而往 `~/.ssh` 里 `cp`/`chmod` 这类命令容易被审批拦下。
- 白名单未加时**只试探一次**：必然 `Permission denied (publickey)` + `rsync error … (code 255)`，这是预期结果，直接汇报，别重试。
- 要交给对方的汇报件：公钥整行、数据清单（绝对路径/文件数/总大小/格式分布/迁移前 `/api/songs/formats` JSON 基准）、试探输出末尾几行。带 `--partial` 便于续传。

## 4. 旧机清理是最后一步，且要过闸门

- 源目录为 0 字节时，**本机的 CAS/DB 卷就是唯一副本**，直接删 = 永久丢失。先列「迁移 / 只清容器保留卷 / 全清」三选项让用户拍板，默认推荐先迁移并验收。
- 只有「新机数据量对得上 + 能播放」之后才删本机；删前把 `du -sh`、卷大小、`ls` 证据给用户，删后用挂载点断言确认容器已不再指向旧目录。
- 域名切走后才可删本机反代站点块，判据同样是 DoH 的真实 A 记录（不是健康接口的版本号）。
- 反代站点块常只在 `caddy` 容器内的 autosave 里可见：`grep -o '"host":[^]]*' <DATA_ROOT>/caddy/config/caddy/autosave.json`，别忘了源配置也要改，否则下次 apply 又长回来。
