@echo off
setlocal EnableDelayedExpansion

:: Set project directory (ensure proper quoting for spaces)
set "PROJECT_DIR=C:\Users\UK-CST-09\Desktop\CopartProject\copart-yard-fetcher"
if not exist "%PROJECT_DIR%" (
    echo Error: Directory "%PROJECT_DIR%" does not exist >> "%LOG_FILE%"
    exit /b 1
)
cd /d "%PROJECT_DIR%" || (
    echo Error: Cannot change to directory "%PROJECT_DIR%" >> "%LOG_FILE%"
    exit /b 1
)

:: Get current date in YYYY-MM-DD format
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "CURRENT_DATE=%dt:~0,4%-%dt:~4,2%-%dt:~6,2%"

:: Log file for output
set "LOG_FILE=%PROJECT_DIR%\logs\refresh_and_scrape_%CURRENT_DATE%.log"
if not exist "%PROJECT_DIR%\logs" mkdir "%PROJECT_DIR%\logs"

:: Run fetchYards.js to refresh auctions
echo Running fetchYards.js at %time%... >> "%LOG_FILE%"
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

:: Read copart_auctions.json to get yards for today
set "JSON_FILE=%PROJECT_DIR%\data\copart_auctions.json"
if not exist "%JSON_FILE%" (
    echo Error: copart_auctions.json not found >> "%LOG_FILE%"
    exit /b 1
)

:: Use PowerShell to parse JSON and extract yard numbers for today's auctions
echo Extracting yard numbers for %CURRENT_DATE%... >> "%LOG_FILE%"
set "YARD_LIST="
set "TEMP_FILE=%PROJECT_DIR%\logs\temp_yard_list.txt"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference = 'Stop'; try { $json = Get-Content -Raw -Path '%JSON_FILE%' | ConvertFrom-Json; $today = [datetime]::ParseExact('%CURRENT_DATE%', 'yyyy-MM-dd', $null); $todayMs = [int64]($today.ToUniversalTime() - (Get-Date '1970-01-01')).TotalMilliseconds; Write-Output \"Debug: todayMs=$todayMs\" | Out-File -FilePath '%TEMP_FILE%' -Encoding ASCII; $yards = $json | Where-Object { [math]::Abs($_.auctionDate.date - $todayMs) -lt 86400000 } | ForEach-Object { $_.yards | ForEach-Object { $_.number } } | Select-Object -Unique; Write-Output \"Debug: Found $($yards.Count) yards\" | Out-File -FilePath '%TEMP_FILE%' -Encoding ASCII -Append; $yards | Out-File -FilePath '%TEMP_FILE%' -Encoding ASCII -Append; $yards | ForEach-Object { Write-Output $_ } } catch { Write-Output \"Error in PowerShell: $($_.Exception.Message)\" | Out-File -FilePath '%TEMP_FILE%' -Encoding ASCII; exit 1 }" >> "%LOG_FILE%" 2>&1
if %errorlevel% neq 0 (
    echo PowerShell command failed with error code %errorlevel% >> "%LOG_FILE%"
    type "%TEMP_FILE%" >> "%LOG_FILE%" 2>nul
    exit /b 1
)

:: Process temp file to extract yard numbers
set "YARD_LIST="
if exist "%TEMP_FILE%" (
    for /f "tokens=*" %%i in ('type "%TEMP_FILE%" ^| findstr /R "^[0-9][0-9]*$"') do (
        set "YARD_LIST=!YARD_LIST! %%i"
        echo Appending yard number: %%i >> "%LOG_FILE%"
    )
) else (
    echo Error: PowerShell output file not created >> "%LOG_FILE%"
    exit /b 1
)

:: Debug: Log YARD_LIST content
echo Debug: YARD_LIST after processing: "!YARD_LIST!" >> "%LOG_FILE%"

:: Check if YARD_LIST is empty
if "!YARD_LIST!"=="" (
    echo No auctions found for %CURRENT_DATE% or PowerShell error occurred >> "%LOG_FILE%"
    exit /b 0
) else (
    echo Yard numbers extracted: !YARD_LIST! >> "%LOG_FILE%"
)

:: Scrape each yard
for %%y in (!YARD_LIST!) do (
    echo Starting scrape for yard %%y on %CURRENT_DATE% at %time%... >> "%LOG_FILE%"
    node -e "import getCopartData from './copart3.js'; getCopartData('%%y', '%CURRENT_DATE%', { sender: { send: (channel, msg) => console.log(`[${channel}] ${msg}`) } });" >> "%LOG_FILE%" 2>&1
    
    :: Wait for scraping to complete
    set /a "RETRY_COUNT=0"
    :CHECK_SCRAPE
    set /a "RETRY_COUNT+=1"
    if !RETRY_COUNT! GEQ 12 (
        echo Timeout waiting for scraping yard %%y completion >> "%LOG_FILE%"
        exit /b 1
    )
    findstr /C:"Data saved to" "%LOG_FILE%" >nul
    if %errorlevel% equ 0 (
        echo Scraping for yard %%y completed at %time% >> "%LOG_FILE%"
    ) else (
        timeout /t 5 >nul
        goto CHECK_SCRAPE
    )
)

echo All tasks completed at %time% >> "%LOG_FILE%"
exit /b 0