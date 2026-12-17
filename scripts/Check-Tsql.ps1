param([string]$ScriptDom)
$ErrorActionPreference='Stop'
if (-not $ScriptDom) {
  $ScriptDom=Get-ChildItem "$env:ProgramFiles\Microsoft SQL Server Management Studio*" -Recurse -Filter Microsoft.SqlServer.TransactSql.ScriptDom.dll -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $ScriptDom) { throw 'Informe o caminho da DLL Microsoft.SqlServer.TransactSql.ScriptDom.'}
Add-Type -Path $ScriptDom
$root=(Get-Item (Join-Path $PSScriptRoot '..')).FullName
$parser=[Microsoft.SqlServer.TransactSql.ScriptDom.TSql170Parser]::new($true)
foreach($f in (Get-ChildItem (Join-Path $root 'sql/etapa06') -Filter '*.sql' | Sort-Object Name)){
  $source=Get-Content -LiteralPath $f.FullName -Encoding utf8 -Raw
  $source=[regex]::Replace($source,'(?m)^:r sql/etapa06/bridge_core.sql\s*$',{
    Get-Content -LiteralPath (Join-Path $root 'sql/etapa06/bridge_core.sql') -Encoding utf8 -Raw
  })
  $issues=$null
  $reader=[System.IO.StringReader]::new($source)
  try {$null=$parser.Parse($reader,[ref]$issues)} finally {$reader.Dispose()}
  if ($issues.Count -gt 0) {
    $issues | ForEach-Object {Write-Output "$($f.Name):$($_.Line):$($_.Column) $($_.Message)"}
    throw "Falha na análise sintática de $($f.Name)"
  }
  Write-Output "PASS ScriptDom 170: $($f.Name)"
}
