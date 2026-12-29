#!/usr/bin/env python3
"""fatwaa.net fetvalarını indirir ve dil başına bir JSONL dosyasına yazar.

Yalnızca Python standart kütüphanesini kullanır (3.8+).

    python3 scripts/fatwaa_indir.py --say              # sadece sayıları göster
    python3 scripts/fatwaa_indir.py --dil tr --en-cok 5  # deneme
    python3 scripts/fatwaa_indir.py --dil ar,tr        # seçili diller
    python3 scripts/fatwaa_indir.py                    # bütün diller

Her fetva iner inmez diske işlenir. Elektrik kesilir veya betik durdurulursa
aynı komut kaldığı yerden devam eder; internet kesilirse betik gelmesini bekler.
Bilgisayar açılıp oturum başlayınca kendiliğinden devam etmesi için komuta
--acilista-baslat ekleyin (indirme bitince ya da --acilista-baslatma ile kalkar).

Site haritasında (XML) yalnızca adresler var, metinler yok. Bu yüzden her fetvanın
sayfası ayrı ayrı çekilir; hız --hiz ile ayarlanır.

Not: Site içeriğinin hakları saklıdır ve robots.txt "ai-train=no" bildirir.
İndirilen metinleri yeniden yayımlamak veya model eğitiminde kullanmak için
site sahibinden izin alın.
"""

import argparse
import collections
import concurrent.futures
import gzip
import http.client
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from xml.sax.saxutils import escape

SITE_HARITASI = "https://fatwaa.net/sitemap.xml"
KULLANICI_ARACISI = "fatwaa-indir/1.0 (kisisel arsiv betigi)"
FETVA_YOLU = re.compile(r"^/([a-z]{2})/fatwas/(archive/)?[^/]+$")
BOS_ETIKETLER = {"area", "base", "br", "col", "embed", "hr", "img", "input",
                 "link", "meta", "source", "track", "wbr"}
BLOK_ETIKETLER = {"p", "div", "li", "tr", "blockquote", "h1", "h2", "h3", "h4"}


DUR = threading.Event()
GECICI_KODLAR = (429, 500, 502, 503, 504, 520, 521, 522, 523, 524)


class Durduruldu(Exception):
    pass


def bekle(saniye):
    if DUR.wait(max(0, saniye)):
        raise Durduruldu


class HizSiniri:
    """Bütün iş parçacıklarının toplam istek hızını sınırlar."""

    def __init__(self, saniyede):
        self.aralik = 1 / saniyede
        self.siradaki = 0.0
        self.kilit = threading.Lock()

    def sira_bekle(self):
        while True:
            with self.kilit:
                simdi = time.monotonic()
                kalan = self.siradaki - simdi
                if kalan <= 0:
                    self.siradaki = simdi + self.aralik
                    return
            bekle(kalan)

    def yavasla(self, saniye):
        with self.kilit:
            self.siradaki = max(self.siradaki, time.monotonic() + saniye)


def site_erisilebilir():
    istek = urllib.request.Request("https://fatwaa.net/robots.txt",
                                   headers={"User-Agent": KULLANICI_ARACISI})
    try:
        with urllib.request.urlopen(istek, timeout=30):
            return True
    except urllib.error.HTTPError:
        return True
    except (OSError, http.client.HTTPException):
        return False


def indir(url, sinir, deneme=5):
    """Sayfayı bayt olarak döndürür. İnternet yoksa gelene kadar bekler."""
    istek = urllib.request.Request(
        url, headers={"User-Agent": KULLANICI_ARACISI, "Accept-Encoding": "gzip"})
    i = 0
    son_tur = False
    while True:
        sinir.sira_bekle()
        sure = 5 * 2 ** i
        try:
            with urllib.request.urlopen(istek, timeout=60) as yanit:
                veri = yanit.read()
                if yanit.headers.get("Content-Encoding") == "gzip":
                    veri = gzip.decompress(veri)
                return veri
        except urllib.error.HTTPError as hata:
            if hata.code not in GECICI_KODLAR or i == deneme - 1:
                raise
            sonra = hata.headers.get("Retry-After", "")
            if sonra.isdigit():
                sure = max(sure, int(sonra))
            if hata.code in (429, 503):
                sinir.yavasla(sure)  # site yoğun: herkes beklesin
        except (OSError, EOFError, http.client.HTTPException):
            if i == deneme - 1:
                if site_erisilebilir():
                    if son_tur:
                        raise
                    son_tur = True  # bağlantı yeni gelmiş olabilir: bir tur daha
                    i = 0
                else:
                    son_tur = False
                    print("  bağlantı yok, bekleniyor...", file=sys.stderr)
                    bekle(30)
                continue
        bekle(sure)
        i += 1


class FetvaAyristirici(HTMLParser):
    def __init__(self):
        super().__init__()
        self.yigin = []  # (etiket, sınıflar)
        self.alanlar = collections.defaultdict(list)
        self.kategoriler = []
        self.bilgi = None  # sıradaki metnin ait olduğu üst bilgi alanı

    def _sinif_icinde(self, sinif):
        return any(sinif in siniflar for _, siniflar in self.yigin)

    def _bolum(self):
        if self._sinif_icinde("fatwa-detail-title"):
            return "baslik"
        if self._sinif_icinde("fatwa-question"):
            if self._sinif_icinde("fatwa-detail-question"):
                return "soru"
            if self._sinif_icinde("fatwa-detail-ans"):
                return "cevap"
        return None

    def handle_starttag(self, etiket, oznitelikler):
        oz = dict(oznitelikler)
        if etiket == "img":
            self.bilgi = {"serial number": "numara",
                          "date of update": "tarih"}.get(oz.get("alt"), self.bilgi)
        if etiket == "br" and self._bolum():
            self.alanlar[self._bolum()].append("\n")
        if etiket in BOS_ETIKETLER:
            return
        siniflar = (oz.get("class") or "").split()
        if etiket == "a" and "fatwa-link" in siniflar and self._sinif_icinde("breadcrumb"):
            self.kategoriler.append("")
        self.yigin.append((etiket, siniflar))

    def handle_endtag(self, etiket):
        # <br/> gibi boş etiketler ve eşi olmayan kapanışlar yığını bozmasın.
        if etiket in BOS_ETIKETLER or all(e != etiket for e, _ in self.yigin):
            return
        if etiket in BLOK_ETIKETLER and self._bolum():
            self.alanlar[self._bolum()].append("\n")
        while self.yigin.pop()[0] != etiket:
            pass

    def handle_data(self, veri):
        if any(e in ("script", "style") for e, _ in self.yigin):
            return
        bolum = self._bolum()
        if bolum:
            # Kaynak koddaki girintileri at; satır sonları <br> ve <p>'den gelir.
            self.alanlar[bolum].append(re.sub(r"\s+", " ", veri))
        elif self.yigin and "fatwa-link" in self.yigin[-1][1] and self.kategoriler:
            self.kategoriler[-1] += veri
        elif self.bilgi and veri.strip():
            self.alanlar[self.bilgi].append(veri.strip())
            self.bilgi = None


def temizle(parcalar):
    metin = "".join(parcalar)
    metin = re.sub(r"[ \t\xa0]*\n[ \t\xa0]*", "\n", metin)
    return re.sub(r"\n{3,}", "\n\n", metin).strip()


def ayristir(html):
    a = FetvaAyristirici()
    a.feed(html)
    a.close()
    kayit = {ad: temizle(a.alanlar[ad])
             for ad in ("numara", "baslik", "soru", "cevap", "tarih")}
    kayit["kategoriler"] = [" ".join(k.split()) for k in a.kategoriler if k.strip()]
    return kayit


def adresleri_oku(harita_yolu, diller):
    gorulen = set()
    for _, oge in ET.iterparse(harita_yolu):
        if oge.tag.endswith("}loc") and oge.text:
            url = oge.text.strip()
            parca = urllib.parse.urlsplit(url)
            eslesme = FETVA_YOLU.match(parca.path)
            if (parca.netloc == "fatwaa.net" and eslesme and url not in gorulen
                    and (not diller or eslesme[1] in diller)):
                gorulen.add(url)
                yield eslesme[1], bool(eslesme[2]), url
        oge.clear()


def diske_yaz(dosya, veri):
    """Elektrik kesilse de kaybolmaması için veriyi diske kadar iter."""
    dosya.write(veri)
    dosya.flush()
    os.fsync(dosya.fileno())


def guvenli_yaz(yol, veri):
    """Dosya ya eski ya yeni hâliyle kalır, yarım kalmaz."""
    with open(yol + ".tmp", "wb") as f:
        diske_yaz(f, veri)
    os.replace(yol + ".tmp", yol)


def inmisleri_oku(klasor):
    """İnmiş adresleri döndürür; kesintide bozulmuş satırları ayıklar."""
    inmis = set()
    for ad in os.listdir(klasor):
        if not re.fullmatch(r"fetvalar_[a-z]{2}\.jsonl", ad):
            continue
        yol = os.path.join(klasor, ad)
        bozuk = 0
        with open(yol, "rb") as f, open(yol + ".tmp", "wb") as yeni:
            for satir in f:
                try:
                    if not satir.endswith(b"\n"):
                        raise ValueError
                    url = json.loads(satir)["url"]
                except (ValueError, KeyError, TypeError):
                    bozuk += 1
                    continue
                inmis.add(url)
                yeni.write(satir)
            diske_yaz(yeni, b"")
        if bozuk:
            os.replace(yol + ".tmp", yol)
            print(f"{ad}: {bozuk} bozuk satır ayıklandı, yeniden indirilecek.")
        else:
            os.remove(yol + ".tmp")
    return inmis


def kilitle(klasor):
    """Aynı klasöre iki betiğin birden yazmasını önler. Kesintide kilit kalmaz."""
    f = open(os.path.join(klasor, "kilit"), "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Betik bu klasör için zaten çalışıyor.")
    return f


def acilis_dosyasi():
    if os.name == "nt":
        return os.path.join(os.environ["APPDATA"], "Microsoft", "Windows",
                            "Start Menu", "Programs", "Startup", "fatwaa_indir.bat")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/LaunchAgents/net.fatwaa.indir.plist")
    return os.path.expanduser("~/.config/autostart/fatwaa_indir.desktop")


def acilista_baslat(s):
    komut = [sys.executable, os.path.abspath(__file__),
             "--cikti", os.path.abspath(s.cikti),
             "--hiz", str(s.hiz), "--paralel", str(s.paralel)]
    if s.dil:
        komut += ["--dil", s.dil]
    if os.name == "nt":
        satir = subprocess.list2cmdline(komut).replace("%", "%%")
        icerik = f"@echo off\r\nchcp 65001 >nul\r\n{satir}\r\n"
    elif sys.platform == "darwin":
        ogeler = "".join(f"<string>{escape(k)}</string>" for k in komut)
        icerik = ('<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict>'
                  "<key>Label</key><string>net.fatwaa.indir</string>"
                  f"<key>ProgramArguments</key><array>{ogeler}</array>"
                  "<key>RunAtLoad</key><true/></dict></plist>\n")
    else:
        kabuk = shlex.join(komut).replace("\\", "\\\\").replace('"', '\\"')
        kabuk = kabuk.replace("$", "\\$").replace("`", "\\`").replace("%", "%%")
        icerik = ("[Desktop Entry]\nType=Application\nName=fatwaa indirme\n"
                  f'Exec=sh -c "{kabuk}"\n')
    yol = acilis_dosyasi()
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    guvenli_yaz(yol, icerik.encode("utf-8"))
    print(f"Oturum açılınca kendiliğinden devam edecek: {yol}")


def acilistan_kaldir():
    if os.path.exists(acilis_dosyasi()):
        os.remove(acilis_dosyasi())
        print("Açılışta başlatma kaldırıldı.")


def fetva_cek(adres, sinir):
    dil, arsiv, url = adres
    kayit = ayristir(indir(url, sinir).decode("utf-8", "replace"))
    if not kayit["baslik"] or not kayit["cevap"]:
        raise ValueError("başlık veya cevap bulunamadı")
    return {"url": url, "dil": dil, "arsiv": arsiv, **kayit}


def hepsini_indir(kalan, s, sinir):
    """Sayfaları paralel çeker; dosyalara yalnızca bu iş parçacığı yazar."""
    dosyalar = {}
    sirada = iter(kalan)
    isler = {}
    biten = hatali = ust_uste_hata = 0
    basla = time.monotonic()
    havuz = concurrent.futures.ThreadPoolExecutor(s.paralel)
    try:
        while True:
            while len(isler) < s.paralel * 2:
                adres = next(sirada, None)
                if adres is None:
                    break
                isler[havuz.submit(fetva_cek, adres, sinir)] = adres
            if not isler:
                return hatali
            tamam, _ = concurrent.futures.wait(
                isler, timeout=1, return_when=concurrent.futures.FIRST_COMPLETED)
            for is_ in tamam:
                dil, _, url = isler.pop(is_)
                try:
                    kayit = is_.result()
                except (OSError, EOFError, http.client.HTTPException, ValueError) as hata:
                    hatali += 1
                    if getattr(hata, "code", None) != 404:  # haritada kalmış ölü sayfa
                        ust_uste_hata += 1
                    print(f"  HATA {url}: {hata}", file=sys.stderr)
                    with open(os.path.join(s.cikti, "hatalar.log"), "a",
                              encoding="utf-8") as f:
                        f.write(f"{url}\t{hata}\n")
                    engellendi = getattr(hata, "code", None) in (403, 429)
                    if ust_uste_hata >= (3 if engellendi else 20):
                        sys.exit("Üst üste hata alındı (site engelliyor veya yapısı "
                                 "değişmiş olabilir). Duruldu.")
                else:
                    ust_uste_hata = 0
                    if dil not in dosyalar:
                        dosyalar[dil] = open(
                            os.path.join(s.cikti, f"fetvalar_{dil}.jsonl"), "ab")
                    satir = json.dumps(kayit, ensure_ascii=False) + "\n"
                    diske_yaz(dosyalar[dil], satir.encode("utf-8"))
                biten += 1
                if biten % 50 == 0 or biten == len(kalan):
                    hiz = biten / (time.monotonic() - basla)
                    print(f"{biten}/{len(kalan)}  ({hiz:.1f} fetva/sn, kalan "
                          f"{(len(kalan) - biten) / hiz / 3600:.1f} saat)", flush=True)
    finally:
        DUR.set()
        for is_ in isler:
            is_.cancel()
        havuz.shutdown()
        for f in dosyalar.values():
            f.close()


def main():
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(errors="replace")
    p = argparse.ArgumentParser(description="fatwaa.net fetvalarını indirir.")
    p.add_argument("--dil", help="virgülle dil kodları (ar,tr,en...); boşsa hepsi")
    p.add_argument("--cikti", default="fatwaa_veri", help="çıktı klasörü")
    p.add_argument("--hiz", type=float, default=2.0,
                   help="saniyede en çok istek (varsayılan 2)")
    p.add_argument("--paralel", type=int, default=4, help="aynı anda çekilen sayfa")
    p.add_argument("--en-cok", type=int, help="bu çalıştırmada en çok kaç fetva")
    p.add_argument("--say", action="store_true", help="indirmeden sayıları göster")
    p.add_argument("--haritayi-yenile", action="store_true",
                   help="yeni fetvalar için site haritasını tekrar indir")
    p.add_argument("--acilista-baslat", action="store_true",
                   help="oturum açılınca kendiliğinden devam et")
    p.add_argument("--acilista-baslatma", action="store_true",
                   help="açılışta başlatmayı kaldır ve çık")
    s = p.parse_args()
    if s.hiz <= 0 or s.paralel < 1:
        p.error("--hiz ve --paralel sıfırdan büyük olmalı")
    if s.acilista_baslatma:
        acilistan_kaldir()
        return

    os.makedirs(s.cikti, exist_ok=True)
    kilit = kilitle(s.cikti)  # betik bitene kadar açık kalmalı
    if s.acilista_baslat:
        acilista_baslat(s)
    sinir = HizSiniri(s.hiz)
    harita = os.path.join(s.cikti, "sitemap.xml")
    if s.haritayi_yenile or not os.path.exists(harita):
        print("Site haritası indiriliyor (yaklaşık 100 MB)...", flush=True)
        guvenli_yaz(harita, indir(SITE_HARITASI, sinir))

    diller = set(s.dil.lower().split(",")) if s.dil else None
    adresler = list(adresleri_oku(harita, diller))
    if s.say:
        sayim = collections.Counter(dil for dil, _, _ in adresler)
        for dil, n in sayim.most_common():
            print(f"{dil}: {n}")
        print(f"toplam: {len(adresler)}")
        return

    inmis = inmisleri_oku(s.cikti)
    kalan = [a for a in adresler if a[2] not in inmis]
    print(f"{len(adresler)} fetva: {len(adresler) - len(kalan)} inmiş, "
          f"{len(kalan)} kaldı.", flush=True)
    if s.en_cok is not None:
        kalan = kalan[:s.en_cok]
    hatali = hepsini_indir(kalan, s, sinir)
    if s.en_cok is None:
        print(f"Bitti. {hatali} sayfa inmedi (hatalar.log); "
              "yeniden denemek için aynı komutu çalıştırın.")
        acilistan_kaldir()
    kilit.close()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, Durduruldu):
        sys.exit("\nDurduruldu. Aynı komutla kaldığı yerden devam eder.")
