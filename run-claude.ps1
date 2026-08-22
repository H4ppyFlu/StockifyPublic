# Loads key=value pairs from .env into this process's environment,
# then launches Claude Code. This lets .mcp.json's ${VAR} substitution
# (which only reads the real process environment, not .env files)
# resolve secrets like ALPHAVANTAGE_API_KEY without setting them
# permanently at the OS/user level.
#
# Usage: .\run-claude.ps1 [any args you'd normally pass to `claude`]

$envFile = Join-Path $PSScriptRoot '.env'

if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        $line = $_.Trim()
        $isBlankOrComment = -not $line -or $line.StartsWith('#')
        if (-not $isBlankOrComment -and $line.Contains('=')) {
            $key, $value = $line.Split('=', 2)
            $key = $key.Trim()
            $value = $value.Trim().Trim('"').Trim("'")
            Set-Item -Path "Env:$key" -Value $value
        }
    }
} else {
    Write-Warning ".env not found at $envFile - MCP server env vars may be unresolved."
}

claude @args
