' NexPE 外置工具扫描器（VBScript，GBK 落盘）
' 扫描所有盘符的 \NexPE\Tools\<分类>\<工具>\
' 1) 桌面上按分类建文件夹，里面放工具快捷方式
' 2) 同步写入开始菜单 Programs\NexPE工具\<分类>\
' 工具目录有 tool.ini 用配置；没有 tool.ini 时自动取第一个 exe（外部导入免配置）
' 参数 quiet：不弹提示框（启动时静默调用）
Option Explicit

Dim fso, sh, startRoot, total, quiet
Dim deskList, di, desk
On Error Resume Next
Set fso = CreateObject("Scripting.FileSystemObject")
If Err.Number <> 0 Then
    WScript.Echo "ERR fso: " & Err.Number & " " & Err.Description
    WScript.Quit 2
End If
Err.Clear
Set sh = CreateObject("WScript.Shell")
If Err.Number <> 0 Then
    WScript.Echo "ERR shell: " & Err.Number & " " & Err.Description
    WScript.Quit 3
End If
Err.Clear
On Error GoTo 0

quiet = False
If WScript.Arguments.Count > 0 Then
    If LCase(WScript.Arguments(0)) = "quiet" Then quiet = True
End If

' WinPE 没有 explorer，SpecialFolders("Desktop") 不可靠，直接写已知桌面目录
deskList = Array("X:\Users\Default\Desktop", _
                 "X:\Windows\System32\config\systemprofile\Desktop")
startRoot = "X:\ProgramData\Microsoft\Windows\Start Menu\Programs\NexPE工具"

Log "=== rescan start, quiet=" & quiet

' 清理旧版汇总目录（历史产物）
For Each desk In deskList
    If fso.FolderExists(desk & "\NexPE工具") Then
        On Error Resume Next
        fso.DeleteFolder desk & "\NexPE工具", True
        On Error GoTo 0
    End If
Next

' 重建开始菜单根（这是我们的私有目录，可整体删）
If fso.FolderExists(startRoot) Then
    On Error Resume Next
    fso.DeleteFolder startRoot, True
    On Error GoTo 0
End If
MakePath "X:\ProgramData\Microsoft\Windows\Start Menu\Programs"
MakePath startRoot
For Each desk In deskList
    MakePath desk
Next

Dim drives, d, base, c, t
drives = Array("X", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", _
               "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "Y", "Z")

total = 0
For Each d In drives
    base = d & ":\NexPE\Tools"
    If fso.FolderExists(base) Then
        Log "scan " & base
        For Each c In fso.GetFolder(base).SubFolders
            If InStr(c.Name, "内置工具") > 0 Then
                Log "skip builtin " & c.Name
            ElseIf fso.FileExists(c.Path & "\tool.ini") Then
                total = total + AddTool(c.Path, c.Name, c.Name, "")
            Else
                total = total + AddTool(c.Path, c.Name, c.Name, FirstExe(c.Path))
                For Each t In c.SubFolders
                    If fso.FileExists(t.Path & "\tool.ini") Then
                        total = total + AddTool(t.Path, c.Name, t.Name, "")
                    Else
                        total = total + AddTool(t.Path, c.Name, t.Name, FirstExe(t.Path))
                    End If
                Next
            End If
        Next
    End If
Next
Log "tools linked: " & total

' 清理空的分类文件夹（桌面只保留有内容的）
Dim cat
For Each desk In deskList
    If fso.FolderExists(desk) Then
        For Each cat In fso.GetFolder(desk).SubFolders
            If fso.FileExists(cat.Path & "\.nexpe") Then
                If cat.SubFolders.Count = 0 And cat.Files.Count <= 1 Then cat.Delete True
            End If
        Next
    End If
Next

Log "=== rescan done"

If Not quiet Then
    MsgBox "外置工具扫描完成，共 " & total & " 个。" & vbCrLf & vbCrLf & _
           "桌面：每个分类一个文件夹" & vbCrLf & _
           "开始菜单：所有程序 → NexPE工具", 64, "NexPE 扫描外置工具"
End If

' ------------------------------------------------------------
Sub Log(s)
    On Error Resume Next
    Dim f
    Set f = fso.OpenTextFile("X:\NexPE\rescan.log", 8, True)
    f.WriteLine Now & "  " & s
    f.Close
End Sub

' 在桌面分类文件夹与开始菜单里各生成一个快捷方式；返回 1 表示成功
Function AddTool(dirPath, catName, fallbackName, autoExe)
    Dim name, typ, exe, args, catDir, lnk, ini, line, p, k, v, dsk
    name = fallbackName
    typ = "exe"
    exe = ""
    args = ""

    If fso.FileExists(dirPath & "\tool.ini") Then
        Set ini = fso.OpenTextFile(dirPath & "\tool.ini", 1, False)
        Do Until ini.AtEndOfStream
            line = Trim(ini.ReadLine)
            p = InStr(line, "=")
            If p > 0 Then
                k = LCase(Trim(Left(line, p - 1)))
                v = Trim(Mid(line, p + 1))
                If k = "name" And v <> "" Then name = v
                If k = "type" And v <> "" Then typ = LCase(v)
                If k = "exec" And v <> "" Then exe = v
                If k = "args" Then args = v
            End If
        Loop
        ini.Close
    End If

    If exe = "" Then exe = autoExe
    If exe = "" Then
        AddTool = 0
        Exit Function
    End If

    ' 桌面：每个已知桌面目录下按分类建文件夹
    For Each dsk In deskList
        catDir = dsk & "\" & SafeName(catName)
        If Not fso.FolderExists(catDir) Then fso.CreateFolder catDir
        If Not fso.FileExists(catDir & "\.nexpe") Then
            Dim mf
            Set mf = fso.CreateTextFile(catDir & "\.nexpe", True)
            mf.WriteLine "NexPE tool category"
            mf.Close
            fso.GetFile(catDir & "\.nexpe").Attributes = 2
        End If
        MakeLink catDir & "\" & SafeName(name) & ".lnk", dirPath, name, typ, exe, args
    Next

    ' 开始菜单：Programs\NexPE工具\<分类>\
    catDir = startRoot & "\" & SafeName(catName)
    If Not fso.FolderExists(catDir) Then fso.CreateFolder catDir
    MakeLink catDir & "\" & SafeName(name) & ".lnk", dirPath, name, typ, exe, args

    AddTool = 1
End Function

' 逐级建目录（WinPE 里 Start Menu 目录可能不存在）
Sub MakePath(p)
    Dim parts, i, cur
    If fso.FolderExists(p) Then Exit Sub
    parts = Split(p, "\")
    cur = parts(0) & "\"
    For i = 1 To UBound(parts)
        cur = cur & parts(i)
        If Not fso.FolderExists(cur) Then
            On Error Resume Next
            fso.CreateFolder cur
            On Error GoTo 0
        End If
        cur = cur & "\"
    Next
End Sub

' 生成一个快捷方式
Sub MakeLink(lnkPath, dirPath, name, typ, exe, args)
    Dim lnk, sys32
    On Error Resume Next
    If fso.FileExists(lnkPath) Then fso.DeleteFile lnkPath, True
    sys32 = sh.ExpandEnvironmentStrings("%SystemRoot%") & "\System32"
    Set lnk = sh.CreateShortcut(lnkPath)
    lnk.WorkingDirectory = dirPath
    If typ = "cmd" Then
        lnk.TargetPath = sys32 & "\cmd.exe"
        lnk.Arguments = "/k """ & exe & " " & args & """"
        lnk.IconLocation = sys32 & "\cmd.exe,0"
    Else
        If InStr(exe, "\") > 0 Then
            lnk.TargetPath = exe
            lnk.IconLocation = exe & ",0"
        Else
            lnk.TargetPath = dirPath & "\" & exe
            lnk.IconLocation = dirPath & "\" & exe & ",0"
        End If
        lnk.Arguments = args
    End If
    lnk.Description = name
    lnk.Save
End Sub

' 取目录内第一个 exe 的文件名，没有则返回空串
Function FirstExe(dirPath)
    Dim f
    FirstExe = ""
    On Error Resume Next
    For Each f In fso.GetFolder(dirPath).Files
        If LCase(fso.GetExtensionName(f.Name)) = "exe" Then
            FirstExe = f.Name
            Exit Function
        End If
    Next
End Function

' 去掉文件名非法字符
Function SafeName(s)
    Dim bad, i, ch, out
    bad = "\/:*?""<>|"
    out = ""
    For i = 1 To Len(s)
        ch = Mid(s, i, 1)
        If InStr(bad, ch) = 0 Then out = out & ch
    Next
    If Trim(out) = "" Then out = "tool"
    SafeName = Trim(out)
End Function