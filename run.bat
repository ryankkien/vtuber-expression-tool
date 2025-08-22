@echo off
echo Starting VTuber Expression Tool...
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found!
    echo Please run: python -m venv venv
    pause
    exit /b 1
)

REM Check if VTube Studio is running
echo Checking for VTube Studio...
tasklist | find "VTubeStudio.exe" >nul
if %errorlevel% neq 0 (
    echo WARNING: VTube Studio is not running!
    echo Please start VTube Studio and enable API access before continuing.
    echo.
    pause
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if dependencies are installed
python -c "import sounddevice" 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Dependencies not installed in virtual environment!
    echo Installing dependencies...
    pip install -r requirements.txt
)

REM Run the main application
echo Starting expression detection...
python src\main.py

pause