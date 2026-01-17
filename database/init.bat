@echo off
chcp 65001 >nul 2>&1
echo Initializing database...
echo.

REM Set database connection info (modify according to your situation)
set DB_USER=root
set DB_PASSWORD=cannotDescr1be
set DB_NAME=taxi_demand

echo Creating database and tables...
if "%DB_PASSWORD%"=="" (
    mysql -u %DB_USER% < schema.sql
) else (
    mysql -u %DB_USER% -p%DB_PASSWORD% < schema.sql
)

if errorlevel 1 (
    echo Error: Database initialization failed, please check MySQL connection info
    pause
    exit /b 1
)

echo Creating indexes...
if "%DB_PASSWORD%"=="" (
    mysql -u %DB_USER% %DB_NAME% < index.sql
) else (
    mysql -u %DB_USER% -p%DB_PASSWORD% %DB_NAME% < index.sql
)

if errorlevel 1 (
    echo Warning: Index creation failed, some indexes may already exist
)

echo Creating views...
if "%DB_PASSWORD%"=="" (
    mysql -u %DB_USER% %DB_NAME% < views.sql
) else (
    mysql -u %DB_USER% -p%DB_PASSWORD% %DB_NAME% < views.sql
)

if errorlevel 1 (
    echo Warning: View creation failed, some views may already exist
)

echo.
echo Database initialization completed!
echo Database name: %DB_NAME%
echo.
pause
