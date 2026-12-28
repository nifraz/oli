@echo off
rem Start Oli as a music server for the phones, tablets and other computers on your Wi-Fi. It is what lan-server.sh is on Linux and macOS.
rem   lan-server.cmd ["MUSIC FOLDER"] [PORT]
rem Without a folder it takes the first one with a library in it: on any drive, in a folder of a drive, or in Music. So a double-click is enough.
setlocal DisableDelayedExpansion
chcp 65001 >nul
title Oli
set "HERE=%~dp0"
set "MUSIC=%~1"
set "PORT=%~2"
if not defined PORT set "PORT=8080"

rem the program itself, as "python" may be a batch file, or the one of Windows that only opens the Store
set "PYTHONIOENCODING=utf-8"
set "PY="
for %%C in ("python" "py -3") do if not defined PY for /f "delims=" %%P in ('%%~C -c "import sys; sys.version_info >= (3, 10) and print(sys.executable)" 2^>nul') do set "PY=%%P"
if not defined PY (
  echo Oli needs Python 3.10 or later: https://www.python.org/downloads/
  goto failed
)

if defined MUSIC goto chosen
for %%D in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
  if exist "%%D:\_Player\library.js" set "MUSIC=%%D:" & goto chosen
  for /d %%F in (%%D:\*) do if exist "%%F\_Player\library.js" set "MUSIC=%%F" & goto chosen
)
if exist "%USERPROFILE%\Music\_Player\library.js" set "MUSIC=%USERPROFILE%\Music" & goto chosen
for /f "delims=" %%F in ('dir /b /ad "%USERPROFILE%\Music" 2^>nul') do if exist "%USERPROFILE%\Music\%%F\_Player\library.js" set "MUSIC=%USERPROFILE%\Music\%%F" & goto chosen
echo Could not find a music folder by itself. Say where it is:
echo   lan-server.cmd "D:\Music"
goto failed

:chosen
rem the dot is for a folder that ends in \, which would take the quote after it along
if not exist "%MUSIC%\." (
  echo There is no folder "%MUSIC%"
  goto failed
)

echo Building the page...
"%PY%" "%HERE%build_web.py" --out "%HERE%dist"
if errorlevel 1 goto failed

rem songs that are new or changed since the last time. If the build stops, such as when many songs are missing, the old library is served
if not exist "%MUSIC%\_Player\library.js" goto start
echo Looking for new songs...
"%PY%" "%HERE%build_player.py" "%MUSIC%\."
if errorlevel 1 echo The library stays as it was.

:start
echo.
echo If another device cannot connect, allow Python in the Windows firewall, for private networks.
rem each listener has a profile. The "Owner" code that is printed below makes the one who types it in Oli the owner of the server
"%PY%" "%HERE%serve.py" "%MUSIC%\." --host 0.0.0.0 --profiles --rescan 60 --port "%PORT%" --web-dir "%HERE%dist"
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
pause
exit /b 1
