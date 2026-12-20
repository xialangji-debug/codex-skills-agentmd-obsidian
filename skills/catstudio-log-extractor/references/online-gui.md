# Explicit CATStudio GUI preparation

Only read and use this mode when the user explicitly asks to open CATStudio/LogViewer or configure its visible online filter. Ordinary capture/decode stays silent. If no silent tool is exposed, report the limitation rather than opening a GUI automatically.

This mode prepares logging only: no flash, NVM write, watchdog change or YModem receive.

1. Bind the intended project, delivered firmware and matching `craneg_modem_watch.mdb.txt`; do not choose a different workspace's newest database.
2. If the current session exposes them, use `catstudio_online_log_status` then `catstudio_prepare_online_log_viewer`. A named MCP in a document is not proof it is available.
3. A local fallback exists at `%USERPROFILE%\plugins\catstudio-online-log\scripts\catstudio_online_log_mcp.py`. Check the file and its supported arguments before an authorized run:

```powershell
python "$env:USERPROFILE\plugins\catstudio-online-log\scripts\catstudio_online_log_mcp.py" --tool catstudio_prepare_online_log_viewer "{}"
```


Use the issue's narrow filter. Existing payment/camera hints are MMI, HAL, MSG_IPC, APM, APLP, ATCMD, ATCommand, PRINTF, WXP, WXPAY, CAMERA, QRCODE, QR, QRDEC, SCAN and ZBAR. Do not apply unrelated presets routinely.

Check `configAfter.lastCpTextDb` against the actual firmware and treat `FILTER_NOT_APPLIED` as failure of filter setup, not success. GUI preparation does not prove captured evidence or business/device acceptance.
