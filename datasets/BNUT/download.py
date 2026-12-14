"""Retrieve the original project archives and verify their publisher digests."""
from pathlib import Path
import json, hashlib
import requests
base=Path(__file__).resolve().parent
endpoint='https://data.mendeley.com/public-api/datasets/m4sbt8hbvk/files?folder_id=root&version=3'
req=requests.get(endpoint,headers={'Accept':'application/vnd.mendeley-public-dataset.1+json'})
for f in req.json():
    meta=f['content_details']
    dst=base/Path(f['filename']).name
    data=dst.read_bytes() if dst.exists() else requests.get(meta['download_url'],timeout=90).content
    if hashlib.sha256(data).hexdigest()!=meta['sha256_hash']:
        raise RuntimeError('Checksum mismatch')
    dst.write_bytes(data)
    print(dst,len(data))

