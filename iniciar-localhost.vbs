Set shell = CreateObject("WScript.Shell")
scriptPath = Replace(WScript.ScriptFullName, "iniciar-localhost.vbs", "iniciar-localhost-background.ps1")
cmd = "powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & scriptPath & """ -OpenBrowser"
shell.Run cmd, 0, False
