#!/usr/bin/env bash
# Log monitor for the chat-side first officer: prints the fo_log.txt lines worth acting on
# (captain's voice, warnings, callouts, routine results). Run it from the Monitor tool:
#     bash <project folder>/fo_watch.sh      (from the project folder: bash fo_watch.sh)
# The Monitor tool stops a watch after 30 min. This script remembers how far it has read
# (.fo_watch_pos), so the re-armed watch first prints what came in between, marked "[пропущено]" —
# a voice command said during the re-arm is not lost. A position older than MAX_GAP_S is not
# replayed (a new session must not act on old commands): the watch then starts at the end of the log.
export LC_ALL=C                      # ${#line} = bytes, so the saved position is a byte offset
DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="$DIR/fo_log.txt"
POS="$DIR/.fo_watch_pos"
MAX_GAP_S=${FO_WATCH_MAX_GAP_S:-300}
FILTER='\[voice\]|Голос: |Голосовой ввод|\[warn\]|\[call\]|\[say\]|\[auto\]|Сам ›|не вышло|Traceback'

touch "$LOG"
size=$(stat -c %s "$LOG")
start=$size
if [ -f "$POS" ]; then
    saved=$(cat "$POS" 2>/dev/null)
    age=$(( $(date +%s) - $(stat -c %Y "$POS") ))
    if [[ "$saved" =~ ^[0-9]+$ ]] && [ "$saved" -le "$size" ] && [ "$age" -le "$MAX_GAP_S" ]; then
        start=$saved
    fi
fi
catchup_end=$size
offset=$start
echo "$offset" > "$POS"

# read -t 30: a quiet log still refreshes the position's age every 30 s (heartbeat), so a re-arm after
# a long quiet spell still replays what came in during the re-arm
carry=""
tail -c +$((start + 1)) -F "$LOG" 2>/dev/null | while true; do
    if IFS= read -r -t 30 part; then
        line="$carry$part"; carry=""
    else
        rc=$?
        [ "$rc" -gt 128 ] || break               # EOF: tail ended
        carry="$carry$part"                       # timeout (keep a partial line, if any)
        touch "$POS"
        continue
    fi
    offset=$((offset + ${#line} + 1))
    echo "$offset" > "$POS"
    if [[ "$line" =~ $FILTER ]]; then
        if [ "$offset" -le "$catchup_end" ]; then
            printf '[пропущено] %s\n' "${line%$'\r'}"
        else
            printf '%s\n' "${line%$'\r'}"
        fi
    fi
done
