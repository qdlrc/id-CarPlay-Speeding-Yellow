#!/bin/sh
# speed-lamp autostart wrapper
# 由 /lge/app_rw/smartlink/carplay/carplay.sh 在 CarPlay 服务启动时调用
# 卸载：sh /lge/app_rw/ssh/speed-lamp/rollback.sh

BASE=/lge/app_rw/ssh/speed-lamp
MON=$BASE/mon.py
LOG=/tmp/m7.log

# 单实例保护（锚定行首，避免被其他命令行里的同名字符串误判）：
#   1) 真正的 python 进程
#   2) 守护循环本身（$MON 崩溃后 10 秒内会被它重新拉起）
if pgrep -f "^python $MON" >/dev/null 2>&1; then
    exit 0
fi
if pgrep -f "^sh -c while true.*$MON" >/dev/null 2>&1; then
    exit 0
fi

# 后台守护：异常退出后 10 秒自动重启
nohup sh -c "while true; do HOLD=6 LIGHT=1 SAVE=0 python $MON 100000 > $LOG 2>&1; sleep 10; done" \
    < /dev/null > /dev/null 2>&1 &

exit 0
