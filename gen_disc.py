# -*- coding: utf-8 -*-
# 采样点表生成器 —— 在【电脑】上跑（Python 3），不要拿到车机上跑
#
# 车机的 Python 2 没有 math 模块，所以圆内采样点必须提前算好、以字符串形式写进 mon.py。
#
# 用法：
#   python gen_disc.py            # 默认 R=7，对应原图半径 70px
#   python gen_disc.py 8          # 圆盘更大时用 8
#
# 输出一行 DISC = "..."，直接替换 mon.py 里的 DISC1 / DISC2
import math
import sys


def gen(R=7, bins=12):
    pts = []
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            if math.hypot(dx, dy) <= R + 0.3:
                b = int(((math.atan2(dy, dx) + math.pi) / (2 * math.pi)) * bins) % bins
                pts.append("%d,%d,%d" % (dx, dy, b))
    return ";".join(pts)


def center(x_full, y_full):
    """原图坐标 -> 156x70 空间坐标（四舍五入）"""
    return int(round(x_full / 10.0)), int(round(y_full / 10.0))


if __name__ == "__main__":
    if len(sys.argv) >= 4:
        # 顺手帮你算圆心：python gen_disc.py 216 94 56
        cx, cy = center(int(sys.argv[1]), int(sys.argv[2]))
        r = int(round(int(sys.argv[3]) / 10.0))
        print("圆心 (%s,%s) 半径 %s  ->  R = (%d, %d)  采样半径取 %d"
              % (sys.argv[1], sys.argv[2], sys.argv[3], cx, cy, r))
        R = r
    else:
        R = int(sys.argv[1]) if len(sys.argv) > 1 else 7

    s = gen(R)
    print("")
    print("# R=%d   采样点 %d 个   字符串 %d 字符" % (R, s.count(";") + 1, len(s)))
    print('DISC = "%s"' % s)
