# PowerShell script for database initialization
# Usage: .\init.ps1

Write-Host "Initializing database..." -ForegroundColor Green
Write-Host ""

# Set database connection info (modify according to your situation)
$DB_USER = "root"
$DB_PASSWORD = "cannotDescr1be"
$DB_NAME = "taxi_demand"

# Build MySQL command
if ($DB_PASSWORD -eq "") {
    $mysqlCmd = "mysql -u $DB_USER"
} else {
    $mysqlCmd = "mysql -u $DB_USER -p$DB_PASSWORD"
}

Write-Host "Creating database and tables..." -ForegroundColor Yellow
$schemaContent = Get-Content -Path "schema.sql" -Raw -Encoding UTF8
$schemaContent | & cmd /c "$mysqlCmd"

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Database initialization failed, please check MySQL connection info" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Creating indexes..." -ForegroundColor Yellow
$indexContent = Get-Content -Path "index.sql" -Raw -Encoding UTF8
$indexContent | & cmd /c "$mysqlCmd $DB_NAME"

if ($LASTEXITCODE -ne 0) {
    Write-Host "Warning: Index creation failed, some indexes may already exist" -ForegroundColor Yellow
}

Write-Host "Creating views..." -ForegroundColor Yellow
$viewsContent = Get-Content -Path "views.sql" -Raw -Encoding UTF8
$viewsContent | & cmd /c "$mysqlCmd $DB_NAME"

if ($LASTEXITCODE -ne 0) {
    Write-Host "Warning: View creation failed, some views may already exist" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Database initialization completed!" -ForegroundColor Green
Write-Host "Database name: $DB_NAME" -ForegroundColor Green
Write-Host ""
Read-Host "Press Enter to exit"
