#!/bin/sh
# speed-lamp 卸载 / 回滚
# 1) 停掉监测及其守护循环
# 2) 清掉可能残留的灯效队列
# 3) 把 carplay.sh 恢复为安装前的备份

CARPLAY=/lge/app_rw/smartlink/carplay/carplay.sh
BAK=$(ls -t /lge/app_rw/smartlink/carplay/carplay.sh.bak-speedlamp-* 2>/dev/null | head -1)
QURL="http://[fd53:7cb8:383:3::73]:49520/smartlight/queuedpurposes/"

# 先杀守护循环，再杀监测（顺序反了会被守护重新拉起）
for p in $(pgrep -f "^sh -c while true"); do kill "$p" 2>/dev/null; done
sleep 1
for p in $(pgrep -f "^python /lge/app_rw/ssh/speed-lamp/mon"); do kill "$p" 2>/dev/null; done
sleep 2
echo "remaining=$(pgrep -cf "^python /lge/app_rw/ssh/speed-lamp/mon")"

# 清掉残留灯效（被 kill 的程序来不及执行收尾灭灯）
Q=$(curl -s -m 3 -g "$QURL?%24limit=20" 2>/dev/null)
IDS=$(echo "$Q" | tr ',' '\n' | grep '"id"' | sed 's/.*"id":"//;s/".*//')
for id in $IDS; do
    curl -s -m 3 -g -o /dev/null -X DELETE "$QURL$id" 2>/dev/null
    echo "  light cleared: $id"
done
echo "queue=$(curl -s -m 3 -g "$QURL" 2>/dev/null | head -c 40)"

# 恢复车厂原脚本
if [ -n "$BAK" ] && [ -f "$BAK" ]; then
    cp -p "$BAK" "$CARPLAY"
    chmod 755 "$CARPLAY"
    echo "restored: $BAK ($(wc -c < $CARPLAY) bytes)"
else
    echo "ERROR: backup not found, carplay.sh untouched"
fi
