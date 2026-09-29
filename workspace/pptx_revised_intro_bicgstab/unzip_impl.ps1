param(
  [switch]$Z1,
  [switch]$p,
  [Parameter(Position = 0, Mandatory = $true)][string]$ArchivePath,
  [Parameter(Position = 1)][string]$EntryName
)

Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [System.IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $ArchivePath).Path)
try {
  if ($Z1) {
    foreach ($entry in $archive.Entries) { [Console]::Out.WriteLine($entry.FullName) }
    exit 0
  }
  if ($p) {
    $entry = $archive.Entries | Where-Object { $_.FullName -eq $EntryName } | Select-Object -First 1
    if ($null -eq $entry) { [Console]::Error.WriteLine("Archive entry not found: $EntryName"); exit 1 }
    $input = $entry.Open()
    try {
      $output = [Console]::OpenStandardOutput()
      $input.CopyTo($output)
      $output.Flush()
    } finally { $input.Dispose() }
    exit 0
  }
  [Console]::Error.WriteLine("Expected -Z1 or -p")
  exit 2
} finally { $archive.Dispose() }
