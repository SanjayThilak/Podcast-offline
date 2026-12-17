param([string]$HostVoice,[string]$ExpertVoice,[switch]$ListVoices,[string]$PreviewVoice,[Parameter(Position=0)][string]$Document,[int]$Episode=0,[string]$ScriptPath,[switch]$CheckOnly,[switch]$DraftOnly,[switch]$NoWindow,[ValidateSet('Online','Offline')][string]$Writer='Online')
$ErrorActionPreference='Stop'
$lab=Join-Path $PSScriptRoot 'voiceLab'
$config=Join-Path $PSScriptRoot 'runtime.local.txt'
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
if(Test-Path $exe){& $exe @paramsList}else{py -3.12 @paramsList}
if($LASTEXITCODE){throw 'Podcast Studio stopped. See the error above.'}
