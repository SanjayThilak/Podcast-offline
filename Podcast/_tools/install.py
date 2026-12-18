"""Provision a project-local Windows studio. Never use a configured external LAB."""
import concurrent.futures as cf
import hashlib
import json
import msvcrt
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

from layout import ROOT

tools = Path(__file__).parent.resolve()
lab = ROOT / 'Podcast/_runtime/voiceLab'
rev = '7ee64ab809760e08344ef7eca3ce056553152198'
manifest = json.loads((tools / 'models.json').read_text())


def run(*args, **kwargs):
    sp.run(args, check=True, **kwargs)


def valid(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        return False
    h = hashlib.sha256() if len(digest) == 64 else hashlib.sha1(f'blob {size}\0'.encode())
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 << 20), b''):
            h.update(chunk)
    return h.hexdigest() == digest


def fetch(entry):
    name, url, size, digest = entry
    dest = lab / name
    if valid(dest, size, digest):
        return
    if dest.exists():
        raise ValueError(f'Unexpected file at {dest}. Back it up and move it aside before retrying.')
    dest.parent.mkdir(exist_ok=True, parents=True)
    tmp = dest.with_suffix(dest.suffix + '.part')
    for attempt in range(3):
        if tmp.exists() and tmp.stat().st_size >= size:
            if valid(tmp, size, digest):
                break
            tmp.unlink()
        print('Downloading', name, flush=True)
        result = sp.run(['curl.exe', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
                         '--connect-timeout', '30', '--speed-limit', '1024', '--speed-time', '90',
                         '-C', '-', '-o', tmp, url])
        if result.returncode == 33:
            tmp.unlink(missing_ok=True)
        if valid(tmp, size, digest):
            break
        time.sleep(2 ** attempt)
    else:
        raise RuntimeError(f'Download incomplete or checksum failed: {name}')
    tmp.replace(dest)


def assets():
    vv = lab / 'vv'
    if not vv.exists():
        run('git', 'init', '-q', vv)
    if not (vv / '.git').is_dir():
        raise ValueError('Unexpected VibeVoice folder')
    if not (vv / 'vibevoice').exists():
        run('git', '-C', vv, 'fetch', '--depth=1', 'https://github.com/vibevoice-community/VibeVoice.git', rev)
        run('git', '-C', vv, 'checkout', '--detach', rev)
    if sp.check_output(['git', '-C', vv, 'rev-parse', 'HEAD'], text=True).strip() != rev:
        raise ValueError('Unexpected VibeVoice revision')
    run('git', '-C', vv, 'diff', '--exit-code', '--quiet', 'HEAD')
    with cf.ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, manifest))
    processor = lab / 'processor'
    processor.mkdir(exist_ok=True)
    spec = json.loads((lab / 'vibe/preprocessor_config.json').read_text())
    spec['language_model_pretrained_name'] = './QwenVocab'
    (processor / 'preprocessor_config.json').write_text(json.dumps(spec))


def packages():
    for name in ('env', 'q'):
        folder = lab / name
        exe = folder / 'Scripts/python.exe'
        if not (folder / 'Scripts/pip.exe').exists():
            run(sys.executable, '-m', 'venv', folder)
        pip = [exe, '-m', 'pip', '--isolated', '--disable-pip-version-check']
        install = [*pip, 'install', '--no-cache-dir', '--only-binary=:all:']
        if name == 'q':
            run(*install, 'torch==2.6.0+cu124', 'torchaudio==2.6.0+cu124',
                '--index-url', 'https://download.pytorch.org/whl/cu124')
        run(*install, '-r', tools / f'requirements-{name}.txt')
        run(*pip, 'check')


def main():
    if sys.version_info[:2] != (3, 12) or sys.maxsize < 2**32 or sys.platform != 'win32':
        raise SystemExit('Use Windows x64 with Python 3.12 x64.')
    import tkinter
    for cmd in ('git', 'curl.exe', 'nvidia-smi'):
        if not shutil.which(cmd):
            raise SystemExit(f'Missing prerequisite: {cmd}')
    info = sp.check_output(['nvidia-smi', '-i', '0', '--query-gpu=name,compute_cap,memory.total',
                            '--format=csv,noheader,nounits'], text=True).strip()
    print('GPU:', info)
    if float(info.split(',')[-2]) < 8:
        raise SystemExit('GPU 0 needs native BF16 support.')
    if any(p.exists() for p in (ROOT / 'runtime.local.txt', ROOT / 'Podcast/_config/runtime.local.txt', ROOT / 'voiceLab')):
        raise SystemExit('Existing external runtime detected. Install in a new clone.')
    if lab.is_symlink() or lab.is_junction():
        raise SystemExit('Use a regular local runtime directory.')
    lab.mkdir(parents=True, exist_ok=True)
    guard = (lab / 'setup.lock').open('a+b')
    guard.seek(0)
    try:
        msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        raise SystemExit('Another installer is using this workspace.')
    total = sum(entry[2] for entry in manifest)
    remaining = sum(size for name, _, size, _ in manifest if not (lab / name).exists())
    if shutil.disk_usage(lab).free < remaining + (3 if (lab / 'q/Lib/site-packages/torch').exists() else 14)*1024**3:
        raise SystemExit('Insufficient disk space. Allow 26 GiB for a fresh installation.')
    with cf.ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(fn) for fn in (assets, packages)]
        while not all(job.done() for job in jobs):
            done = 0
            for name, _, size, _ in manifest:
                for candidate in (lab / name, lab / (name + '.part')):
                    try:
                        done += min(size, candidate.stat().st_size)
                        break
                    except FileNotFoundError:
                        continue
            print(f'Model data: {done/total:.0%} ({done/1e9:.2f} / {total/1e9:.2f} GB)', flush=True)
            cf.wait(jobs, timeout=5)
        for job in jobs:
            job.result()
    run(lab / 'q/Scripts/python.exe', '-c',
        'import torch; assert torch.cuda.is_available() and torch.cuda.is_bf16_supported(); '
        'print(torch.cuda.get_device_name(0))')
    run(lab / 'env/Scripts/python.exe', '-c',
        "import pymupdf, soundfile, imageio_ffmpeg, tkinter; from faster_whisper import WhisperModel; "
        "WhisperModel('whisper',device='cpu',compute_type='int8',local_files_only=True)", cwd=lab)
    run(lab / 'q/Scripts/python.exe', '-c',
        "import sys; sys.path.insert(0,'vv'); import scipy.signal, soundfile; "
        "from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference; "
        "from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor; "
        "VibeVoiceProcessor.from_pretrained('processor'); "
        "from transformers import AutoTokenizer; AutoTokenizer.from_pretrained('writer',local_files_only=True)", cwd=lab)
    for name in ('en-Frank_man.wav', 'en-Maya_woman.wav'):
        if not (lab / 'vv/demo/voices' / name).is_file():
            raise SystemExit(f'Missing voice: {name}')
    print('Runtime ready.')


if __name__ == '__main__':
    main()
