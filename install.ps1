[CmdletBinding()]
param([switch]$SkipSample)
$ErrorActionPreference='Stop'
& py -3.12 -u "$PSScriptRoot\Podcast\_tools\install.py"
if($LASTEXITCODE){throw 'Installation failed. Correct the error and rerun install.ps1.'}
if(!$SkipSample){
    & "$PSScriptRoot\studio.ps1" -ScriptPath "$PSScriptRoot\Podcast\_templates\example.txt" -Episode 130013
}
