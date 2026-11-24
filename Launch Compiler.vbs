Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
folder = files.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = folder
On Error Resume Next
shell.Run "pythonw.exe " & Chr(34) & folder & "\compiler_ui.py" & Chr(34), 1, False
If Err.Number <> 0 Then
    MsgBox "Could not start Python. Install Python 3.10 or later with Tkinter and add Python to PATH.", 16, "Codebase Compiler"
End If
