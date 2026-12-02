@echo off
setlocal
pushd "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    set "ACRE_PY=py -3"
) else (
    set "ACRE_PY=python"
)

%ACRE_PY% -c "import sys; raise SystemExit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 goto python_missing
%ACRE_PY% -c "import tkinter, tkinterdnd2, cv2, numpy, scipy; from PIL import ImageTk, ImageGrab" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    %ACRE_PY% -m pip install -r "geoglyph_app\requirements.txt"
    if errorlevel 1 goto failed
)
%ACRE_PY% "geoglyph_app\app.py" %*
if errorlevel 1 goto failed
popd
exit /b 0

:python_missing
echo Python 3.10 or newer with Tcl/Tk is required.
:failed
echo Geoglyph editor could not start.
popd
pause
exit /b 1
