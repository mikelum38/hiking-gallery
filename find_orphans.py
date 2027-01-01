"""
Audit des images Cloudinary orphelines :
- liste tous les assets via l'API Admin
- collecte tous les public_id references dans les *.json, *.py et *.html
- affiche les assets Cloudinary non references nulle part

Usage :
  python find_orphans.py            # rapport seul
  python find_orphans.py --delete   # supprime les orphelins (irreversible)
"""

import argparse
import glob
import os
import re
import sys

import cloudinary
import cloudinary.api
import cloudinary.uploader
from dotenv import load_dotenv

load_dotenv()
cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET'),
)

URL_RE = re.compile(r'https://res\.cloudinary\.com/[^\s"\'<>\\)]+')
# References par public_id nu dans le code : CloudinaryImage("x"), cloudinary_url("x"...), etc.
BARE_ID_RE = re.compile(r'(?:CloudinaryImage|cloudinary_url|cloudinary_url|build_url)\(\s*["\']([^"\']+)["\']')
# Patterns f-string generes : mountain{i} -> mountain1..mountain10
FSTRING_RE = re.compile(r'([a-zA-Z_]+)\{i\}')


def public_id_from_url(url):
    """Extrait le public_id depuis une URL Cloudinary (avec ou sans transformations)."""
    if '/upload/' not in url:
        return None
    parts = [p for p in url.split('/upload/', 1)[1].split('?')[0].split('/') if p]
    cleaned = [p for p in parts
               if not re.match(r'^v\d+$', p) and ',' not in p and '=' not in p]
    if not cleaned:
        return None
    pid = '/'.join(cleaned)
    return re.sub(r'\.[a-zA-Z0-9]+$', '', pid)


def collect_referenced_ids():
    """Tous les public_id references dans les fichiers du projet."""
    ids = set()
    for pattern in ('*.json', '*.py', '*.html'):
        for path in glob.glob(pattern) + glob.glob('templates/*.html'):
            try:
                content = open(path, encoding='utf-8', errors='ignore').read()
            except OSError:
                continue
            for m in URL_RE.finditer(content):
                pid = public_id_from_url(m.group(0))
                if pid:
                    ids.add(pid)
            # public_id nus dans le code (CloudinaryImage, cloudinary_url...)
            for m in BARE_ID_RE.finditer(content):
                ids.add(m.group(1))
            # f-strings du type mountain{i} -> mountain1..10
            for m in FSTRING_RE.finditer(content):
                for i in range(1, 11):
                    ids.add(f"{m.group(1)}{i}")
    return ids


def list_all_images():
    resources = []
    cursor = None
    while True:
        kwargs = dict(resource_type='image', type='upload', max_results=500)
        if cursor:
            kwargs['next_cursor'] = cursor
        resp = cloudinary.api.resources(**kwargs)
        resources.extend(resp.get('resources', []))
        cursor = resp.get('next_cursor')
        if not cursor:
            break
    return resources


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--delete', action='store_true', help='supprime les orphelins')
    args = parser.parse_args()

    print("Collecte des URLs referencees...")
    referenced = collect_referenced_ids()
    print(f"  {len(referenced)} public_id references")

    print("Liste des assets Cloudinary...")
    assets = list_all_images()
    print(f"  {len(assets)} assets")

    orphans = [a for a in assets if a['public_id'] not in referenced]
    total = sum(a.get('bytes', 0) for a in orphans)
    print(f"\n{len(orphans)} orphelins (~{total/1e6:.0f} Mo)")

    with open('orphans.txt', 'w', encoding='utf-8') as f:
        for a in sorted(orphans, key=lambda x: -x.get('bytes', 0)):
            f.write(f"{a['public_id']}\t{a.get('bytes',0)//1024} Ko\t{a.get('secure_url','')}\n")
    print("Detail dans orphans.txt")

    if args.delete:
        ok = fail = 0
        for a in orphans:
            try:
                cloudinary.uploader.destroy(a['public_id'], resource_type='image', invalidate=True)
                ok += 1
            except Exception as e:
                fail += 1
                print(f"  ECHEC {a['public_id']}: {e}")
        print(f"Supprimes : {ok}, echecs : {fail}")


if __name__ == '__main__':
    main()
