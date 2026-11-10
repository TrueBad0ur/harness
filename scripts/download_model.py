"""Download a supported pinned GGUF model without extra packages."""
import argparse
import hashlib
import urllib.request
from pathlib import Path

MODELS = {
    '9b': ('unsloth/Qwen3.5-9B-GGUF', '9f870da1e1c96da710c13926d36c6946bb7ebb38',
           'Qwen3.5-9B-Q4_K_M.gguf', '03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8'),
    'ornith-9b': ('ornith-ai/Ornith-1.0-9B-GGUF', '3296bc7a404871a72ac3f1903f561459c09b5c17',
                  'ornith-1.0-9b-Q4_K_M.gguf', '5720d1f671b4996481274fffe01868c3c36e87c135cc8538471cc7bd6087b106'),
    '2b': ('unsloth/Qwen3.5-2B-GGUF', 'f6d5376be1edb4d416d56da11e5397a961aca8ae',
           'Qwen3.5-2B-Q4_K_M.gguf', 'aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223'),
    '0.8b': ('unsloth/Qwen3.5-0.8B-GGUF', '6ab461498e2023f6e3c1baea90a8f0fe38ab64d0',
             'Qwen3.5-0.8B-Q4_K_M.gguf', 'bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517'),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('model', nargs='?', choices=MODELS, default='9b')
    parser.add_argument('--list', action='store_true', help='list supported models and exit')
    args = parser.parse_args()
    if args.list:
        for name, (_, _, filename, _) in MODELS.items():
            print(f'{name}\t{filename}')
        return

    repo, revision, filename, expected = MODELS[args.model]
    root = Path(__file__).resolve().parent.parent
    target = root / 'models' / filename
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        temporary = target.with_suffix('.partial')
        print(f'Downloading {filename}', flush=True)
        urllib.request.urlretrieve(
            f'https://huggingface.co/{repo}/resolve/{revision}/{filename}', temporary)
        with temporary.open('rb') as source:
            actual = hashlib.file_digest(source, 'sha256').hexdigest()
        if actual != expected:
            temporary.unlink(missing_ok=True)
            raise SystemExit(f'SHA256 mismatch: {temporary}; partial download removed, retry')
        temporary.replace(target)
    with target.open('rb') as source:
        actual = hashlib.file_digest(source, 'sha256').hexdigest()
    if actual != expected:
        raise SystemExit(f'SHA256 mismatch: {target}; remove it and retry')
    print(f'{actual}  {target}', flush=True)


if __name__ == '__main__':
    main()
