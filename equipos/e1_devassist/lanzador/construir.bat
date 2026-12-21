@echo off
rem Compila DevAssist.exe con el compilador de C# que trae Windows (no hay que instalar nada).
rem Resultado: equipos\e1_devassist\DevAssist.exe
setlocal
cd /d "%~dp0"
set CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe
if not exist "%CSC%" set CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe
if not exist devassist.ico ..\..\..\.venv\Scripts\python.exe crear_icono.py
"%CSC%" /nologo /target:winexe /optimize+ /codepage:65001 /win32icon:devassist.ico ^
  /r:System.Windows.Forms.dll /r:System.Drawing.dll /out:..\DevAssist.exe DevAssist.cs
if errorlevel 1 (echo Error al compilar & exit /b 1)
echo Listo: %~dp0..\DevAssist.exe
