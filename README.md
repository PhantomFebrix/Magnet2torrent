# Magnet2Torrent

Magnet linklerini .torrent dosyalarına çevirir.

## Kurulum

```bash
/opt/homebrew/bin/python3.13 -m venv venv
source venv/bin/activate
pip install libtorrent
```

## Kullanım

```bash
source venv/bin/activate
python Magnet2torrent.py "magnet:?xt=urn:btih:..."
```

Torrent dosyası Desktop klasörüne kaydedilir.

## Gereksinimler

- Python 3.13
- libtorrent
