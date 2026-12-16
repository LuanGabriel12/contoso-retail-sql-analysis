param(
 [Parameter(Mandatory)][ValidateRange(1,65535)][int]$Port,
 [Parameter(Mandatory)][string]$AdomdDll,
 [Parameter(Mandatory)][string]$OutputCsv,
 [string]$Catalog,
 [switch]$PrecisionDiagnostic
)
# Connects only to an already-running Power BI Desktop engine on loopback. No refresh, write or publish.
$ErrorActionPreference='Stop'
Add-Type -Path (Resolve-Path $AdomdDll).Path
$cs=[System.Data.Common.DbConnectionStringBuilder]::new()
$cs['Data Source']="localhost:$Port"
if($Catalog){ $cs['Initial Catalog']=$Catalog }
$connection=[Microsoft.AnalysisServices.AdomdClient.AdomdConnection]::new($cs.ConnectionString)
try {
 $connection.Open()
 $query=$connection.CreateCommand()
 $query.CommandText=Get-Content (Join-Path $PSScriptRoot '../powerbi/etapa06/reconciliation.dax') -Encoding utf8 -Raw
 if($PrecisionDiagnostic) {
   # Recompute only the ratio directly from matching base measures as a double.
   # This is separate from the value serialized from the existing model measure.
   $query.CommandText=$query.CommandText.Replace('[Receita por Unidade]','DIVIDE(CONVERT([Vendas Totais], DOUBLE), CONVERT([Unidades Vendidas], DOUBLE))')
 }
 $reader=$query.ExecuteReader()
 try {
   $rows=while($reader.Read()){
     $data=[ordered]@{}
     for($i=0;$i -lt $reader.FieldCount;$i++){
       $name=$reader.GetName($i) -replace '^.*\[(?<v>[^\]]+)\]$','${v}'
       $v=$reader.GetValue($i)
       $data[$name]=if($v -is [DBNull]){''} elseif($v -is [double] -or $v -is [float]){
         $v.ToString('R',[Globalization.CultureInfo]::InvariantCulture)
       } elseif($v -is [IFormattable]){ $v.ToString($null,[Globalization.CultureInfo]::InvariantCulture) } else {[string]$v}
     }
     [pscustomobject]$data
   }
   $rows | Export-Csv -LiteralPath $OutputCsv -NoTypeInformation -Encoding utf8 -UseQuotes AsNeeded
 } finally { $reader.Dispose();$query.Dispose() }
} finally { $connection.Dispose() }
