@echo off
setlocal EnableDelayedExpansion

:: Set project directories
set "FETCHER_DIR=C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher"
set "FLASK_DIR=C:\Users\UK-CST-09\Desktop\CopartProject\ProjectFlask"
set "APP_DIR=C:\Users\UK-CST-09\Desktop\CopartProject\App"
set "PYTHON_EXE=C:\Python313\python.exe"

:: Validate directories
if not exist "%FETCHER_DIR%" (
    echo Error: Directory "%FETCHER_DIR%" does not exist
    exit /b 1
)
if not exist "%FLASK_DIR%" (
    echo Error: Directory "%FLASK_DIR%" does not exist
    exit /b 1
)
if not exist "%APP_DIR%" (
    echo Error: Directory "%APP_DIR%" does not exist
    exit /b 1
)


:: Get current date and time for unique log file
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "CURRENT_DATE=%dt:~0,4%-%dt:~4,2%-%dt:~6,2%"
set "CURRENT_TIME=%dt:~8,2%-%dt:~10,2%-%dt:~12,2%"
set "LOG_FILE=%FETCHER_DIR%\logs\refresh_auctions_%CURRENT_DATE%_%CURRENT_TIME%.log"
set "FLASK_LOG=%FLASK_DIR%\logs\flask_output_%CURRENT_DATE%_%CURRENT_TIME%.log"
if not exist "%FETCHER_DIR%\logs" mkdir "%FETCHER_DIR%\logs"
if not exist "%FLASK_DIR%\logs" mkdir "%FLASK_DIR%\logs"

:: Check if Flask is already running on port 5000
echo Checking for existing Flask server at %time%... >> "%LOG_FILE%"
netstat -aon | findstr ":5000" >nul
if %errorlevel% equ 0 (
    echo Flask server already running on port 5000, attempting to terminate... >> "%LOG_FILE%"
    for /f "tokens=5" %%i in ('netstat -aon ^| findstr ":5000"') do (
        taskkill /PID %%i /F >> "%LOG_FILE%" 2>&1
        if !errorlevel! equ 0 (
            echo Terminated Flask server with PID %%i >> "%LOG_FILE%"
        ) else (
            echo Failed to terminate Flask server with PID %%i >> "%LOG_FILE%"
        )
    )
    timeout /t 5 >nul
)

:: Run fetchYards.js to refresh auctions
echo Running fetchYards.js at %time%... >> "%LOG_FILE%"
cd /d "%FETCHER_DIR%" || (
    echo Error: Cannot change to directory "%FETCHER_DIR%" >> "%LOG_FILE%"
    exit /b 1
)
node fetchYards.js >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo fetchYards.js failed with error code %errorlevel% >> "%LOG_FILE%"
    exit /b 1
)

:: Wait and check for successful execution
set /a "RETRY_COUNT=0"
:CHECK_REFRESH
set /a "RETRY_COUNT+=1"
if !RETRY_COUNT! GEQ 12 (
    echo Timeout waiting for fetchYards.js completion >> "%LOG_FILE%"
    exit /b 1
)
findstr /C:"Saved" /C:"Copart UK auctions" "%LOG_FILE%" >nul
if %errorlevel% equ 0 (
    echo fetchYards.js completed successfully at %time% >> "%LOG_FILE%"
) else (
    timeout /t 5 >nul
    goto CHECK_REFRESH
)

:: Start flask_app.py in the background with separate log
echo Starting flask_app.py at %time%... >> "%LOG_FILE%"
cd /d "%FLASK_DIR%" || (
    echo Error: Cannot change to directory "%FLASK_DIR%" >> "%LOG_FILE%"
    exit /b 1
)
start "" "%PYTHON_EXE%" flask_app.py > "%FLASK_LOG%" 2>&1
if %errorlevel% neq 0 (
    echo flask_app.py failed to start with error code %errorlevel% >> "%LOG_FILE%"
    exit /b 1
)
echo Waiting for Flask server to initialize... >> "%LOG_FILE%"
timeout /t 5 >nul
echo flask_app.py started in background at %time% >> "%LOG_FILE%"

:: Run main.py
echo Running main.py at %time%... >> "%LOG_FILE%"
cd /d "%APP_DIR%" || (
    echo Error: Cannot change to directory "%APP_DIR%" >> "%LOG_FILE%"
    exit /b 1
)
echo Current directory: %CD% >> "%LOG_FILE%"
"%PYTHON_EXE%" "%APP_DIR%\main.py" >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo main.py failed with error code %errorlevel% >> "%LOG_FILE%"
    exit /b 1
)
echo main.py completed successfully at %time% >> "%LOG_FILE%"

echo All tasks completed at %time% >> "%LOG_FILE%"
exit /b 0