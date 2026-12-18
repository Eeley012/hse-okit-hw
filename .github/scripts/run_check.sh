#!/usr/bin/env bash
# Запускает проверку, сохраняет вывод и код возврата для отчёта.
# Использование: run_check.sh [--info] <id> "<название>" -- <команда...>
# --info: шаг только информационный (код возврата пишется в отчёт, но не валит job)
info=0
if [ "$1" = "--info" ]; then info=1; shift; fi
id=$1
title=$2
shift 3
mkdir -p report
echo "$title" > "report/$id.title"
echo "$*" > "report/$id.cmd"
set +e
"$@" 2>&1 | tee "report/$id.log"
rc=${PIPESTATUS[0]}
set -e
echo "$rc" > "report/$id.rc"
echo "$info" > "report/$id.info"
if [ "$info" = "1" ]; then exit 0; fi
exit "$rc"
