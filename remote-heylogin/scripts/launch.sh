#!/bin/bash
set -eu
umask 077
ulimit -c 0
# The watchdog lives in the container even if the SSH viewer disconnects.
Xvfb "$DISPLAY" -screen 0 1240x860x24 -nolisten tcp &
for _ in {1..50}; do
    test ! -S /tmp/.X11-unix/X79 || break
    sleep .1
done
openbox >/dev/null 2>&1 &
x11vnc -display "$DISPLAY" -localhost -no6 -nopw -forever -nevershared \
    -dontdisconnect -noclipboard -noxdamage -rfbport 5930 >/dev/null 2>&1 &
# A page inside Chrome must not be able to connect to its own desktop over WebSocket.
printf '%s: 127.0.0.1:5930\n' "$(cat /proc/sys/kernel/random/uuid)" >/tmp/display-route
websockify --token-plugin=TokenFile --token-source=/tmp/display-route 127.0.0.1:6090 >/dev/null 2>&1 &
google-chrome --user-data-dir=/profile --no-first-run --no-default-browser-check \
    --start-maximized --disable-sync "$1" >/dev/null 2>&1 &
browser=$!
trap 'kill -TERM "$browser" 2>/dev/null || true; wait "$browser" || true; exit 0' TERM INT
(sleep "$2"; kill -TERM "$browser" 2>/dev/null || true; sleep 10; kill -KILL "$browser" 2>/dev/null || true) &
wait "$browser"
