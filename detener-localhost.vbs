Set shell = CreateObject("WScript.Shell")
scriptPath = Replace(WScript.ScriptFullName, "detener-localhost.vbs", "detener-localhost-background.ps1")
cmd = "powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & scriptPath & """"
shell.Run cmd, 0, False
