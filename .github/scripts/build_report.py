"""Собирает report/report.md из логов, которые оставил run_check.sh."""

import datetime
import os
from pathlib import Path

report = Path("report")
ids = sorted(p.stem for p in report.glob("*.rc"))

lines = ["# Отчёт статического анализа (фактическая часть)", ""]
lines.append(f"- commit: `{os.getenv('GITHUB_SHA', 'local')}`")
lines.append(f"- дата: {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC")
lines.append("")
lines.append("| # | Проверка | Команда | Код возврата | Результат |")
lines.append("|---|----------|---------|--------------|-----------|")
for i in ids:
    rc = int((report / f"{i}.rc").read_text().strip())
    info = (report / f"{i}.info").read_text().strip() == "1"
    title = (report / f"{i}.title").read_text().strip()
    cmd = (report / f"{i}.cmd").read_text().strip()
    status = "OK" if rc == 0 else ("INFO (не валит сборку)" if info else "FAIL")
    lines.append(f"| {i} | {title} | `{cmd}` | {rc} | {status} |")
lines.append("")

for i in ids:
    title = (report / f"{i}.title").read_text().strip()
    log = (report / f"{i}.log").read_text(errors="replace")
    lines.append(f"## {i}. {title}")
    lines.append("")
    lines.append("```")
    lines.append(log.rstrip() or "(пустой вывод)")
    lines.append("```")
    lines.append("")

(report / "report.md").write_text("\n".join(lines), encoding="utf-8")
