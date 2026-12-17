# Podcast - offline

Turn a text PDF or Markdown document into a two-speaker podcast on Windows. **The default online writer sends extracted document text to OpenAI through Codex CLI using your signed-in account.** This uses online usage allowance. Only use documents you can share. For online writing, install the CLI and run `codex login` first. Rendering, alignment and inspection remain local.

Use -Writer Offline to keep documents local with Qwen. There is no automatic fallback. Online and offline runs use different episode IDs and caches. Repeating an unchanged document reuses its draft. Use -DraftOnly to review before rendering. Prepared scripts and -CheckOnly bypass online writing. Frank asks questions and Maya explains. VibeVoice renders the dialogue, Whisper aligns it and the inspector selects takes. No runtime, reference voices or private files are distributed.

## 1. Download or clone

Sign in to GitHub with an account that has access. Open the [GitHub repository](https://github.com/SanjayThilak/Podcast-offline). Choose Code, then Download ZIP and extract the archive. Alternatively, open PowerShell and run these two commands.

    git clone https://github.com/SanjayThilak/Podcast-offline.git

    Set-Location .\Podcast-offline

If you used the ZIP, open PowerShell in the extracted folder containing studio.ps1. Run all following commands from that folder.

## ICM workspace

Run this once to create the folders and print their paths. Every studio command also checks the layout and restores missing directories. Git and ZIP downloads omit empty directories.

    .\studio.ps1 -SetupLayout

Keep only README.md, studio.ps1 and Git metadata at the repository root. Store project files under Podcast. Put original documents in 01_sources or pass an external path to read them in place. The studio saves dialogue in 02_scripts, working audio and locks in 03_audio, inspection takes in 04_review and finished episodes, progress and logs in 05_publish.

Use _archive for release ZIPs, backups and superseded copies, _references for supporting material, _templates for reusable scripts and _tools for code and dependency lists. Keep machine settings in _config and new model installations in _runtime. Existing root-level runtime.local.txt and voiceLab are still recognised for upgrades.

From a Git clone, save a ZIP of the latest commit in the configured archive folder with the command below. It excludes uncommitted changes, local recordings and models. Back up episode folders separately under the archive folder.

    .\studio.ps1 -Archive

For a personal folder layout, create `Podcast/_config/layout.local.json` with only the keys you want to override, for example `{"publish":"Podcast/Finished"}`. Paths are relative to the repository. Choose separate directories before generating episodes. Changing paths does not move existing data. The commands below use the defaults.

~~~icm-layout
{

  "sources": "Podcast/01_sources",
  "scripts": "Podcast/02_scripts",
  "audio": "Podcast/03_audio",
  "review": "Podcast/04_review",
  "publish": "Podcast/05_publish",
  "archive": "Podcast/_archive",
  "references": "Podcast/_references",
  "templates": "Podcast/_templates"
}
~~~

## 2. Check the computer

Use Windows x64, Python 3.12 with the py launcher and Tkinter, and an NVIDIA GPU supporting CUDA and BF16. The renderer uses cuda:0. Development used an RTX 4070 SUPER. Minimum VRAM and a clean installation have not been independently verified.

    py -3.12 --version

    nvidia-smi

    .\studio.ps1 -ScriptPath .\Podcast\_templates\example.txt -CheckOnly

The last command should report one batch ready. This checks dialogue structure only. It does not load the speech model.

## 3. Choose your workflow

Prepared dialogue gives the most control. A PDF or Markdown document uses the online Codex writer by default. It sends extracted text to OpenAI and uses your signed-in account allowance. For private documents select Offline explicitly. Audio generation and inspection run locally in both modes.

## 4. Create the two Python environments

On the original PC you can reuse the working runtime. Create Podcast/_config/runtime.local.txt with the absolute path of the existing Podcast\_runtime\voiceLab directory on line one. An optional second line points to a local PyMuPDF package directory. Skip recreation when using this configuration.

On another PC, run the following in order. Downloads require internet access. Dependency files are snapshots of the development installation.

    py -3.12 -m venv Podcast\_runtime\voiceLab\env

    py -3.12 -m venv Podcast\_runtime\voiceLab\q

    .\Podcast\_runtime\voiceLab\env\Scripts\python.exe -m pip install -r Podcast\_tools\requirements-env.txt

    .\Podcast\_runtime\voiceLab\q\Scripts\python.exe -m pip install torch==2.6.0+cu124 torchaudio==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124

    .\Podcast\_runtime\voiceLab\q\Scripts\python.exe -m pip install -r Podcast\_tools\requirements-q.txt

## 5. Restore the local model bundle

The repository contains source code only. Copy the following from a compatible, authorised installation into Podcast\_runtime\voiceLab. Do not copy virtual environments between computers.

- vv/vibevoice contains the compatible inference code exposing modular.modeling_vibevoice_inference and processor.vibevoice_processor. vv/demo/voices contains additional reference WAV files.

- vibe contains Microsoft VibeVoice 1.5B weights. processor contains preprocessor_config.json with language_model_pretrained_name set to ./QwenVocab. QwenVocab holds the matching tokenizer.

- studioFrank.wav and studioMaya.wav are the authorised reference clips. ve.safetensors is the speaker encoder. Its SHA-256 must match listen_check.py.

- For offline drafting, restore Qwen2.5-3B-Instruct weights and tokenizer in writer. For online drafting install Codex CLI and run codex login.

Cache Whisper once while online, or restore the complete Systran faster-whisper-base.en cache for your Windows user.

    .\Podcast\_runtime\voiceLab\env\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('base.en',device='cpu',compute_type='int8')"

## 6. Audition the voices

    .\studio.ps1 -ListVoices

    .\studio.ps1 -PreviewVoice All

Open Podcast\05_publish\Voices\Voices.html. Listen to the samples, select two different voices and copy the generated command. References marked bgm can introduce music. For one sample use -PreviewVoice Alice.

## 7. Use a prepared conversation

Save plain UTF-8 text as Podcast/01_sources/script.md. Start each section with a hash and a space. Write at least four complete question–answer pairs per section. Keep each turn on one line. The Frank and Maya labels identify roles even when the audio voices change. Alternate `Frank:` and `Maya:` under unique headings. Try [Podcast/_templates/example.txt](Podcast/_templates/example.txt) with the default voices first.

    .\studio.ps1 -Episode 1 -ScriptPath .\Podcast\_templates\example.txt

For your own script, substitute two available voice names below.

    .\studio.ps1 -ScriptPath ".\Podcast\01_sources\script.md" -Episode 12 -CheckOnly

    .\studio.ps1 -ScriptPath ".\Podcast\01_sources\script.md" -Episode 12 -HostVoice Carter -ExpertVoice Alice

## 8. Or start with a document

Pick one of these alternatives. Replace the sample path with your file. Use a PDF with selectable text. Scans require OCR first. Content inside pictures, equations and complex tables may be missed.

    .\studio.ps1 "D:\Documents\topic.pdf"

    .\studio.ps1 "D:\Documents\topic.md" -Writer Offline

The first command uses online writing. The second keeps drafting local. Use -DraftOnly to review dialogue before audio generation. Open the reported script, edit it and repeat the same command without -DraftOnly. Unchanged input reuses the saved script.

For custom voices on a document, run

    .\studio.ps1 ".\notes.pdf" -HostVoice Carter -ExpertVoice Alice

Use -CheckOnly to test extraction. The same document bytes select the same episode number within each writer mode. Use -Episode to override it.

## 9. Monitor production

The progress window updates during writing, rendering and checks. Estimates cover the current stage. Closing the window leaves processing active. Successful runs close the dashboard automatically. Failures remain visible. Add -NoWindow for terminal-only operation.

## 10. Find the result

Open the episode folder printed in PowerShell. For example, Episode 12 is stored in Podcast\05_publish\Episode12. Generated dialogue is in Podcast\02_scripts. Audio cache and review takes remain in 03_audio and 04_review.

- Play the final MP3. Check both voices, transitions and ending.

- Open the episode HTML and select a line to jump to that turn. Keep the matching MP3 beside the HTML with its original filename.

- Use the timestamped TXT for reading. Open Listen and review.html and INSPECTION.txt to check flagged passages.

## 11. Evaluate quality

The studio checks text alignment, timing, speaker similarity and possible noise. It can retry flagged batches for up to four passes. A completed export can still require listening review. Compare technical claims, names and statistics with the original document. Automated audio inspection cannot detect facts omitted by the writer.

## 12. Resume or troubleshoot

    .\studio.ps1 -Episode 12

This resumes the saved dialogue and voice selection. To preserve a previous mix when changing voices, choose a new episode number and supply the original prepared script again.

- Missing model or encoder — verify Podcast/_config/runtime.local.txt, the two Python environments, the local weights and the Whisper cache.

- Online writer failed — check codex login status, service availability and usage limits. There is no automatic cloud or offline fallback.

- GPU memory error — close other GPU workloads, then resume. Look in run.log and STATUS.txt for the last completed stage.

- Episode occupied — use another number or edit the existing working script deliberately. Back up the entire episode folder before replacing a mix.

## Release boundary

This release includes the command-line studio, progress window and voice gallery. A full desktop production interface is planned for a later version. Keep private documents, credentials, voice samples and generated audio out of Git.

## Architecture and recovery

1. studio.ps1 validates input and invokes studio.py in Podcast\_runtime\voiceLab/env. layout.py creates the local folders.
2. render.py in Podcast\_runtime\voiceLab/q groups complete exchanges around 395 words and renders one GPU batch at a time to Podcast/03_audio/cache as 24 kHz WAV. Speaker 1 is Frank and speaker 2 is Maya.
3. While rendering continues, align.py uses CPU Whisper to compare speech with the script. quality.py flags text, timing and pitch issues.
4. publish.py encodes each candidate. listen_check.py compares speaker embeddings and checks audio defects. studio.py retains the best take in Podcast/04_review and retries flagged batches for up to four total passes.
5. Podcast/05_publish/Episode1 receives MP3, timed HTML, text, inspection results, listening review and logs. Keep HTML and MP3 together. Review flagged passages manually before distribution. Checks can miss errors.

Monitor PowerShell or STATUS.txt and run.log in the episode directory. Cache keys depend on dialogue and a voice preset tag. Use fresh audio and review folders after changing references or models. Store backups outside Git.

## Git boundary

The allowlist includes the launcher, tools, dependency snapshots, README and example. It excludes inputs, local runtime, output and review data. Inspect git status --short --untracked-files=all before committing. Check rights to dependencies, weights and voices before redistribution. No licence is assigned by this export.
