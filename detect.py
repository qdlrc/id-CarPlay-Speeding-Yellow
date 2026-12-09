# -*- coding: utf-8 -*-
# CarPlay 超速黄灯 · 环境探测（只读，不修改车机任何东西）
# 用法：python detect.py
# 作用：把 mon.py 里需要填的参数全找出来，避免手工翻注册表出错
import os, sys

def get(url):
    p = os.popen('curl -s -m 5 -g "%s" 2>/dev/null' % url)
    d = p.read(); p.close()
    return d

def cmd(c):
    p = os.popen(c)
    d = p.read().strip(); p.close()
    return d

def field(blk, key):
    i = blk.find('"%s":"' % key)
    if i < 0:
        return ""
    i += len(key) + 4
    j = blk.find('"', i)
    return blk[i:j] if j > 0 else ""

def field_last(blk, key):
    """取最后一个同名字段。purpose 块里 settingGroup 内部也有 uri，
    必须取块尾那个才是 purpose 自己的"""
    i = blk.rfind('"%s":"' % key)
    if i < 0:
        return ""
    i += len(key) + 4
    j = blk.find('"', i)
    return blk[i:j] if j > 0 else ""

def fieldnum(blk, key):
    """取数字型字段，如 "purposeId":32 / "priority":181"""
    i = blk.find('"%s":' % key)
    if i < 0:
        return ""
    i += len(key) + 3
    j = i
    while j < len(blk) and blk[j] in "0123456789.-":
        j += 1
    return blk[i:j]

def arr(blk, key):
    """取数组字段的裸内容，如 "functionValue":["yellow"] -> yellow"""
    i = blk.find('"functionValue":[')
    if i < 0:
        return ""
    j = blk.find(']', i)
    return blk[i + 17:j].replace('"', "") if j > 0 else ""

def blocks(js):
    if not js:
        return []
    s = js.find("[")
    if s < 0:
        return []
    return [b for b in js[s + 1:].split("},{") if '"' in b]

def unesc(u):
    return u.replace("\\/", "/")

def main():
    print("=" * 60)
    print(" CarPlay 超速黄灯 · 环境探测（只读）")
    print("=" * 60)

    # ---------- 1 基础环境 ----------
    print("\n[1] 基础环境")
    arch = cmd("uname -m")
    pyv = cmd("python -V 2>&1")
    gst = cmd("which gst-launch-1.0")
    curl = cmd("which curl")
    print("  架构        %s" % (arch or "?"))
    print("  Python      %s" % (pyv or "!! 缺失"))
    print("  gst-launch  %s" % (gst or "!! 缺失"))
    print("  curl        %s" % (curl or "!! 缺失"))

    # ---------- 2 服务注册表 ----------
    print("\n[2] 服务注册表 http://[::1]:80/")
    reg = get("http://[::1]:80/")
    if not reg:
        print("  !! 无响应。确认是在车机本机执行、且有 root 权限")
        return 1

    dm = sl = ""
    svc_count = 0
    for b in blocks(reg):
        svc_count += 1
        n = field(b, "name")
        u = unesc(field(b, "uri"))
        if n == "displaymanagement":
            dm = u
        elif n == "smartlight":
            sl = u
    print("  共 %d 个服务" % svc_count)
    print("  displaymanagement  %s" % (dm or "!! 未找到，可能车型不支持"))
    print("  smartlight         %s" % (sl or "!! 未找到，可能没有氛围灯服务"))
    if not dm:
        return 1

    # ---------- 3 主屏 ----------
    print("\n[3] 显示屏")
    dl = get(dm + "displays/")
    best_area = -1
    best_name = ""
    best_w = 0
    best_hh = 0
    i = 0
    while True:
        i = dl.find('"height":', i)
        if i < 0:
            break
        j = dl.find(',', i)
        try:
            h = int(dl[i + 9:j])
        except ValueError:
            h = 0
        k = dl.find('"name":"', j)
        nm = ""
        if k > 0:
            k2 = dl.find('"', k + 8)
            nm = dl[k + 8:k2]
        w = 0
        wp = dl.find('"width":', j)
        if wp > 0:
            we = dl.find('}', wp)
            try:
                w = int(dl[wp + 8:we])
            except ValueError:
                w = 0
        # 按面积选主屏（hud 比主屏"高"，但面积更小，不能按 height 比）
        if w * h > best_area:
            best_area, best_name, best_w, best_hh = w * h, nm, w, h
        i = j

    if not best_name:
        print("  !! 解析不出显示屏，请手动执行：")
        print("     curl -s -g '%sdisplays/'" % dm)
        return 1
    print("  最大屏      %s  %dx%d   <- mon.py 的 DISPNAME 填这个" % (best_name, best_w, best_hh))

    pd = get(dm + "physicalDisplays/")
    uid = ""
    for b in blocks(pd):
        if field(b, "name") == best_name:
            uid = field(b, "id")
            break
    if uid:
        print("  当前 UUID   %s" % uid)
        print("              （每次开机都会变，mon.py 会自动重查，不用填）")
    else:
        print("  !! physicalDisplays 里没找到同名条目")

    # ---------- 4 灯光 purpose ----------
    print("\n[4] 灯光用途（找黄色）")
    if not sl:
        print("  !! 没有 smartlight 服务，跳过")
    else:
        ps = get(sl + "smartlight/purposes/")
        hits = []
        pid32 = None
        for b in blocks(ps):
            pid = fieldnum(b, "purposeId")
            fc = field(b, "functionCategory")
            fn = field(b, "functionName")
            pr = fieldnum(b, "priority")
            uri = unesc(field_last(b, "uri"))
            fv = arr(b, "functionValue")
            if pid == "32":
                pid32 = (pid, fc, fn, fv, pr, uri)
            if "yellow" in (fv + fc + fn).lower() or "gelb" in (fv + fc + fn).lower():
                hits.append((pid, fc, fn, fv, pr, uri))
        if pid32:
            print("  purposeId 32   %s / %s / %s   priority=%s" % (pid32[1], pid32[2], pid32[3], pid32[4]))
            print("                 uri=%s" % pid32[5])
            print("                 <- mon.py 的 SLP 填这个 uri")
        else:
            print("  !! 没有 purposeId=32，需要人工翻 purposes 列表找黄色")
        if hits:
            print("  含 yellow 的用途（转向灯那几条不要用）：")
            for h in hits:
                print("    id=%-4s %-12s %-18s [%s] prio=%-4s %s" % h)
        else:
            print("  !! 没找到名字带 yellow 的用途，请人工翻 purposes 列表")

    # ---------- 5 U 盘 ----------
    print("\n[5] U 盘截图目录")
    shotdir = "/tmp/USB/PORT2/PART1/screenshots"
    if os.path.isdir(shotdir):
        print("  %s  存在" % shotdir)
    else:
        print("  !! %s 不存在" % shotdir)
        print("     U 盘没插，或者挂载点不同。先查：mount | grep -i usb")

    # ---------- 6 汇总 ----------
    print("\n" + "=" * 60)
    print(" 把下面几项填进 mon.py（其余会自动探测）")
    print("=" * 60)
    print('  DISPNAME = "%s"' % best_name)
    if dm:
        print('  PD_URL / API  -> %s' % dm)
    if sl:
        print('  SL            -> %s' % sl)
    print("")
    print(" 还需要你自己标定的：")
    print("  R1 / R2  两种布局下速度圈的圆心坐标（原图坐标 / 10）")
    print("  DISC1 / DISC2  用 gen_disc.py 生成的采样点表")
    print("")
    return 0

sys.exit(main())
