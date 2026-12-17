# Podcast - offline

[Windows work instructions (Word)](Work-Instructions.docx) · v0.1.0

Turn a text PDF or Markdown document into a two-speaker podcast on Windows. The default online writer sends extracted document text to OpenAI through Codex CLI using your signed-in account. This uses online usage allowance. Only use documents you can share. Install the CLI and run codex login first. Rendering, alignment and inspection remain local.

Use -Writer Offline to keep documents local with Qwen. There is no automatic fallback. Online and offline runs use different episode IDs and caches. Repeating an unchanged document reuses its draft. Use -DraftOnly to review before rendering. Prepared scripts and -CheckOnly bypass online writing. Frank asks questions and Maya explains. VibeVoice renders the dialogue, Whisper aligns it and the inspector selects takes. No runtime, reference voices or private files are distributed.

## One-command workflow

After local setup, run either command from this directory in PowerShell.

    .\studio.ps1 "D:\Documents\topic.pdf"
    .\studio.ps1 ".\topic.md"

The command opens a progress window and prints the output folder. The dashboard reads progress.json every two seconds and closes on successful export or draft completion. Failures stay visible. Closing the window leaves production running. The pass estimate uses completed work. Clip estimates depend on progress reported by the model. Review the final listening report even if the export succeeds.

The same document bytes select the same episode number. Repeat the command to resume. Use -Episode 12 to choose a number. Existing scripts are preserved. Use -CheckOnly to test extraction, -DraftOnly to stop after dialogue generation or -NoWindow for console only. Use -ScriptPath for a prepared conversation.

Documents need selectable text. Scans require OCR first. Picture contents, complex equations, columns and tables may be missed or extracted out of order. Either writer can omit or invent facts. Review the draft when accuracy matters. Audio checks compare speech to the dialogue, not the dialogue to the document.

## Additional offline assets

Install PyMuPDF in voiceLab/env and, only for offline writing, place Qwen2.5-3B-Instruct weights and tokenizer in voiceLab/writer. The writer releases GPU memory before synthesis. A local runtime.local.txt may instead point to an existing voiceLab directory on its first line and an optional PDF package directory on the second. Git ignores this machine-specific file. Initial model and dependency downloads require provisioning before offline use.

## Try the script checker

Install Python 3.12 with the Windows launcher. From the repository root run

    .\studio.ps1 -ScriptPath .\example.txt -CheckOnly

Use a unique # heading for each section, then alternate Frank and Maya lines. Keep each turn on one line. Include at least four question and answer pairs per section. The example uses bread making.

## Local setup for synthesis

Use Windows x64, CUDA-capable NVIDIA hardware supporting BF16 and a compatible driver. The renderer selects cuda:0. Package files are snapshots from the development machine. A clean installation is unverified.

    py -3.12 -m venv voiceLab\env
    py -3.12 -m venv voiceLab\q
    .\voiceLab\env\Scripts\python.exe -m pip install -r requirements-env.txt
    .\voiceLab\q\Scripts\python.exe -m pip install torch==2.6.0+cu124 torchaudio==2.6.0+cu124 --index-url https://download.pytorch.org/whl/cu124
    .\voiceLab\q\Scripts\python.exe -m pip install -r requirements-q.txt

Restore these assets locally from an authorised installation. The existing voiceLab directory beside the original project contains the development runtime. Recreate virtual environments when relocating. Keep the following paths under voiceLab in this checkout.

- vv/vibevoice contains the compatible inference package exposing modular.modeling_vibevoice_inference and processor.vibevoice_processor.
- vibe contains Microsoft VibeVoice 1.5B weights and configuration.
- processor/preprocessor_config.json uses ./QwenVocab for language_model_pretrained_name. QwenVocab contains the local tokenizer.
- studioFrank.wav and studioMaya.wav are authorised clean reference recordings. The exact voice pair depends on these files.
- ve.safetensors contains the speaker encoder with the checksum specified in listen_check.py.
- Cache Systran/faster-whisper-base.en in the user Hugging Face cache before going offline.

## Produce an episode

    .\studio.ps1 -Episode 1 -ScriptPath .\example.txt

Resume with .\studio.ps1 -Episode 1. Use a new number for another script. Edit the working script under Podcast/02_scripts for revisions.

## Architecture and recovery

1. studio.ps1 validates input and invokes studio.py in voiceLab/env. layout.py creates the local folders.
2. render.py in voiceLab/q groups complete exchanges around 395 words and renders one GPU batch at a time to Podcast/03_audio/cache as 24 kHz WAV. Speaker 1 is Frank and speaker 2 is Maya.
3. While rendering continues, align.py uses CPU Whisper to compare speech with the script. quality.py flags text, timing and pitch issues.
4. publish.py encodes each candidate. listen_check.py compares speaker embeddings and checks audio defects. studio.py retains the best take in Podcast/04_review and retries flagged batches for up to four total passes.
5. Podcast/05_publish/Episode1 receives MP3, timed HTML, text, inspection results, listening review and logs. Keep HTML and MP3 together. Review flagged passages manually before distribution. Checks can miss errors.

Monitor PowerShell or STATUS.txt and run.log in the episode directory. There is no separate GUI. Cache keys depend on dialogue and a voice preset tag. Use fresh audio and review folders after changing references or models. Store backups outside Git.

## Git boundary

The allowlist includes the launcher, tools, dependency snapshots, README and example. It excludes inputs, local runtime, output and review data. Inspect git status --short --untracked-files=all before committing. Check rights to dependencies, weights and voices before redistribution. No licence is assigned by this export.



## Voice selection

    .\studio.ps1 -ListVoices
    .\studio.ps1 -PreviewVoice All
    .\studio.ps1 -PreviewVoice Alice
    .\studio.ps1 -ScriptPath ".\script.md" -Episode 12 -HostVoice Carter -ExpertVoice Alice
    .\studio.ps1 ".\notes.pdf" -HostVoice Carter -ExpertVoice Alice

Open Podcast/05_publish/Voices/Voices.html to listen and choose. The selector generates a command. Voice references come from voiceLab/vv/demo/voices and the two local studio references. Files marked bgm can introduce background music. Preview audio and selections stay local. The script always uses Frank: for host and Maya: for expert, regardless of playback voices. Keep each complete turn on one line. Each section starts with # and a space followed by its title, then at least four question and answer pairs. Use a fresh episode number to keep a previous mix. Resuming without voice options restores the episode selection.

