# -*- coding: utf-8 -*-
# CarPlay 超速 -> 氛围灯黄灯（ID.3 实跑版，约 348 行）
#
# ============================ 必改 5 处 ============================
#  【1】PD_URL / API   displaymanagement 地址      <- 跑 detect.py 得到
#  【2】SL / SLP       smartlight 地址 + 黄色 uuid  <- 跑 detect.py 得到
#  【3】DISPNAME       主屏名字（abt = 1560x700）    <- 跑 detect.py 得到
#  【4】R1 / R2        两种布局速度圈的圆心          <- 自己量，原图坐标 / 10
#  【5】DISC1 / DISC2  圆内采样点表                  <- 用 gen_disc.py 生成
# ==================================================================
#
# 判据：只认两个固定圆心的圆盘（红像素>=18 且 12 方向覆盖>=5）+ 整屏泛红 rr>=0.06
# 其余红色（限速牌、红灯、尾灯、POI 红点）一律忽略
import os, sys, time

# 物理屏 UUID 每次开机都会重新生成（原来的 884afc30 重启后即失效），改为动态解析
PD_URL = "http://[::1]:49600/displaymanagement/physicalDisplays/"
API = "http://[::1]:49600/displaymanagement/screenshots/"
DISPNAME = os.environ.get("DISPNAME", "abt")   # HMI 主屏 1560x700，CarPlay 所在
SHOTDIR = "/tmp/USB/PORT2/PART1/screenshots"
PNGPATH = SHOTDIR + "/mon"
REQ = "/tmp/mon_req.json"
OUTDIR = "/tmp/ev"

SL = "http://[fd53:7cb8:383:3::73]:49520"
SLQ = SL + "/smartlight/queuedpurposes/"
SLP = "/smartlight/purposes/55a53ccd-81c5-5e74-bcd9-8ebb49cb6746"   # purpose 32 = yellow
SLBODY = "/tmp/sl_body.json"
SLLOC = "/tmp/sl_loc.txt"
fo = open(SLBODY, "w"); fo.write('{"name":"32","purpose":"%s"}' % SLP); fo.close()
POST_CMD = ('curl -s -m 2 -g -D %s -o /dev/null -X POST -H "Content-Type: application/json" '
            '-d @%s "%s" 2>/dev/null') % (SLLOC, SLBODY, SLQ)

W, H = 156, 70

# 156x70 space = full-res / 10
# 【必改 4】圆心：原图坐标 / 10（四舍五入）。下面是我这台 ID.3 的实测值，你的车要自己量
R1 = (22, 9, 5.6)      # 分屏/网格：左上速度盘   原图 (216,94) r56
R2 = (78, 8, 5.9)      # 全屏导航：中上速度环   原图 (777,79) r59
RMINS = [int(v) for v in os.environ.get("RMIN", "18").split(",")]
COVMIN = int(os.environ.get("COV", "5"))
THRESH = float(os.environ.get("THRESH", "0.06"))
HOLD = float(os.environ.get("HOLD", "6"))
REARM = 3.2
LIGHT_ON = os.environ.get("LIGHT", "1") == "1"
JIT = 1                # +- px search around nominal centre
SAVE = os.environ.get("SAVE", "0") == "1"   # 0 = 不存证据图，只写文字事件

# 【必改 5】下面两行是圆内采样点表，用 gen_disc.py 的输出整行替换（照抄即可，别手改）
DISC1 = "-2,-7,2;-1,-7,2;0,-7,3;1,-7,3;2,-7,3;-4,-6,1;-3,-6,2;-2,-6,2;-1,-6,2;0,-6,3;1,-6,3;2,-6,3;3,-6,3;4,-6,4;-5,-5,1;-4,-5,1;-3,-5,1;-2,-5,2;-1,-5,2;0,-5,3;1,-5,3;2,-5,3;3,-5,4;4,-5,4;5,-5,4;-6,-4,1;-5,-4,1;-4,-4,1;-3,-4,1;-2,-4,2;-1,-4,2;0,-4,3;1,-4,3;2,-4,3;3,-4,4;4,-4,4;5,-4,4;6,-4,4;-6,-3,0;-5,-3,1;-4,-3,1;-3,-3,1;-2,-3,1;-1,-3,2;0,-3,3;1,-3,3;2,-3,4;3,-3,4;4,-3,4;5,-3,4;6,-3,5;-7,-2,0;-6,-2,0;-5,-2,0;-4,-2,0;-3,-2,1;-2,-2,1;-1,-2,2;0,-2,3;1,-2,3;2,-2,4;3,-2,4;4,-2,5;5,-2,5;6,-2,5;7,-2,5;-7,-1,0;-6,-1,0;-5,-1,0;-4,-1,0;-3,-1,0;-2,-1,0;-1,-1,1;0,-1,3;1,-1,4;2,-1,5;3,-1,5;4,-1,5;5,-1,5;6,-1,5;7,-1,5;-7,0,11;-6,0,11;-5,0,11;-4,0,11;-3,0,11;-2,0,11;-1,0,11;0,0,6;1,0,6;2,0,6;3,0,6;4,0,6;5,0,6;6,0,6;7,0,6;-7,1,11;-6,1,11;-5,1,11;-4,1,11;-3,1,11;-2,1,11;-1,1,10;0,1,9;1,1,7;2,1,6;3,1,6;4,1,6;5,1,6;6,1,6;7,1,6;-7,2,11;-6,2,11;-5,2,11;-4,2,11;-3,2,10;-2,2,10;-1,2,9;0,2,9;1,2,8;2,2,7;3,2,7;4,2,6;5,2,6;6,2,6;7,2,6;-6,3,11;-5,3,10;-4,3,10;-3,3,10;-2,3,10;-1,3,9;0,3,9;1,3,8;2,3,7;3,3,7;4,3,7;5,3,7;6,3,6;-6,4,10;-5,4,10;-4,4,10;-3,4,10;-2,4,9;-1,4,9;0,4,9;1,4,8;2,4,8;3,4,7;4,4,7;5,4,7;6,4,7;-5,5,10;-4,5,10;-3,5,10;-2,5,9;-1,5,9;0,5,9;1,5,8;2,5,8;3,5,7;4,5,7;5,5,7;-4,6,10;-3,6,9;-2,6,9;-1,6,9;0,6,9;1,6,8;2,6,8;3,6,8;4,6,7;-2,7,9;-1,7,9;0,7,9;1,7,8;2,7,8"
DISC2 = "-3,-7,2;-2,-7,2;-1,-7,2;0,-7,3;1,-7,3;2,-7,3;3,-7,3;-4,-6,1;-3,-6,2;-2,-6,2;-1,-6,2;0,-6,3;1,-6,3;2,-6,3;3,-6,3;4,-6,4;-5,-5,1;-4,-5,1;-3,-5,1;-2,-5,2;-1,-5,2;0,-5,3;1,-5,3;2,-5,3;3,-5,4;4,-5,4;5,-5,4;-6,-4,1;-5,-4,1;-4,-4,1;-3,-4,1;-2,-4,2;-1,-4,2;0,-4,3;1,-4,3;2,-4,3;3,-4,4;4,-4,4;5,-4,4;6,-4,4;-7,-3,0;-6,-3,0;-5,-3,1;-4,-3,1;-3,-3,1;-2,-3,1;-1,-3,2;0,-3,3;1,-3,3;2,-3,4;3,-3,4;4,-3,4;5,-3,4;6,-3,5;7,-3,5;-7,-2,0;-6,-2,0;-5,-2,0;-4,-2,0;-3,-2,1;-2,-2,1;-1,-2,2;0,-2,3;1,-2,3;2,-2,4;3,-2,4;4,-2,5;5,-2,5;6,-2,5;7,-2,5;-7,-1,0;-6,-1,0;-5,-1,0;-4,-1,0;-3,-1,0;-2,-1,0;-1,-1,1;0,-1,3;1,-1,4;2,-1,5;3,-1,5;4,-1,5;5,-1,5;6,-1,5;7,-1,5;-7,0,11;-6,0,11;-5,0,11;-4,0,11;-3,0,11;-2,0,11;-1,0,11;0,0,6;1,0,6;2,0,6;3,0,6;4,0,6;5,0,6;6,0,6;7,0,6;-7,1,11;-6,1,11;-5,1,11;-4,1,11;-3,1,11;-2,1,11;-1,1,10;0,1,9;1,1,7;2,1,6;3,1,6;4,1,6;5,1,6;6,1,6;7,1,6;-7,2,11;-6,2,11;-5,2,11;-4,2,11;-3,2,10;-2,2,10;-1,2,9;0,2,9;1,2,8;2,2,7;3,2,7;4,2,6;5,2,6;6,2,6;7,2,6;-7,3,11;-6,3,11;-5,3,10;-4,3,10;-3,3,10;-2,3,10;-1,3,9;0,3,9;1,3,8;2,3,7;3,3,7;4,3,7;5,3,7;6,3,6;7,3,6;-6,4,10;-5,4,10;-4,4,10;-3,4,10;-2,4,9;-1,4,9;0,4,9;1,4,8;2,4,8;3,4,7;4,4,7;5,4,7;6,4,7;-5,5,10;-4,5,10;-3,5,10;-2,5,9;-1,5,9;0,5,9;1,5,8;2,5,8;3,5,7;4,5,7;5,5,7;-4,6,10;-3,6,9;-2,6,9;-1,6,9;0,6,9;1,6,8;2,6,8;3,6,8;4,6,7;-3,7,9;-2,7,9;-1,7,9;0,7,9;1,7,8;2,7,8;3,7,8"

def parse_disc(s):
    pts = []
    for t in s.split(";"):
        a, b, c = t.split(",")
        pts.append((int(a), int(b), int(c)))
    return pts

D1 = parse_disc(DISC1)
D2 = parse_disc(DISC2)
RED = lambda R, G, B: R >= 150 and G <= 80 and B <= 80 and (R - G) >= 70

def ring(buf, cx, cy, pts):
    n = 0
    bins = [0] * 12
    for dx, dy, b in pts:
        x = cx + dx; y = cy + dy
        if x < 0 or x >= W or y < 0 or y >= H:
            continue
        i = (y * W + x) * 3
        if RED(ord(buf[i]), ord(buf[i+1]), ord(buf[i+2])):
            n += 1
            bins[b] += 1
    return n, sum(1 for v in bins if v > 0), bins

def best_ring(buf, cx, cy, pts):
    bn = bc = 0; bb = [0] * 12; bcx = cx; bcy = cy
    for dy in range(-JIT, JIT + 1):
        for dx in range(-JIT, JIT + 1):
            n, c, bins = ring(buf, cx + dx, cy + dy, pts)
            if c * 100 + n > bc * 100 + bn:
                bn, bc, bb, bcx, bcy = n, c, bins, cx + dx, cy + dy
    return bn, bc, bb, bcx, bcy

state = {"on": 0, "locs": [], "until": 0.0, "armed": 0.0}
LASTJP = [0]
EV = {"on": False, "ts0": 0, "peak": 0.0, "last": 0, "saves": 0}

if not os.path.isdir(OUTDIR):
    os.makedirs(OUTDIR)

CURLS = [None]
GST = ('gst-launch-1.0 -q filesrc location=/tmp/frame.png ! pngdec ! videoscale ! videoconvert ! '
       'video/x-raw,format=RGB,width=%d,height=%d ! fdsink fd=1 2>/dev/null' % (W, H))

def lg(s):
    sys.stdout.write(s + "\n")
    sys.stdout.flush()

def http_get(url):
    p = os.popen('curl -s -m 3 -g "%s" 2>/dev/null' % url)
    d = p.read(); p.close()
    return d

def find_disp():
    """返回当前物理屏 UUID；优先恰好是 1560x700 主屏的名字，其次 DISPNAME"""
    d = http_get(PD_URL)
    if not d:
        return None
    i = d.find('"name":"%s"' % DISPNAME)
    if i < 0:
        i = d.find('"name":"')
    if i < 0:
        return None
    j = d.rfind('"id":"', 0, i)
    if j < 0:
        return None
    k = d.find('"', j + 6)
    if k < 0:
        return None
    return d[j + 6:k]

def build_curl():
    """解析当前物理屏并重建截图请求。返回 True 表示已就绪"""
    uid = find_disp()
    if not uid:
        return False
    body = '{"display":"/displaymanagement/physicalDisplays/%s","filename":"mon","name":"mon"}' % uid
    fo = open(REQ, "w"); fo.write(body); fo.close()
    CURLS[0] = ('curl -s -m 5 -g -X POST -H "Content-Type: application/json" -d @' + REQ
                + ' "' + API + '" 2>/dev/null')
    lg("# DISP %s" % uid)
    return True

def _enqueue():
    p = os.popen(POST_CMD); p.read(); p.close()
    try:
        for line in open(SLLOC):
            if line.lower().startswith("location:"):
                return line.split(":", 1)[1].strip()
    except IOError:
        pass
    return ""

def light_on():
    t0 = time.time()
    loc = _enqueue()
    if not loc:
        return False, int((time.time() - t0) * 1000)
    state["locs"].append(loc)
    state["on"] = 1
    state["until"] = time.time() + HOLD
    state["armed"] = time.time()
    return True, int((time.time() - t0) * 1000)

def light_rearm():
    loc = _enqueue()
    if loc:
        state["locs"].append(loc)
        state["armed"] = time.time()

def light_off():
    locs = state["locs"]; state["on"] = 0; state["locs"] = []
    for loc in locs:
        cmd = 'curl -s -m 2 -g -o /dev/null -w "%%{http_code}" -X DELETE "%s%s" 2>/dev/null' % (SL, loc)
        p = os.popen(cmd); p.read(); p.close()

def shot():
    p = os.popen(CURLS[0]); r = p.read(); p.close()
    return r

def wait_png(max_ms=2500):
    last = -1; t0 = time.time()
    while (time.time() - t0) * 1000 < max_ms:
        try:
            sz = os.stat(PNGPATH).st_size
        except OSError:
            time.sleep(0.01); continue
        if sz > 60000 and sz == last:
            f = open(PNGPATH, "rb"); f.seek(sz - 8); tail = f.read(8); f.close()
            if tail[0:4] == "IEND":
                fi = open(PNGPATH, "rb"); data = fi.read(); fi.close()
                fo = open("/tmp/frame.png", "wb"); fo.write(data); fo.close()
                return sz
        last = sz; time.sleep(0.01)
    return 0

def to_raw():
    p = os.popen(GST); d = p.read(); p.close()
    return d

def save_full(ts):
    src = open("/tmp/frame.png", "rb"); d = src.read(); src.close()
    p = "%s/hit_%d.png" % (OUTDIR, ts)
    dst = open(p, "wb"); dst.write(d); dst.close()
    return p

def save_jpeg(ts):
    path = "%s/ev_%d.jpg" % (OUTDIR, ts)
    cmd = ('gst-launch-1.0 -q filesrc location=/tmp/frame.png ! pngdec ! videoscale ! '
           'video/x-raw,width=520,height=233 ! videoconvert ! jpegenc quality=70 ! '
           'filesink location=%s 2>/dev/null' % (path))
    p = os.popen(cmd); p.read(); p.close()
    return path

KEEP_EV = int(os.environ.get("KEEP_EV", "60"))
LOGPATH = os.environ.get("LOG", "/tmp/m7.log")

def prune():
    # 1) 事件图片只保留最新 KEEP_EV 张（/tmp 是 tmpfs，占的是内存）
    try:
        names = os.listdir(OUTDIR)
    except OSError:
        names = []
    if len(names) > KEEP_EV:
        full = [(os.path.getmtime(os.path.join(OUTDIR, n)), n) for n in names]
        full.sort()
        for _, n in full[:len(names) - KEEP_EV]:
            try:
                os.remove(os.path.join(OUTDIR, n))
            except OSError:
                pass
    # 2) 日志与事件清单截断，防止无限增长
    for path, lim in ((LOGPATH, 3000000), ("/tmp/events.txt", 300000)):
        try:
            if os.stat(path).st_size > lim:
                f = open(path, "r"); d = f.read(); f.close()
                f = open(path, "w"); f.write(d[-(lim / 2):]); f.close()
        except OSError:
            pass

def screen_red(buf):
    n = 0; sr = sg = sb = 0; red = 0; exc = 0.0
    for y in range(5, H - 4):
        rowb = y * W * 3
        for x in range(11, W - 3):
            i = rowb + x * 3
            R = ord(buf[i]); G = ord(buf[i+1]); B = ord(buf[i+2])
            n += 1; sr += R; sg += G; sb += B
            exc += R - (G + B) * 0.5
            if R > 85 and (R - G) > 30 and (R - B) > 20:
                red += 1
    if n == 0:
        return 0, 0, 0, 0, 0
    return sr / float(n), sg / float(n), sb / float(n), red / float(n), exc / n

def main():
    maxf = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
    if SAVE:
        prune()
    print "ts,mR,mG,mB,rr,ex,r1px,r1cov,r2px,r2cov,frames,lag_ms,tag"
    sys.stdout.flush()
    f = 0
    try:
        while f < maxf:
            t = time.time()
            try:
                if CURLS[0] is None:
                    if not build_curl():
                        time.sleep(1); continue
                try:
                    os.remove(PNGPATH)
                except OSError:
                    pass
                resp = shot()
                if "Bad physical" in resp or "display uri" in resp:
                    CURLS[0] = None; time.sleep(0.3); continue
                if "429" in resp:
                    time.sleep(0.25); continue
                if "ok" not in resp:
                    continue
                sz = wait_png()
                if not sz:
                    continue
                buf = to_raw()
                if len(buf) != W * H * 3:
                    continue
                mR, mG, mB, rr, ex = screen_red(buf)
                if mR + mG + mB < 6:
                    continue
                n1, c1, b1, cx1, cy1 = best_ring(buf, R1[0], R1[1], D1)
                n2, c2, b2, cx2, cy2 = best_ring(buf, R2[0], R2[1], D2)
                ts = int(time.time() * 1000)
                f += 1

                flash = rr >= THRESH
                ring1 = n1 >= RMINS[0] and c1 >= COVMIN
                ring2 = n2 >= RMINS[-1] and c2 >= COVMIN
                hit = flash or ring1 or ring2
                lag = -1
                tags = ""
                if ring1: tags += "R1"
                if ring2: tags += "R2"
                if flash: tags += "FLASH"

                # 点灯优先，确保 lag 最小
                if hit and LIGHT_ON:
                    if state["on"]:
                        state["until"] = time.time() + HOLD
                        if time.time() - state["armed"] > REARM:
                            light_rearm(); tags += "+REARM"
                    else:
                        ok, cost = light_on()
                        if ok:
                            lag = cost; tags += "+ON"
                        else:
                            tags += "+ONFAIL"

                # 图片证据：一次连续事件只留一对文件（内容为事件内的峰值帧）
                if hit:
                    if not EV["on"]:
                        EV["on"] = True
                        EV["ts0"] = ts
                        EV["peak"] = 0.0
                        EV["last"] = 0
                        EV["saves"] = 0
                    sc = rr
                    if n1 / 60.0 > sc: sc = n1 / 60.0
                    if n2 / 60.0 > sc: sc = n2 / 60.0
                    if EV["saves"] == 0 or (sc > EV["peak"] + 0.02 and (ts - EV["last"]) > 5000):
                        EV["peak"] = sc
                        EV["last"] = ts
                        EV["saves"] += 1
                        ev = open("/tmp/events.txt", "a")
                        if SAVE:
                            save_jpeg(EV["ts0"])
                            full = save_full(EV["ts0"])
                            ev.write("%d rr=%.3f r1=%d/%d r2=%d/%d %s lag=%dms cam=(%d,%d)/(%d,%d) up=%d peak=%.3f full=%s\n" % (
                                ts, rr, n1, c1, n2, c2, tags, lag, cx1, cy1, cx2, cy2, EV["saves"], EV["peak"], full))
                        else:
                            ev.write("%d rr=%.3f r1=%d/%d r2=%d/%d %s lag=%dms up=%d peak=%.3f\n" % (
                                ts, rr, n1, c1, n2, c2, tags, lag, EV["saves"], EV["peak"]))
                        ev.close()
                elif EV["on"]:
                    EV["on"] = False

                if SAVE and f % 50 == 0:
                    prune()

                if state["on"] and time.time() > state["until"]:
                    light_off(); tags += "+OFF"

                print "%d,%.1f,%.1f,%.1f,%.3f,%.1f,%d,%d,%d,%d,%d,%d,%s" % (
                    ts, mR, mG, mB, rr, ex, n1, c1, n2, c2, f, lag, tags)
                sys.stdout.flush()
            except Exception, e:
                print "ERR=%s f=%d" % (e, f); sys.stdout.flush()
            d = 0.05 - (time.time() - t)
            if d > 0:
                time.sleep(d)
    finally:
        if state["on"]:
            light_off()

main()
