Set fso = CreateObject("Scripting.FileSystemObject")
Set WshShell = CreateObject("WScript.Shell")
baseDir = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = baseDir
Set env = WshShell.Environment("Process")
env("OPENBLAS_NUM_THREADS") = "1"
env("OMP_NUM_THREADS") = "1"
pythonw = baseDir & "\.venv\Scripts\pythonw.exe"
appScript = baseDir & "\studio_app.py"
WshShell.Run """" & pythonw & """ """ & appScript & """", 0, False
