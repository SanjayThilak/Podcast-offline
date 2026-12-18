# Podcast - offline

Generate a Frank and Maya podcast with an MP3, clickable transcript and listening report on Windows. The installer uses a local example. **For private documents, include `-Writer Offline`.** Without that flag, document writing sends extracted text to OpenAI using your signed-in Codex CLI account. Prepared conversations bypass the writer. Rendering and inspection run locally.

## 1. Install and test

Use Windows x64, PowerShell, Git for Windows, Windows curl and tar, and an NVIDIA GPU with native BF16 support and drivers compatible with PyTorch 2.6 CUDA 12.4. The studio selects GPU 0. Allow 26 GiB of free space, plus space for episodes. The model manifest alone totals 11.76 GB of downloads. We used an RTX 4070 SUPER with 12 GB VRAM. Minimum VRAM is unverified. Use a short local path to avoid Windows path limits.

Open PowerShell and run

    git clone https://github.com/SanjayThilak/Podcast-offline.git
    Set-Location .\Podcast-offline
    .\install.ps1

Alternatively, extract the [source ZIP](https://github.com/SanjayThilak/Podcast-offline/archive/refs/heads/main.zip), open PowerShell beside `install.ps1` and run the last command. Git is still needed for VibeVoice. If local scripts are blocked, review the scripts and follow your organisation's PowerShell policy.

The installer checks hardware, creates the ICM workspace, downloads models and installs both Python environments. It then renders the bread-making example as **Episode 130013** with the regular quality checks. Wait for the final path in PowerShell, then open the MP3 and HTML in `Podcast/05_publish/Episode130013`. An export marked **REVIEW REQUIRED** means rendering worked but the audio still needs listening checks. Open **Listen and review.html** beside the MP3 for flagged timestamps. No API key or online writing is required for this test.

- `.\install.ps1 -SkipSample` installs and verifies the runtime without rendering.
- `.\install.ps1 -PrivatePython` selects a project-local Python 3.12 instead of the Windows launcher on initial setup. The installer also downloads it automatically if a compatible Python 3.12 with Tkinter is unavailable.
- If interrupted, repeat the same command in the same folder. Model files are checked against the manifest and partial downloads can resume. Package downloads may restart. A failed checksum or missing dependency stops the install. Keep this folder in place because virtual environments contain absolute paths.
- Already using a custom runtime? Install in a separate clone. The installer refuses an external runtime override. Existing studio commands continue to support `Podcast/_config/runtime.local.txt` with an absolute voiceLab path on line one and an optional PyMuPDF directory on line two.

## 2. Make your first podcast

Place a text PDF or Markdown file in `Podcast/01_sources`. Choose one command and substitute your filename.

    .\studio.ps1 ".\Podcast\01_sources\topic.pdf" -Writer Offline
    .\studio.ps1 ".\Podcast\01_sources\notes.md" -Writer Offline

To review a draft before rendering, append `-DraftOnly`. Edit the reported script and repeat the original command. The studio reuses drafts for unchanged input. Online and offline runs have separate episode IDs. There is no automatic writer fallback. Both writers can add unsupported claims, especially when brief notes are expanded into four questions. Check each answer against the source before rendering.

For the optional online writer, install Codex CLI separately, run `codex login` and omit `-Writer Offline`. Online use draws on your account allowance. Only submit material you can share.

## 3. What the installer downloads

Everything used for local inference lives under `Podcast/_runtime/voiceLab`. Python, when provided privately, lives under `Podcast/_runtime/python`. The installer leaves system Python packages and graphics drivers alone.

| Component | Purpose |
| --- | --- |
| [VibeVoice community code and demo references](https://github.com/vibevoice-community/VibeVoice/tree/7ee64ab809760e08344ef7eca3ce056553152198) and [Microsoft VibeVoice 1.5B](https://huggingface.co/microsoft/VibeVoice-1.5B) | GPU voice generation |
| [Qwen tokenizer](https://huggingface.co/Qwen/Qwen2.5-1.5B) and [Qwen 3B Instruct](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) | Tokenisation and local writing |
| [Whisper base.en](https://huggingface.co/Systran/faster-whisper-base.en) and [Chatterbox voice encoder](https://huggingface.co/ResembleAI/chatterbox) | CPU alignment and speaker checks |
| [Python standalone](https://github.com/astral-sh/python-build-standalone), PyPI and PyTorch wheels | Python runtime and dependencies |

See [models.json](Podcast/_tools/models.json) for exact model revisions, sizes and checksums. Third-party terms apply. Only use voices you have permission to use. The upstream Frank and Maya demo WAVs may sound different from processed references. To use your own authorised versions, place `studioFrank.wav` and `studioMaya.wav` under `Podcast/_runtime/voiceLab` before rendering. Keep independent backups of custom audio, sources, scripts, settings and finished episodes. Git cannot recover them.

## ICM workspace

After installation, run this to create the folders and print their paths. Every studio command also checks the layout and restores missing directories. Git and ZIP downloads omit empty directories.

    .\studio.ps1 -SetupLayout

Keep only README.md, install.ps1, studio.ps1 and Git metadata at the repository root. Store project files under Podcast. Put original documents in 01_sources or pass an external path to read them in place. The studio saves dialogue in 02_scripts, working audio and locks in 03_audio, inspection takes in 04_review and finished episodes, progress and logs in 05_publish.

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

## 4. Audition the voices

    .\studio.ps1 -ListVoices

    .\studio.ps1 -PreviewVoice All

Open Podcast\05_publish\Voices\Voices.html. Listen to the samples, select two different voices and copy the generated command. References marked bgm can introduce music. For one sample use -PreviewVoice Alice.

## 5. Use a prepared conversation

Save plain UTF-8 text as Podcast/01_sources/script.md. Start each section with a hash and a space. Write at least four complete question–answer pairs per section. Keep each turn on one line. The Frank and Maya labels identify roles even when the audio voices change. Alternate `Frank:` and `Maya:` under unique headings. Try [Podcast/_templates/example.txt](Podcast/_templates/example.txt) with the default voices first.

    .\studio.ps1 -Episode 1 -ScriptPath .\Podcast\_templates\example.txt

For your own script, substitute two available voice names below.

    .\studio.ps1 -ScriptPath ".\Podcast\01_sources\script.md" -Episode 12 -CheckOnly

    .\studio.ps1 -ScriptPath ".\Podcast\01_sources\script.md" -Episode 12 -HostVoice Carter -ExpertVoice Alice

## 6. Check a source document

Use a PDF with selectable text. Scans require OCR first. Content inside pictures, equations and complex tables may be missed.

For custom voices on a document, run

    .\studio.ps1 ".\Podcast\01_sources\notes.pdf" -Writer Offline -HostVoice Carter -ExpertVoice Alice

Use -CheckOnly to test extraction. The same document bytes select the same episode number within each writer mode. Use -Episode to override it.

## 7. Monitor production

The progress window updates during writing, rendering and checks. Estimates cover the current stage. Closing the window leaves processing active. Successful runs close the dashboard automatically. Failures remain visible. A retry in the same episode folder reuses the existing window. Run `py -3.12 Podcast/_tools/test_dashboard.py` to test duplicate prevention and automatic closing with hidden windows. Add -NoWindow for terminal-only operation.

## 8. Find the result

Open the episode folder printed in PowerShell. For example, Episode 12 is stored in Podcast\05_publish\Episode12. Generated dialogue is in Podcast\02_scripts. Audio cache and review takes remain in 03_audio and 04_review.

- Play the final MP3. Check both voices, transitions and ending.

- Open the episode HTML and select a line to jump to that turn. Keep the matching MP3 beside the HTML with its original filename.

- Use the timestamped TXT for reading. Open Listen and review.html and INSPECTION.txt to check flagged passages.

## 9. Evaluate quality

The studio checks text alignment, timing, speaker similarity and possible noise. It can retry flagged batches for up to four passes. A completed export can still require listening review. Compare technical claims, names and statistics with the original document. Automated audio inspection cannot detect facts omitted by the writer.

## 10. Resume or troubleshoot

    .\studio.ps1 -Episode 12

This resumes the saved dialogue and voice selection. To preserve a previous mix when changing voices, choose a new episode number and supply the original prepared script again.

- Missing model or encoder — verify Podcast/_config/runtime.local.txt, the two Python environments, the local weights and the whisper folder.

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

The allowlist includes the launchers, model manifest, tools, dependency snapshots, README and example. It excludes inputs, local runtime, output and review data. Inspect git status --short --untracked-files=all before committing. Check rights to dependencies, weights and voices before redistribution. No licence is assigned by this export.
