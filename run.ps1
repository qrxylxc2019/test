param(
    [Parameter(Mandatory = $true)]
    [string]$Password,
    [string]$Marker = "smoke",
    [switch]$Headed,
    [string]$CaseFile = ""
)

$arguments = @("run.py", "--password", $Password)
if ($Marker) { $arguments += @("--marker", $Marker) }
if ($Headed) { $arguments += "--headed" }
if ($CaseFile) { $arguments += @("--case-file", $CaseFile) }

python @arguments
exit $LASTEXITCODE
