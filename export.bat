@echo off
echo ===================================================
echo [1/3] Activating Space-Saving Shared Environment...
echo ===================================================
call conda activate shared_env

echo.
echo ===================================================
echo [2/3] Automatically Scanning Code for Dependencies...
echo ===================================================
pipreqs . --force

echo.
echo ===================================================
echo [3/3] Exporting Project to USB Drive...
echo ===================================================
:: Change E:\ to your actual USB drive letter when ready
set "USB_PATH=E:\ExportedUtilities\utility1"

echo Creating USB directory...
mkdir "%USB_PATH%" 2>nul

echo Copying your clean code files...
xcopy /s /e /y /i /exclude:exclude_list.txt . "%USB_PATH%"

echo.
echo SUCCESS! Your project is safely bundled onto your USB drive.
pause
