@echo off
chcp 65001 >nul
echo 清空数据库数据...
echo.

REM 读取数据库配置
set /p DB_USER="请输入MySQL用户名 (默认: root): "
if "%DB_USER%"=="" set DB_USER=root

set /p DB_PASSWORD="请输入MySQL密码 (默认: cannotDescr1be): "
if "%DB_PASSWORD%"=="" set DB_PASSWORD=cannotDescr1be

echo.
echo 警告：此操作将删除所有TRIP_RECORD和REGION表的数据！
set /p CONFIRM="确认继续？(yes/no): "
if /i not "%CONFIRM%"=="yes" (
    echo 操作已取消
    exit /b
)

echo.
echo 正在清空数据...

if "%DB_PASSWORD%"=="" (
    mysql -u %DB_USER% taxi_demand < clear_data.sql
) else (
    mysql -u %DB_USER% -p%DB_PASSWORD% taxi_demand < clear_data.sql
)

if %ERRORLEVEL% EQU 0 (
    echo.
    echo 数据清空完成！
) else (
    echo.
    echo 数据清空失败，请检查错误信息
)

pause

