@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%.") do set "ROOT=%%~fI"
set "SRC_ROOT=%ROOT%\skills"
set "DST_ROOT=%USERPROFILE%\.codex\skills"

if not exist "%SRC_ROOT%" (
  echo [ERROR] Source skills folder not found: "%SRC_ROOT%"
  exit /b 1
)

if not exist "%DST_ROOT%" (
  mkdir "%DST_ROOT%" || (
    echo [ERROR] Failed to create destination folder: "%DST_ROOT%"
    exit /b 1
  )
)

set "HAS_ERROR=0"

for /D %%D in ("%SRC_ROOT%\*") do (
  set "NAME=%%~nxD"
  set "SRC=%%~fD"
  set "DST=%DST_ROOT%\!NAME!"
  set "SKIP_CREATE=0"

  if exist "!DST!" (
    for %%A in ("!DST!") do set "ATTR=%%~aA"
    echo !ATTR! | find "l" >nul
    if not errorlevel 1 (
      rmdir "!DST!" >nul 2>&1
      if exist "!DST!" (
        echo [ERROR] Failed to remove old link: "!DST!"
        set "HAS_ERROR=1"
        set "SKIP_CREATE=1"
      )
    ) else (
      echo [ERROR] Destination exists but is not a link, skipped: "!DST!"
      set "HAS_ERROR=1"
      set "SKIP_CREATE=1"
    )
  )

  if "!SKIP_CREATE!"=="0" (
    mklink /J "!DST!" "!SRC!" >nul
    if errorlevel 1 (
      echo [ERROR] Failed to create link: "!DST!" -^> "!SRC!"
      set "HAS_ERROR=1"
    ) else (
      echo [OK] "!NAME!" linked.
    )
  )
)

if "%HAS_ERROR%"=="1" (
  exit /b 1
)

echo Done.
exit /b 0
