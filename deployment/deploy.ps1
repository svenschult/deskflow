param([switch]$Testlauf)
$ErrorActionPreference = 'Stop'
$env:VAGRANT_CWD = Join-Path $HOME 'DeskFlow-Lab'
$env:VAGRANT_CHECKPOINT_DISABLE = '1'
$vagrant = Join-Path $env:ProgramFiles 'Vagrant\bin\vagrant.exe'
$root = Split-Path $PSScriptRoot
$target = '/opt/deskflow'
if ($Testlauf) { $target += '/test' }
$hash = & "$root\.venv\Scripts\python.exe" "$PSScriptRoot\package.py"
if ($LASTEXITCODE -or $hash -notmatch '^[0-9a-f]{64}$') { throw 'Paketfehler' }
$file = "deskflow-$hash.tar.gz"
& $vagrant upload "$root\local\deskflow.tar.gz" "/home/vagrant/$file"
if ($LASTEXITCODE) { throw 'Upload fehlgeschlagen' }
$command = "set -eu; test `$(hostname) = deskflow-server; sudo mkdir -p $target/app; sudo install -m 600 /home/vagrant/$file $target/$file; echo '$hash  $target/$file' | sudo sha256sum -c -; sudo tar -xzf $target/$file -C $target/app; sudo bash $target/app/deployment/install.sh"
& $vagrant ssh -c $command
if ($LASTEXITCODE) { throw 'Installation fehlgeschlagen' }
$ca = & $vagrant ssh -c "sudo cat $target/private/ca.crt"
if ($LASTEXITCODE) { throw 'CA fehlt' }
$cert = ($ca -join [Environment]::NewLine)
if ($cert -notmatch '(?s)-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----') { throw 'CA ungueltig' }
$name = if ($Testlauf) { 'test' } else { 'lab' }
Set-Content -Path "$root\local\deskflow-$name.crt" -Encoding ascii -Value $Matches[0]
