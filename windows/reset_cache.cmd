@echo off
rem Flushes the Windows file cache before each trial (server.py runs this
rem through FROST_CACHE_CMD). Needs an Administrator terminal.
rem   -Es : empty the system working set (active file-cache pages -> standby)
rem   -Et : empty the standby list (drops the cached file pages)
rem Working sets (-Ew) are left alone: emptying them would page out Chrome
rem itself and add noise to the next trace.

rem Without Administrator rights RAMMap does nothing but still exits 0, so
rem check first and fail loudly instead.
net session >nul 2>&1
if errorlevel 1 (
  echo needs an Administrator terminal: RAMMap cannot reset the cache without it
  exit /b 1
)
if "%RAMMAP%"=="" set "RAMMAP=C:\tools\RAMMap64.exe"
"%RAMMAP%" -Es || exit /b 1
"%RAMMAP%" -Et || exit /b 1
