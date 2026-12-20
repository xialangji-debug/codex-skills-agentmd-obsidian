---
name: catstudio-log-extractor
description: "Extract ASR/CATStudio offline log files, handle current-session capture through an available owner, or prepare the CATStudio GUI only when explicitly requested. Use for CATStudio ZIP/ICL/ILD logs, 当前设备抓日志, explicit YModem Dump, 打开CAT日志 or 在线日志筛选. Default to silent evidence extraction; do not flash firmware."
---

# CATStudio Log Evidence

## Choose one mode

| Request | Entry |
|---|---|
| Local ZIP/ICL/log directory | Run the offline command below; no device probes |
| Current-session log or explicitly requested YModem receive | Read [live capture](references/live-capture.md); use only tools actually exposed |
| Explicitly open CATStudio/LogViewer or set GUI filters | Read [GUI preparation](references/online-gui.md) |
| Persistent supervision or an existing supervisor session | `asr360x-log-dump-supervisor` |
| Build or flash | Current project/build owner; this Skill does not flash |

Capture, flash and decoding default to silent operation. Do not open or focus a GUI as an unannounced fallback. Plain log capture never authorizes YModem or firmware changes. If an optional tool is unavailable, report that limitation and use existing log files where possible.

## Offline command

```powershell
python "$env:USERPROFILE\.codex\skills\catstudio-log-extractor\scripts\extract_catstudio_logs.py" "<log.zip>" --profile mmi --output-dir "<output>"
```

Start narrow; read [offline profiles](references/offline-profiles.md) only for memory/system/network/crash/custom extraction. Retain database identity, timestamps and parser limitations. The extractor is not a complete CATStudio binary-structure decoder.

Report input/session, actual evidence, missing evidence and the next relevant step. Transport/parser success is not device or QA acceptance. Record a fix-pattern only when the user explicitly asks; preserve the actual evidence level.
