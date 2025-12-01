import os
import sys
import time

try:
    import libtorrent as lt
    print(f"✅ Libtorrent {lt.version} başarıyla yüklendi")
except ModuleNotFoundError:
    print(
        "❌ Bu script için 'libtorrent' Python paketinin kurulu olması gerekiyor.\n"
        "Kurulum: pip install libtorrent\n"
        "Not: Python 3.13 virtual environment kullanın"
    )
    sys.exit(1)


def configure_session() -> lt.session:
    ses = lt.session()
    settings = lt.default_settings()
    settings["enable_dht"] = True
    settings["enable_lsd"] = True
    settings["enable_upnp"] = True
    settings["enable_natpmp"] = True
    settings["alert_mask"] = (
        lt.alert.category_t.status_notification
        | lt.alert.category_t.error_notification
        | lt.alert.category_t.tracker_notification
    )
    ses.apply_settings(settings)
    ses.listen_on(6881, 6891)
    for host, port in (
        ("router.bittorrent.com", 6881),
        ("dht.transmissionbt.com", 6881),
        ("router.utorrent.com", 6881),
    ):
        ses.add_dht_router(host, port)
    ses.start_dht()
    return ses


def magnet_to_torrent(magnet_link: str, save_path: str = ".", timeout: int = 300):
    ses = configure_session()

    params = lt.parse_magnet_uri(magnet_link)
    params.save_path = save_path
    storage_sparse = getattr(lt.storage_mode_t, "storage_mode_sparse", lt.storage_mode_t(2))
    params.storage_mode = storage_sparse
    if hasattr(params, "flags") and hasattr(lt, "torrent_flags") and hasattr(lt.torrent_flags, "auto_managed"):
        params.flags |= lt.torrent_flags.auto_managed

    handle = ses.add_torrent(params)
    print("⏳ Metadata indiriliyor... (ağ bağlantısına göre birkaç dakika sürebilir)")

    start = time.time()
    metadata_received = False
    while True:
        status = handle.status()
        if status.has_metadata:
            metadata_received = True
            break
        if time.time() - start > timeout:
            raise TimeoutError("Metadata alınamadı: zaman aşımı. Lütfen ağ bağlantınızı kontrol edin.")

        ses.wait_for_alert(1000)
        for alert in ses.pop_alerts():
            category = alert.category()
            message = alert.message()
            if category & lt.alert.category_t.error_notification:
                print(f"⚠️  Hata: {message}")
            elif category & lt.alert.category_t.tracker_notification:
                print(f"ℹ️  Tracker: {message}")
            elif category & lt.alert.category_t.status_notification:
                print(f"ℹ️  Durum: {message}")
        print("… metadata bekleniyor", end="\r")

    if not metadata_received:
        raise RuntimeError("Metadata alınamadı.")

    torinfo = handle.torrent_file()
    torrent_path = os.path.join(save_path, f"{torinfo.name()}.torrent")

    creator = lt.create_torrent(torinfo)
    with open(torrent_path, "wb") as f:
        f.write(lt.bencode(creator.generate()))

    print(f"\n✅ Torrent dosyası oluşturuldu: {torrent_path}")
    ses.remove_torrent(handle)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python Magnet2torrent.py <magnet_link>")
        sys.exit(1)

    magnet_link = sys.argv[1]
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    try:
        magnet_to_torrent(magnet_link, desktop)
    except TimeoutError as err:
        print(f"❌ {err}")
        sys.exit(2)
