param([string]$HostVoice,[string]$ExpertVoice,[switch]$Archive,[switch]$SetupLayout,[switch]$ListVoices,[string]$PreviewVoice,[Parameter(Position=0)][string]$Document,[int]$Episode=0,[string]$ScriptPath,[switch]$CheckOnly,[switch]$DraftOnly,[switch]$NoWindow,[ValidateSet('Online','Offline')][string]$Writer='Online')
$ErrorActionPreference='Stop'
$lab=Join-Path $PSScriptRoot 'Podcast\_runtime\voiceLab'
if(Test-Path "$PSScriptRoot\voiceLab"){$lab=Join-Path $PSScriptRoot 'voiceLab'}
$config=Join-Path $PSScriptRoot 'Podcast\_config\runtime.local.txt'
if(!(Test-Path $config)){$config=Join-Path $PSScriptRoot 'runtime.local.txt'}
if(Test-Path $config){$lab=Get-Content $config -TotalCount 1}
$paramsList=@('-X','utf8','-u',"$PSScriptRoot\Podcast\_tools\pipeline.py",$Episode)
$paramsList+=@('--writer',$Writer)
if($HostVoice){$paramsList+=@('--host',$HostVoice)}
if($ExpertVoice){$paramsList+=@('--expert',$ExpertVoice)}
if($ListVoices){$paramsList+='--list'}
if($PreviewVoice){$paramsList+=@('--preview',$PreviewVoice)}
if($Document){$paramsList+=@('--document',(Resolve-Path -LiteralPath $Document).Path)}
if($ScriptPath){$paramsList+=@('--script',(Resolve-Path -LiteralPath $ScriptPath).Path)}
if($CheckOnly){$paramsList+='--check'}
if($DraftOnly){$paramsList+='--draft'}
if($NoWindow){$paramsList+='--quiet'}
$exe=Join-Path $lab 'env\Scripts\python.exe'
if($SetupLayout -or $Archive){$paramsList=@('-X','utf8',"$PSScriptRoot\Podcast\_tools\layout.py")}
if($Archive){
    $json=if(Test-Path $exe){& $exe @paramsList}else{py -3.12 @paramsList}
    if($LASTEXITCODE){throw 'Layout validation failed'}
    $archiveDir=($json | ConvertFrom-Json).archive
    $rev=git -C $PSScriptRoot rev-parse --short HEAD
    if($LASTEXITCODE){throw 'Archive requires a Git clone with a commit.'}
    $name="Podcast-offline-$rev-$(Get-Date -Format yyyyMMdd-HHmmssfff).zip"
    $dest=Join-Path $archiveDir $name
    git -C $PSScriptRoot archive --format=zip --prefix=Podcast-offline/ -o $dest HEAD
    if($LASTEXITCODE){throw 'Git archive failed'}
    Write-Output $dest
    return
}
if(Test-Path $exe){& $exe @paramsList}else{py -3.12 @paramsList}
if($LASTEXITCODE){throw 'Podcast Studio stopped. See the error above.'}
