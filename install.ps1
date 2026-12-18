[CmdletBinding()]
param([switch]$SkipSample, [switch]$PrivatePython)
$ErrorActionPreference='Stop'
$runtime=Join-Path $PSScriptRoot 'Podcast\_runtime'
foreach($folder in @((Join-Path $PSScriptRoot 'Podcast'),$runtime)){
    if(!(Test-Path -LiteralPath $folder)){New-Item -ItemType Directory -Path $folder | Out-Null}
    if((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint){
        throw "Expected a regular directory: $folder"
    }
}
foreach($tool in 'git.exe','curl.exe','nvidia-smi.exe'){
    if(!(Get-Command $tool -ErrorAction SilentlyContinue)){throw "Install $tool first. See README.md."}
}
$python=Join-Path $runtime 'python\python.exe'
if(!(Test-Path -LiteralPath $python) -and !$PrivatePython -and (Get-Command py.exe -ErrorAction SilentlyContinue)){
    $ErrorActionPreference='Continue'
    $found=& py.exe -3.12 -c "import sys,tkinter; assert sys.maxsize>2**32; print(sys.executable)" 2>$null
    $ErrorActionPreference='Stop'
    if(!$LASTEXITCODE -and $found){$python=$found}
}
if(!(Test-Path -LiteralPath $python)){
    Write-Host 'Installing a private copy of Python 3.12 under Podcast\_runtime'
    $file=Join-Path $runtime 'python.tar.gz'
    $url='https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%2B20261215-x86_64-pc-windows-msvc-install_only.tar.gz'
    $sha='b5bd28026facbca690b9bd546d98e638a1fa9351298de0896f0d31073c4e7a81'
    & curl.exe -fSL --proto '=https' --proto-redir '=https' --retry 3 -o $file $url
    if($LASTEXITCODE -or (Get-FileHash -LiteralPath $file).Hash -ne $sha){throw 'Python download verification failed.'}
    & tar.exe -xzf $file -C $runtime
    if($LASTEXITCODE){throw 'Python extraction failed.'}
}
& $python -E -s -u "$PSScriptRoot\Podcast\_tools\install.py"
if($LASTEXITCODE){throw 'Installation failed. Correct the error and rerun install.ps1.'}
if(!$SkipSample){
    $map = (& "$PSScriptRoot\studio.ps1" -SetupLayout) | ConvertFrom-Json
    & "$PSScriptRoot\studio.ps1" -ScriptPath "$PSScriptRoot\Podcast\_templates\example.txt" -Episode 130013
    $folder=Join-Path $map.publish 'Episode130013'
    $report=Get-Content -LiteralPath (Join-Path $folder 'inspection.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Host "Installation complete. Sample inspection: $($report.summary)"
    if($report.events.Count){Write-Warning "Listen to the flagged passages in $folder\Listen and review.html"}
}
