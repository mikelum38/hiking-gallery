"""
Re-compresse toutes les images deja sur Cloudinary :
- liste les assets via l'API Admin (public_id officiel)
- retellecharge chaque image, la compresse (max 2048px, JPEG q80)
- re-upload a l'identique (meme public_id, overwrite + invalidate)
  -> les URLs stockees dans les JSON restent valides

Usage :
  python compress_cloudinary.py --dry-run          # simule sans rien changer
  python compress_cloudinary.py --limit 20         # teste sur 20 images
  python compress_cloudinary.py                    # lance tout (reprenable)
"""

import argparse
import io
import os
import sys
import time

import cloudinary
import cloudinary.api
import cloudinary.uploader
import requests
from dotenv import load_dotenv

load_dotenv()
cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET'),
)

DONE_FILE = 'compress_done.txt'


def list_all_images():
    """Retourne tous les assets image (type upload) via pagination curseur."""
    resources = []
    cursor = None
    while True:
        kwargs = dict(resource_type='image', type='upload', max_results=500)
        if cursor:
            kwargs['next_cursor'] = cursor
        resp = cloudinary.api.resources(**kwargs)
        resources.extend(resp.get('resources', []))
        cursor = resp.get('next_cursor')
        print(f"  {len(resources)} assets listes...", flush=True)
        if not cursor:
            break
    return resources


def compress_image(file, max_side=2048, quality=80):
    """Identique a app.compress_image : JPEG q80, max 2048px."""
    from PIL import Image
    file.seek(0)
    img = Image.open(file)
    img.load()
    if img.mode in ('RGBA', 'LA', 'P'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
        img = background
    else:
        img = img.convert('RGB')
    w, h = img.size
    if max(w, h) > max_side:
        ratio = max_side / max(w, h)
        img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    buf.seek(0)
    return buf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--delay', type=float, default=0.3, help='pause entre uploads (s)')
    args = parser.parse_args()

    done = set()
    if os.path.exists(DONE_FILE):
        done = set(open(DONE_FILE, encoding='utf-8').read().split())

    print("Liste des assets Cloudinary...")
    assets = list_all_images()
    todo = [a for a in assets if a['public_id'] not in done]
    if args.limit:
        todo = todo[:args.limit]
    total_bytes = sum(a.get('bytes', 0) for a in todo)
    print(f"{len(assets)} assets au total, {len(todo)} a traiter "
          f"(~{total_bytes / 1e9:.1f} Go), {len(done)} deja faits")

    if args.dry_run:
        for a in todo[:10]:
            print(f"  [dry] {a['public_id']} ({a.get('bytes', 0)//1024} Ko)")
        print("dry-run termine, rien modifie")
        return

    ok = fail = 0
    gained = 0
    for i, asset in enumerate(todo, 1):
        pid = asset['public_id']
        url = asset.get('secure_url')
        old_size = asset.get('bytes', 0)
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            buf = io.BytesIO(r.content)
            buf.name = pid.rsplit('/', 1)[-1] + '.jpg'
            buf.content_type = 'image/jpeg'
            compressed = compress_image(buf)
            new_size = len(compressed.getvalue())
            if new_size < old_size * 0.98:  # ne ré-uploader que si gain > 2%
                compressed.seek(0)
                cloudinary.uploader.upload(
                    compressed,
                    public_id=pid,
                    overwrite=True,
                    invalidate=True,
                    resource_type='image',
                )
                gained += old_size - new_size
            with open(DONE_FILE, 'a', encoding='utf-8') as f:
                f.write(pid + '\n')
            ok += 1
            print(f"[{i}/{len(todo)}] {pid}: {old_size//1024} -> {new_size//1024} Ko", flush=True)
        except Exception as e:
            fail += 1
            print(f"[{i}/{len(todo)}] ECHEC {pid}: {e}", flush=True)
        time.sleep(args.delay)

    print(f"Termine : {ok} OK, {fail} echecs, ~{gained/1e9:.2f} Go gagnes")


if __name__ == '__main__':
    main()
