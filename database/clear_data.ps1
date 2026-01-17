# 清空数据库数据（PowerShell版本）

Write-Host "清空数据库数据..." -ForegroundColor Yellow
Write-Host ""

# 读取数据库配置
$DB_USER = Read-Host "请输入MySQL用户名 (默认: root)"
if ([string]::IsNullOrEmpty($DB_USER)) {
    $DB_USER = "root"
}

$DB_PASSWORD = Read-Host "请输入MySQL密码 (默认: cannotDescr1be)" -AsSecureString
$DB_PASSWORD_PLAIN = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($DB_PASSWORD)
)
if ([string]::IsNullOrEmpty($DB_PASSWORD_PLAIN)) {
    $DB_PASSWORD_PLAIN = "cannotDescr1be"
}

Write-Host ""
Write-Host "警告：此操作将删除所有TRIP_RECORD和REGION表的数据！" -ForegroundColor Red
$CONFIRM = Read-Host "确认继续？(yes/no)"
if ($CONFIRM -ne "yes") {
    Write-Host "操作已取消" -ForegroundColor Yellow
    exit
}

Write-Host ""
Write-Host "正在清空数据..." -ForegroundColor Green

# 执行SQL文件
$sqlFile = Join-Path $PSScriptRoot "clear_data.sql"
$sqlContent = Get-Content $sqlFile -Raw

if ([string]::IsNullOrEmpty($DB_PASSWORD_PLAIN)) {
    $sqlContent | mysql -u $DB_USER taxi_demand
} else {
    $env:MYSQL_PWD = $DB_PASSWORD_PLAIN
    $sqlContent | mysql -u $DB_USER taxi_demand
    Remove-Item Env:\MYSQL_PWD
}

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "数据清空完成！" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "数据清空失败，请检查错误信息" -ForegroundColor Red
}

