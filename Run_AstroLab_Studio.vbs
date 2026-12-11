Set fso = CreateObject("Scripting.FileSystemObject")
Set WshShell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = baseDir
pythonw = baseDir & "\.venv\Scripts\pythonw.exe"
appScript = baseDir & "\studio_app.py"
WshShell.Run """" & pythonw & """ """ & appScript & """", 0, False
