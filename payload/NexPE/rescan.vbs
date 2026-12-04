' NexPE 外置工具扫描器（VBScript，GBK 落盘）
' 扫描所有盘符的 \NexPE\Tools\<分类>\<工具>\tool.ini
' 在桌面生成 "NexPE工具\<分类>\<工具>.lnk"，不污染桌面
Option Explicit

Dim fso, sh, desk, rootFolder, total
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

desk = sh.SpecialFolders("Desktop")
rootFolder = desk & "\NexPE工具"

If fso.FolderExists(rootFolder) Then fso.DeleteFolder rootFolder, True
fso.CreateFolder rootFolder

Dim drives, d, base, c, t
drives = Array("X", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", _
               "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "Y", "Z")

total = 0
For Each d In drives
    base = d & ":\NexPE\Tools"
    If fso.FolderExists(base) Then
        For Each c In fso.GetFolder(base).SubFolders
            If fso.FileExists(c.Path & "\tool.ini") Then
                total = total + AddTool(c.Path, c.Name, c.Name, "")
            Else
                ' 一级目录本身只有 exe、没有 tool.ini 时也登记
                total = total + AddTool(c.Path, c.Name, c.Name, "")
                For Each t In c.SubFolders
                    If fso.FileExists(t.Path & "\tool.ini") Then
                        total = total + AddTool(t.Path, c.Name, t.Name, "")
                    Else
                        ' 外部导入：无 tool.ini 时自动取目录内第一个 exe
                        total = total + AddTool(t.Path, c.Name, t.Name, FirstExe(t.Path))
                    End If
                Next
            End If
        Next
    End If
Next

' 空分类目录清理
Dim cat
For Each cat In fso.GetFolder(rootFolder).SubFolders
    If cat.SubFolders.Count = 0 And cat.Files.Count = 0 Then
        cat.Delete True
    End If
Next

MsgBox "外置工具扫描完成，共 " & total & " 个。" & vbCrLf & vbCrLf & _
       "位置：" & rootFolder, 64, "NexPE 扫描外置工具"

' ------------------------------------------------------------
' 读取 tool.ini，生成快捷方式；返回 1 表示成功
Function AddTool(dirPath, catName, fallbackName, autoExe)
    Dim name, typ, exe, args, catDir, lnkPath, lnk, ini, line, p, k, v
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

    ' 没有 tool.ini 或没写 Exec 时，用自动识别到的 exe 兑底
    If exe = "" Then exe = autoExe
    If exe = "" Then
        AddTool = 0
        Exit Function
    End If

    catDir = rootFolder & "\" & SafeName(catName)
    If Not fso.FolderExists(catDir) Then fso.CreateFolder catDir
    lnkPath = catDir & "\" & SafeName(name) & ".lnk"
    If fso.FileExists(lnkPath) Then fso.DeleteFile lnkPath, True

    Set lnk = sh.CreateShortcut(lnkPath)
    lnk.WorkingDirectory = dirPath
    If typ = "cmd" Then
        lnk.TargetPath = sh.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\cmd.exe"
        lnk.Arguments = "/k """ & exe & " " & args & """"
        lnk.IconLocation = sh.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\cmd.exe,0"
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
    AddTool = 1
End Function

' 取目录内第一个 exe 的文件名，没有则返回空串
Function FirstExe(dirPath)
    Dim f
    FirstExe = ""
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