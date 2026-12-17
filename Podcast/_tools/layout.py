from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
paths={key:ROOT/'Podcast'/name for key,name in dict(scripts='02_scripts',audio='03_audio',review='04_review',publish='05_publish').items()}
for folder in paths.values(): folder.mkdir(parents=True,exist_ok=True)

local=ROOT/'runtime.local.txt'
config=local.read_text(encoding='utf-8-sig').splitlines() if local.exists() else []
LAB=Path(config[0]) if config else ROOT/'voiceLab'
