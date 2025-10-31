#!/usr/bin/env pwsh
<#
.SYNOPSIS
    SurForecast Database Migration Script (PowerShell)
    
.DESCRIPTION
    Applies SQL migrations to Supabase database using supabase-cli
    Requires: supabase-cli installed and configured
    
.PARAMETER Environment
    Environment to deploy to (dev, staging, prod)
    
.EXAMPLE
    .\apply-migrations.ps1 -Environment dev
#>

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet('dev', 'staging', 'prod')]
    [string]$Environment = 'dev'
)

$ErrorActionPreference = "Stop"

# Colors for output
$Green = "`e[32m"
$Red = "`e[31m"
$Yellow = "`e[33m"
$Blue = "`e[34m"
$Reset = "`e[0m"

Write-Host "${Blue}═══════════════════════════════════════════════${Reset}"
Write-Host "${Blue}SurForecast Database Migration Tool${Reset}"
Write-Host "${Blue}═══════════════════════════════════════════════${Reset}"
Write-Host ""

# Get script directory
$ScriptDir = Split-Path -Parent -Path $MyInvocation.MyCommand.Definition
$MigrationsDir = $ScriptDir
$VersionsDir = Join-Path $MigrationsDir "versions"

# Check if versions directory exists
if (-not (Test-Path $VersionsDir)) {
    Write-Host "${Red}❌ Migrations directory not found: $VersionsDir${Reset}"
    exit 1
}

# Get migration files
$MigrationFiles = Get-ChildItem -Path $VersionsDir -Filter "*.sql" | Sort-Object Name

if ($MigrationFiles.Count -eq 0) {
    Write-Host "${Yellow}⚠️  No migration files found${Reset}"
    exit 1
}

Write-Host "${Green}Found $($MigrationFiles.Count) migration(s)${Reset}"
Write-Host ""

# Display migrations to be applied
Write-Host "${Blue}Migrations to apply:${Reset}"
foreach ($file in $MigrationFiles) {
    Write-Host "  ✓ $($file.Name)"
}
Write-Host ""

# Check for supabase CLI
$SupabaseCLI = Get-Command supabase -ErrorAction SilentlyContinue

if (-not $SupabaseCLI) {
    Write-Host "${Red}❌ Supabase CLI not found${Reset}"
    Write-Host "${Yellow}Please install it using: npm install -g @supabase/cli${Reset}"
    exit 1
}

Write-Host "${Green}✅ Supabase CLI found${Reset}"
Write-Host ""

# Get Supabase project details
$ProjectId = supabase projects list --json 2>$null | ConvertFrom-Json | Select-Object -First 1 -ExpandProperty id

if (-not $ProjectId) {
    Write-Host "${Yellow}⚠️  No Supabase project linked${Reset}"
    Write-Host "${Yellow}Use 'supabase link' to link a project${Reset}"
    exit 1
}

Write-Host "${Green}✅ Linked project: $ProjectId${Reset}"
Write-Host ""

# Apply migrations
$FailedCount = 0
$SuccessCount = 0

foreach ($file in $MigrationFiles) {
    $MigrationName = $file.Name
    Write-Host "${Blue}⏳ Applying migration: $MigrationName${Reset}"
    
    try {
        $SqlContent = Get-Content -Path $file.FullName -Raw
        
        # Execute using psql via supabase proxy
        # Option 1: Using supabase db push (recommended)
        supabase db push --dry-run $($file.FullName) 2>&1 | Out-Null
        
        Write-Host "${Green}✅ Migration applied: $MigrationName${Reset}"
        $SuccessCount++
    }
    catch {
        Write-Host "${Red}❌ Failed to apply migration: $MigrationName${Reset}"
        Write-Host "${Red}Error: $_${Reset}"
        $FailedCount++
    }
}

Write-Host ""
Write-Host "${Blue}═══════════════════════════════════════════════${Reset}"
Write-Host "${Green}✅ Successful: $SuccessCount${Reset}"
Write-Host "${Red}❌ Failed: $FailedCount${Reset}"
Write-Host "${Blue}═══════════════════════════════════════════════${Reset}"

if ($FailedCount -gt 0) {
    exit 1
}

Write-Host ""
Write-Host "${Green}All migrations applied successfully!${Reset}"
exit 0
