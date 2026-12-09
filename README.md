# CarPlay 超速 → ID.Light 亮黄灯（截屏读图版）

开车用 CarPlay 高德导航，一旦出现超速提示（**速度圈变红**，或整屏泛红闪烁），车内 ID.Light 灯光精灵立刻亮**黄灯**，6 秒后自动熄灭。点亮延迟约 0.7~0.9 秒。

不刷机、不改系统镜像、不改车辆配置，只操作车机自带的两个 REST 服务（截图 + 灯效队列），可一键回滚。

在 **大众 ID.3（Exynos Auto V9 车机）** 上完整跑通并路试验证。

## 这套和 [idlight-speed-warn](https://github.com/qdlrc/idlight-speed-warn) 有什么区别

两套方案解决同一个问题，但数据来源完全不同，适合不同的人：

| | **本仓库（截屏读图）** | [idlight-speed-warn](https://github.com/qdlrc/idlight-speed-warn)（读服务） |
|---|---|---|
| 数据来源 | 截屏 → 看高德画面上有没有红圈 | 直接读车机 `speedLimit` + `vehcledata` 车速 |
| 需要什么 | **U 盘必须常插**、CarPlay 高德在导航 | 不需要 U 盘、不需要开导航、不需要 CarPlay |
| 判定口径 | 高德自己认为你超速了 | 表显车速 ≥ 地图限速 × 1.08 |
| 能不能识别临时限速牌 | 能（高德识别了就能） | 不能（只认地图数据） |
| 稳定性 | 高德改版挪了速度圈就要重新标定 | 服务接口稳定，不随界面变 |
| 开销 | 约 0.165 核、U 盘每秒写 1 MB | 约 1 秒一次 HTTP，开销可忽略 |
| 适合谁 | 只信高德判红、或车机没有可读限速字段的车型 | 想稳定、长期无人维护 |

**为什么会有这一版**：有些车型/固件读不到地图限速，或者限速数据太旧。那就退一步——高德已经把"超速"渲染成红色了，直接看屏幕。代价是要占一个 U 盘。

## 已验证环境

| 项 | 值 |
|---|---|
| 车型 | 大众 ID.3（MEB 平台） |
| 车机 | Exynos Auto V9 + Linux 4.14 aarch64 + Yocto + Weston 1.9 |
| 运行时 | 车机自带 **Python 2.7** + `gst-launch-1.0` + `curl` |
| 权限 | root，SSH 免密（示例 `root@10.173.189.1`） |
| 存储 | **U 盘常插**（截图只能落盘到 U 盘）；可写分区 `/lge/app_rw` |
| 实测 | 68 分钟连续运行、5513 帧，触发与熄灭正常、重启自动拉起 |

`mon.py` 是 **Python 2 语法**（`print "..."`）。车机的 Python 2 被裁剪过，缺 `json`、`subprocess`、`mmap`、`math`，所以脚本里全是 `os.popen` + 字符串查找，圆的采样点是提前算好写死的。

## 快速开始

```bash
git clone https://github.com/qdlrc/id-CarPlay-Speeding-Yellow.git
cd id-CarPlay-Speeding-Yellow
ssh root@<车机IP> "sh" < detect.py     # 探测参数（只读，不改任何东西）
```

五步：

```sh
# 1. 把整个目录放到车机（U 盘拷，或 base64 传输）
ssh root@<车机IP> "mkdir -p /lge/app_rw/ssh/speed-lamp"
# 见第 9 节的传输命令

# 2. 探测：打印服务地址、主屏名、purpose 32 的 uuid、U 盘路径
ssh root@<车机IP> "python /lge/app_rw/ssh/speed-lamp/detect.py"

# 3. 标定速度圈（唯一需要动手量的地方，见第 5 节）

# 4. 改 mon.py 开头标记的 5 处
#    PD_URL/API、SL/SLP、DISPNAME、R1/R2、DISC1/DISC2

# 5. 手动跑，确认出帧
ssh root@<车机IP> "python /lge/app_rw/ssh/speed-lamp/mon.py"
```

正常输出（有 `# DISP` 行，且帧号在涨）：

```
# DISP <本次开机的主屏UUID>
1796687894978 rr=0.009 r1=0/0 r2=0/0 f=1 hit=0
1796687895672 rr=0.010 r1=0/0 r2=0/0 f=2 hit=0
```

**只有 `# DISP` 没有帧行** = 截图没成功：查 U 盘、`screenshots` 目录、屏 UUID。

确认能出帧后再装自启（第 6 节）。原理细节、逐节排错都在 [`docs/教程.md`](docs/教程.md)（26 KB，14 章）。

---

## 1. 原理

```
┌────────────┐  ①POST 截图    ┌──────────────────┐
│  mon.py    │ ─────────────> │ displaymanagement│  :49600
│ 每 0.75 s  │ <── PNG 落盘 ──│                  │
│ 循环一次   │                └──────────────────┘
│            │  ②gst 缩到 156×70 RGB，判红
│            │                ┌──────────────────┐
│            │ ── ③POST 点灯 ->│ smartlight       │  :49520
└────────────┘                └──────────────────┘
```

| 用途 | 服务 | 地址 |
|---|---|---|
| 物理屏列表 | displaymanagement | `http://[::1]:49600/displaymanagement/physicalDisplays/` |
| 截图 | displaymanagement | `http://[::1]:49600/displaymanagement/screenshots/` |
| 灯效队列 | smartlight | `http://[fd53:7cb8:383:3::73]:49520/smartlight/` |

`detect.py` 会从服务注册表 `http://[::1]:80/` 里自动把这两个地址和黄色灯效的 UUID 找出来，不用手工翻。

### 1.1 截图

```bash
curl -s -g -X POST -H 'Content-Type: application/json' \
  -d '{"display":"/displaymanagement/physicalDisplays/<屏UUID>","filename":"mon","name":"mon"}' \
  'http://[::1]:49600/displaymanagement/screenshots/'
```

- 返回 201，PNG 落到 **U 盘的** `screenshots/` 目录（`/tmp/USB/PORT2/PART1/screenshots/`），落盘路径写死，所以没有 U 盘就没法工作。
- 截图是**异步单槽**的：频繁请求会 429，或者拿到半截 PNG。脚本的做法是删旧文件 → 发请求 → 轮询文件大小直到稳定且尾部是 `IEND`。
- `filename` 不要用固定名做测试：脚本每帧都会删 `mon`，用同名测试会看到 201 但文件被删掉。

### 1.2 判红

只用两个判据，红绿灯、红色限速牌、红色尾灯都会被排除在外：

**A. 速度圈变红（主判据）**

高德在 CarPlay 上有两种布局，速度圈位置不同，**两个位置每帧都算**，哪个命中都算超速（布局切换零延迟）：

| 布局 | 原图 1560×700 圆心 | 缩到 156×70 后 | 半径 |
|---|---|---|---|
| 网格式（分屏） | (216, 94) | `R1 = (22, 9)` | 56 → 5.6 |
| 全屏导航 | (777, 79) | `R2 = (78, 8)` | 59 → 5.9 |

在圆内采样点上统计红像素数 `n` 和命中的角度分箱数 `c`（12 个方向）：

```python
命中 = (n >= 18) and (c >= 5)
```

红像素判据四个条件同时满足，只判 `R>150` 会把橙色、粉色、高光都算进来：

```python
RED = lambda R, G, B: R >= 150 and G <= 80 and B <= 80 and (R - G) >= 70
```

**B. 整屏泛红（兜底）**

高德超速时会整屏泛红脉冲，用全屏红色占比 `rr >= 0.06` 兜住速度圈之外的提示样式。

任一命中 → 点灯并保持 `HOLD=6` 秒（高德泛红脉冲最长间隔约 4.5 秒，6 秒能跨过去不闪断），持续命中则每 3.2 秒续投一次，防止队列播完就灭。

### 1.3 为什么不用"哪里有红就算"

实测如此会把**路口红灯、红色限速牌、前车红色尾灯**全判成超速。必须只认这两个固定圆心的圆盘，再加"12 个方向至少覆盖 5 格"的限制（要求红得绕圈，而不是一坨红点）。

---

## 2. 灯光

```bash
# 点亮（201，Location 头给队列项 id）
curl -s -g -X POST -H 'Content-Type: application/json' \
  -d '{"name":"32","purpose":"/smartlight/purposes/55a53ccd-81c5-5e74-bcd9-8ebb49cb6746"}' \
  'http://[fd53:7cb8:383:3::73]:49520/smartlight/queuedpurposes/'

# 熄灭（DELETE 同一个 id，注意 Location 是相对路径，要拼绝对 URL）
curl -s -g -X DELETE 'http://[fd53:7cb8:383:3::73]:49520/smartlight/queuedpurposes/<id>'
```

`purpose 32` 在 2995 固件上是**黄色脉冲**，约 4 秒自然播完。**颜色由固件按 purpose 决定，我们只决定播什么、什么时候停**，不写任何颜色值。换颜色就换 `SLP` 的 UUID，`detect.py` 会把名字里带 `yellow` 的用途列出来供挑。

---

## 3. 标定：唯一需要动手量的地方

1. 车上开 CarPlay 高德导航，**分屏模式**截一张图（用 1.1 的命令），把 PNG 拷到电脑；
2. 用任意看图工具量出速度圈**圆心**像素坐标和半径；
3. 数值除以 10 就是 156×70 空间的坐标，填进 `R1`；
4. **全屏导航**再截一张，同样量一次，填进 `R2`；
5. 在电脑上（Python 3）跑采样点生成器，把整行输出贴进 `DISC1`/`DISC2`：

```bash
python gen_disc.py 216 94 56      # 圆心 x y 半径（原图坐标）
# 输出：R = (22, 9) 和一行 DISC = "..."
```

`DISC` 是预先生成的采样点表（约 150~190 个 `dx,dy,角度分箱` 三元组），因为车机没有 `math` 模块，圆内的点必须在电脑上算好。**照抄整行，不要手改。**

---

## 4. 五个必改参数

`mon.py` 开头有标记：

| 标记 | 参数 | 值从哪来 |
|---|---|---|
| 【1】 | `PD_URL` / `API` | `detect.py` 打印的 displaymanagement 地址 |
| 【2】 | `SL` / `SLP` | `detect.py` 打印的 smartlight 地址 + 黄色 uuid |
| 【3】 | `DISPNAME` | `detect.py` 打印的主屏名（ID.3 上是 `abt`，1560×700） |
| 【4】 | `R1` / `R2` | 第 3 节量出的圆心（原图坐标 / 10） |
| 【5】 | `DISC1` / `DISC2` | 第 3 节 `gen_disc.py` 的输出整行 |

屏的 UUID **不用填**——每次开机都会重新生成，脚本运行时按名字动态解析，遇到 `Bad physical` 自动重查。这是最容易踩的坑：把 UUID 写死，第一次重启后进程还在跑但永远不出帧。

---

## 5. 开机自启

根分区 `/` 是**硬件写保护**的，`remount,rw` 直接失败，装不了 systemd unit。可写的只有 `/lge/app_rw`，所以挂到车厂自己的 CarPlay 启动脚本上：

```sh
systemctl cat carplay.service | grep -i execstart
# ExecStart=/lge/app_rw/smartlink/carplay/carplay
# ExecStartPre=+/bin/sh /lge/app_rw/smartlink/carplay/carplay.sh
```

`ExecStartPre` 前面的 `+` 表示以 root 执行、且在 CarPlay 主程序之前跑，正好是挂载点。在 `carplay.sh` 末尾加：

```sh
# --- speed-lamp autostart ---
# rollback: sh /lge/app_rw/ssh/speed-lamp/rollback.sh
if [ -x /lge/app_rw/ssh/speed-lamp/run.sh ]; then
    /lge/app_rw/ssh/speed-lamp/run.sh >/dev/null 2>&1
fi
```

**这个文件不能用 `>>` 追加**（O_APPEND 被拒，报 `Permission denied`），必须先写 `/tmp` 再整体 `cp` 覆盖：

```sh
cp /lge/app_rw/smartlink/carplay/carplay.sh /tmp/cp.sh
cat >> /tmp/cp.sh <<'EOF'

# --- speed-lamp autostart ---
if [ -x /lge/app_rw/ssh/speed-lamp/run.sh ]; then
    /lge/app_rw/ssh/speed-lamp/run.sh >/dev/null 2>&1
fi
EOF
cp /tmp/cp.sh /lge/app_rw/smartlink/carplay/carplay.sh
chmod 755 /lge/app_rw/smartlink/carplay/carplay.sh
```

`run.sh` 负责单实例和崩溃重启：

- `pgrep -f "^python $MON"` 必须**锚定行首**，否则会被命令行里出现的同名字符串误判成"已有实例"，然后静默退出；
- 后台守护 `while true; do python mon.py; sleep 10; done`，异常退出 10 秒内拉起。

**装完必须真重启一次**。物理屏 UUID 每次开机都变，只有重启才能验证动态解析是否生效——不重启永远测不出来。

---

## 6. 验证

```sh
# 1) 进程数：必须是 1 个 python + 1 个守护
pgrep -cf "^python /lge/app_rw/ssh/speed-lamp/mon.py"
pgrep -cf "^sh -c while true"

# 2) 日志在出帧（关键，只有表头 = 没工作）
tail -5 /tmp/m7.log

# 3) 重启后头 3 行必须有 # DISP 和帧行
head -3 /tmp/m7.log

# 4) 幂等：反复触发启动路径，实例数必须还是 1
for i in 1 2 3 4; do sh /lge/app_rw/ssh/speed-lamp/run.sh; done
pgrep -cf "^python /lge/app_rw/ssh/speed-lamp/mon.py"
```

日志格式（`/tmp/m7.log`，CSV）：

```
ts,mR,mG,mB,rr,ex,r1px,r1cov,r2px,r2cov,frames,lag_ms,tag
1796687894978,31.2,29.8,31.1,0.009,1.4,0,0,0,0,1,-1,
```

正常行驶时 `r1/r2` 应接近 0；超速瞬间跳到 30~100，`tag` 出现 `R1`/`R2`/`FLASH` 和 `+ON`/`+REARM`/`+OFF`。

---

## 7. 性能实测

68 分钟、5513 帧连续运行：

| 项 | 数值 |
|---|---|
| CPU | **0.165 核**（16.5% 单核 / 4 核整机 4.1%） |
| 其中 python 自身 | 3.1% 单核 |
| 其中 gst 解码 + curl 子进程 | 13.4% 单核 |
| 内存 RSS | 8.5 MB（系统 0.16%） |
| 车机闪存写入 | **0**（日志全在 tmpfs 内存盘） |
| U 盘写入 | 约 1 MB/s（每帧 750 KB，写完即删） |
| 单帧耗时 | 700~850 ms |
| 点亮延迟 | 30~36 ms（计入整体 0.7~0.9 s） |
| 安装占用 | `/lge/app_rw/ssh/speed-lamp/` 约 70 KB |

开销主要不在 Python，而在"截图落盘 + gst 解码"这两个外部进程。

---

## 8. 调参

| 参数 | 默认 | 调到什么时候改 |
|---|---|---|
| `HOLD` | 6 | 灯保持秒数。>4.5 才能跨过高德泛红脉冲间隙 |
| `THRESH` | 0.06 | 全屏泛红阈值。误亮提到 0.08，漏判降到 0.05 |
| `RMIN` | 18 | 圆内红像素下限。圈变小降到 14，误判提到 25 |
| `COV` | 5 | 12 方向最少覆盖格数，调高要求红得更"绕圈" |
| `REARM` | 3.2 | 续投间隔，purpose 播完（约 4 秒）前补一次 |
| `DISPNAME` | abt | 主屏名，可用 `DISPNAME=xxx python mon.py` 覆盖 |

调参方法：**先看日志里的 `r1/r2` 数值**。正常导航接近 0；超速瞬间 30~100。如果正常行驶就有 10~17，说明 `RMIN` 偏低，容易被别的东西凑数。

`LIGHT=0` 只跑判定不点灯（干跑观察），`SAVE=1` 保存命中帧作为证据（默认关，事件图只留 60 张）。

---

## 9. 上传文件的两个坑

```sh
# 推荐：本地 base64 编码，车机解码，避开 scp 和 CRLF
base64 -w0 mon.py | ssh root@<车机IP> 'base64 -d > /lge/app_rw/ssh/speed-lamp/mon.py'

# 文本脚本必须转换行，否则 sh -n 报 syntax error near 'do'
ssh root@<车机IP> 'tr -d "\r" < /tmp/x.sh > /lge/app_rw/ssh/speed-lamp/run.sh'
```

Windows 上编辑过的 `\r\n` 传到车机，`#!/bin/sh` 会不认，报 `syntax error near 'do'`；Python 也会报 `SyntaxError`。传完先 `sh -n run.sh` 和 `python -c "compile(open('mon.py').read(),'m','exec')"` 各验一次。

---

## 10. 踩坑清单

| # | 坑 | 症状 | 解法 |
|---|---|---|---|
| 1 | 物理屏 UUID 每次开机变 | 重启后进程在跑但日志无帧，截图 400 | 按名字动态解析，`Bad physical` 时重查 |
| 2 | 截图异步单槽 | 频繁 429，或拿到半截 PNG | 判 `IEND` 尾标 + 等文件大小稳定；429 退避 |
| 3 | 灭灯没清队列 | 进程被杀后灯长亮 | `finally` 里 DELETE，回滚脚本也要清 |
| 4 | 分区法判红 | 红灯、限速牌、尾灯全当超速 | 只认两个固定圆心 + 12 方向覆盖 |
| 5 | `pgrep` 没锚行首 | 自启静默失效 | `pgrep -f "^python $MON"` |
| 6 | `carplay.sh` 不能追加 | `>>` 报 Permission denied | 写 `/tmp` 再 `cp` 覆盖 |
| 7 | CRLF 换行 | `sh -n` 报 syntax error | 上传后 `tr -d '\r'` |
| 8 | 测试文件用固定名 `mon` | 返回 201 但目录里没文件 | 换名字测，脚本每帧删 `mon` |
| 9 | 车机 Python 缺模块 | `ImportError: No module named json` | 只用 `os.popen` + 字符串查找 |
| 10 | `pkill -f mon.py` 杀自己 | SSH 会话直接断 | 字符类 `monito[r].py` 或锚定行首 |

---

## 11. 卸载 / 回滚

```sh
sh /lge/app_rw/ssh/speed-lamp/rollback.sh
```

会做三件事：先杀守护循环再杀监测（顺序反了会被守护重新拉起）→ 清空灯效队列（被 kill 的进程来不及执行收尾灭灯）→ 把 `carplay.sh` 恢复成安装前的 `cp -p` 备份。

灯效队列是**内存态**，重启车机也会自动清空。

---

## 12. 边界与风险

- **需要 root，会改车厂启动脚本 `carplay.sh`**，可能影响质保；OTA 或 4S 刷写会覆盖掉末尾那段自启，届时重做一次即可。
- **U 盘必须常插**，拔掉就静默失效（不报错、不亮灯），这是截图接口只能落盘的硬限制。
- **只在两种布局下有效**。高德改版挪了速度圈位置就要重新标定，否则永远不亮或误亮。
- **开机头几十秒空转**：U 盘挂载和 displaymanagement 就绪有先后，脚本自动重试。
- **切出 CarPlay 仍在跑**：截的是物理屏，与前台应用无关，固定坐标上没速度圈所以不会误亮，空转约 3% 单核。
- **ID.Light 是共享资源**，车机按优先级仲裁，遇到 HoD/紧急接管等更高优先级效果会被抢占，属正常。
- 这个功能只是提醒。**别拿它当超速的理由**，安全驾驶第一。

---

## 13. 文件说明

```
id-CarPlay-Speeding-Yellow/
├── README.md          本文档（选型、原理、部署）
├── LICENSE            MIT
├── detect.py          环境探测：服务地址 / 主屏名 / 黄色灯 UUID / U 盘路径（只读）
├── mon.py             监测主程序（Python 2，需按你的车改 5 处）
├── gen_disc.py        采样点表生成器（电脑上跑，Python 3）
├── run.sh             守护启动：单实例 + 崩溃 10 秒重启
├── rollback.sh        一键回滚：停进程、清灯、恢复 carplay.sh
└── docs/
    └── 教程.md         完整教程（14 章，含接口细节、标定、逐级排错）
```

安装到车机上时**整个目录平铺**到 `/lge/app_rw/ssh/speed-lamp/`，`run.sh` 里的路径就是按这个布局写死的；换了位置要同步改 `BASE`。

**许可与免责：** MIT，供技术参考。修改车辆电子系统存在风险，请自行评估；运营/租赁车辆请先获得授权。作者不对任何直接或间接损失负责。
