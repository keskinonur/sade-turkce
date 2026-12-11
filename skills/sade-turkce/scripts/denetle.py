#!/usr/bin/env python3
"""Sade Türkçe denetim betiği.

Kullanım:
    python3 denetle.py metin.md
    echo "Metin." | python3 denetle.py -
    python3 denetle.py metin.md --json

Betik metni değiştirmez. Yalnız bulguları listeler.
Kod blokları, satır içi kod, tablolar, alıntılar (">") ve YAML başlığı denetlenmez.
Tırnak içindeki parçalar kelime denetimine girmez; cümle uzunluğunda tek kelime sayılır.
Kelime listeleri ../references/*.md içindeki "Kaçın" tablolarından okunur.
Yalnız Python 3 standart kütüphanesini kullanır.
HATA bulunursa 1, yoksa 0 ile çıkar.
"""

import argparse
import json
import re
import signal
import sys
import unicodedata
from pathlib import Path

REF_DIR = Path(__file__).resolve().parent.parent / "references"

UNLU = set("aeıioöuüâîûAEIİOÖUÜÂÎÛ")
W = r"[^\W_]"  # harf ya da rakam
SINIR_ONCE = r"(?<![^\W_])"
SINIR_SONRA = r"(?![^\W_])"
KELIME_RE = re.compile(r"\d+(?:[.,]\d+)+|[^\W_]+(?:['’][^\W_]+)?(?:-[^\W_]+)*")

KISALTMALAR = {
    "vb", "vs", "örn", "bkz", "dr", "prof", "doç", "no", "sn", "yy", "müh",
    "md", "mad", "vd", "ltd", "şti", "inc", "st", "s", "sf", "yön", "nm", "dk",
}

# Zarf-fiil gibi biten ama zarf-fiil olmayan kelimeler
ZARF_FIIL_DISI = {
    "ekip", "sahip", "kulüp", "grup", "tip", "kip", "çip", "jip", "zip", "hip",
    "kalıp", "kayıp", "garip", "talip", "nasip", "rakip", "takip", "tertip",
    "tahrip", "terkip", "ayıp", "setup", "backup", "startup", "pickup", "popup",
    "cleanup", "lineup", "erken", "diken", "tüp", "küp", "dip", "slip",
    "ince", "boyunca", "süresince", "gereğince", "uyarınca", "değişken", "üretken",
}
ZARF_FIIL_RE = re.compile(
    r"(arak|erek|[yn]?ınca|[yn]?ince|[yn]?unca|[yn]?ünce|y?ıp|y?ip|y?up|y?üp|"
    r"[dt][ıiuü]ktan|[dt][ıiuü]kten|[^\W\d_]{3,}ken)$"
)
SIFAT_FIIL_RE = re.compile(r"([dt][ıiuü]ğ[ıiuü]|acağ[ıi]|eceğ[ıi])")
# -dık / -tık ile biten isimler: "betiği", "plastiği" sıfat-fiil değildir.
SIFAT_FIIL_DISI = (
    "düğüm", "düğün", "betiğ", "plastiğ", "pratiğ", "otomatiğ", "kritiğ", "estetiğ",
    "lojistiğ", "istatistiğ", "matematiğ", "mantığ", "politiğ", "akustiğ", "optiğ",
)
TIRNAK_RE = re.compile(r'"[^"\n]*"|“[^”\n]*”|«[^»\n]*»')

SEVIYE_SIRA = {"HATA": 0, "UYARI": 1, "BİLGİ": 2}


def kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def sayi_yaz(x, basamak=1):
    return f"{x:.{basamak}f}".replace(".", ",")


def hece_say(kelime):
    n = sum(1 for c in kelime if c in UNLU)
    if n:
        return n
    # Ünlüsüz kelime: kısaltma (PLC) ya da sayı. Kaba tahmin.
    return max(1, len(re.sub(r"\W", "", kelime)))


# ---------------------------------------------------------------------------
# Sözlük
# ---------------------------------------------------------------------------

BOLUM_KODU = [
    ("eski", "K3"), ("şişkin", "C5"), ("yabancı", "K3"), ("belirsiz", "K5"),
    ("ascii", "H1"), ("kurum", "K1"), ("terim", "K1"),
]


def sozluk_oku(dosyalar):
    girdiler = []
    for dosya in dosyalar:
        try:
            satirlar = Path(dosya).read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        bolum = ""
        tablo_kacin = False
        kod_blogu = False
        for satir in satirlar:
            s = satir.strip()
            if s.startswith(("```", "~~~")):
                kod_blogu = not kod_blogu
                continue
            if kod_blogu:
                continue
            if s.startswith("#"):
                bolum = s.lower()
                tablo_kacin = False
                continue
            if not s.startswith("|"):
                tablo_kacin = False
                continue
            hucreler = [h.strip() for h in s.strip("|").split("|")]
            if not hucreler:
                continue
            if kucuk(hucreler[0]).startswith("kaçın"):
                tablo_kacin = True
                continue
            if not tablo_kacin or set(hucreler[0]) <= set("-: "):
                continue
            girdi = kucuk(hucreler[0])
            yerine = hucreler[1] if len(hucreler) > 1 else ""
            notu = hucreler[2] if len(hucreler) > 2 else ""
            kod_m = re.search(r"\b([HKCTUPY]\d{1,2})\b", notu)
            if kod_m:
                kod = kod_m.group(1)
            else:
                kod = next((k for anahtar, k in BOLUM_KODU if anahtar in bolum), "K3")
            seviye = "BİLGİ" if "yumuşak" in kucuk(notu) else "UYARI"
            parcalar = girdi.split()
            if not parcalar:
                continue
            # "*" ile biten parça ön ek olarak aranır; ötekiler tam kelime (kesme işaretli ek serbest).
            desen = SINIR_ONCE + r"\s+".join(
                re.escape(p.rstrip("*")) + ((W + "*") if p.endswith("*") else r"(?:['’]" + W + "+)?")
                for p in parcalar
            ) + SINIR_SONRA
            girdiler.append({
                "desen": re.compile(desen),
                "girdi": hucreler[0],
                "yerine": yerine,
                "kod": kod,
                "seviye": seviye,
            })
    return girdiler


# ---------------------------------------------------------------------------
# Metni bloklara ayırma
# ---------------------------------------------------------------------------

def bloklara_ayir(metin, alinti_dahil):
    """Metni bloklara ayırır. Blok: başlık, adım, madde ya da paragraf."""
    bloklar = []
    atlanan = {"kod": 0, "tablo": 0, "alıntı": 0}
    satir_bilgisi = []  # karakter denetimleri için (satır no, temiz metin, ham)
    kod_icinde = False
    on_bilgi = False
    onceki_tur = None

    for no, ham in enumerate(metin.split("\n"), 1):
        s = ham.rstrip()
        st = s.strip()

        if no == 1 and st == "---":
            on_bilgi = True
            continue
        if on_bilgi:
            if st == "---":
                on_bilgi = False
            continue
        if st.startswith("```") or st.startswith("~~~"):
            kod_icinde = not kod_icinde
            atlanan["kod"] += 1
            onceki_tur = None
            continue
        if kod_icinde:
            continue
        if not st:
            onceki_tur = None
            continue
        if st.startswith("|"):
            atlanan["tablo"] += 1
            onceki_tur = None
            continue
        if st.startswith("<!--"):
            continue
        if st.startswith(">"):
            if not alinti_dahil:
                atlanan["alıntı"] += 1
                onceki_tur = None
                continue
            st = st.lstrip(">").strip()
            if not st:
                continue

        t = re.sub(r"`[^`]*`", " kod ", st)
        t = re.sub(r"https?://\S+", " bağlantı ", t)
        t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)

        tur = "paragraf"
        m = re.match(r"^(#{1,6})\s+(.*)", t)
        if m:
            tur, t = "baslik", m.group(2)
        else:
            m = re.match(r"^(\d+)[.)]\s+(.*)", t)
            if m:
                tur, t = "adim", m.group(2)
            else:
                m = re.match(r"^[-*+]\s+(.*)", t)
                if m:
                    tur, t = "madde", m.group(1)

        kalin_ortada = bool(re.search(r"\S.*\*\*", re.sub(r"^\s*([-*+]|\d+[.)])?\s*", "", st))) \
            and not re.match(r"^\s*([-*+]|\d+[.)])?\s*\*\*[^*]+\*\*", st)
        t = t.replace("**", "").replace("__", "")
        satir_bilgisi.append((no, t, s, kalin_ortada))

        devam = (
            tur == "paragraf"
            and onceki_tur in ("paragraf", "adim", "madde")
            and bloklar
            and (onceki_tur == "paragraf" or ham[:1] in (" ", "\t"))
        )
        if devam:
            bloklar[-1]["satirlar"].append((no, t))
        else:
            bloklar.append({"tur": tur, "satirlar": [(no, t)]})
        onceki_tur = bloklar[-1]["tur"] if tur == "paragraf" and devam else tur

    return bloklar, satir_bilgisi, atlanan


def cumlelere_ayir(blok):
    """Bloğu cümlelere ayırır. (satır no, cümle) listesi döndürür."""
    metin = ""
    satir_haritasi = []
    for no, t in blok["satirlar"]:
        if metin:
            metin += " "
            satir_haritasi.append(no)
        metin += t
        satir_haritasi.extend([no] * len(t))

    if blok["tur"] == "baslik":
        return [(blok["satirlar"][0][0], metin.strip())]

    cumleler = []
    bas = 0
    for m in re.finditer(r"[.!?…]+[\"'’)\]]*(?=\s|$)", metin):
        son = m.end()
        once = metin[bas:m.start()]
        son_kelime = kucuk(once.split()[-1]) if once.split() else ""
        son_kelime = re.sub(r"^\W+", "", son_kelime)
        if son_kelime in KISALTMALAR or re.fullmatch(r"[A-ZÇĞİÖŞÜ]", once.split()[-1] if once.split() else ""):
            continue
        sonraki = metin[son:].lstrip()
        if sonraki and sonraki[0].islower():
            continue
        parca = metin[bas:son].strip()
        if parca:
            ilk = bas + (len(metin[bas:son]) - len(metin[bas:son].lstrip()))
            cumleler.append((satir_haritasi[min(ilk, len(satir_haritasi) - 1)], parca))
        bas = son
    kalan = metin[bas:].strip()
    if kalan:
        ilk = bas + (len(metin[bas:]) - len(metin[bas:].lstrip()))
        cumleler.append((satir_haritasi[min(ilk, len(satir_haritasi) - 1)], kalan))
    return cumleler


# ---------------------------------------------------------------------------
# Denetimler
# ---------------------------------------------------------------------------

class Rapor:
    def __init__(self):
        self.bulgular = []
        self._gorulen = set()

    def ekle(self, seviye, kod, satir, alinti, mesaj, anahtar=None):
        anahtar = anahtar or (satir, kod, alinti)
        if anahtar in self._gorulen:
            return
        self._gorulen.add(anahtar)
        self.bulgular.append({
            "seviye": seviye, "kod": kod, "satir": satir,
            "alinti": alinti, "mesaj": mesaj,
        })


def kisa(metin, n=70):
    metin = metin.strip()
    return metin if len(metin) <= n else metin[: n - 3].rstrip() + "..."


def satir_denetle(rapor, satir_bilgisi):
    for no, t, ham, kalin_ortada in satir_bilgisi:
        for m in re.finditer(r"[^\W\d_]*[âîûÂÎÛ][^\W\d_]*", t):
            k = m.group(0)
            duz = k.translate(str.maketrans("âîûÂÎÛ", "aiuAIU"))
            rapor.ekle("HATA", "H2", no, k, f'Şapkalı harf. Yerine: "{duz}"')
        for m in re.finditer(r"(?<![^\W_])[a-zçğıöşü][^\W\d_]*[qwx][^\W\d_]*", t):
            if len(m.group(0)) > 1:
                rapor.ekle("UYARI", "H3", no, m.group(0),
                           "q, w, x Türkçe kelimede olmaz. Özel isim, kod ya da yerleşik terim değilse düzelt.")
        tire = next((t.find(x) for x in ("—", " – ", " -- ") if x in t), -1)
        if tire >= 0:
            rapor.ekle("UYARI", "H6", no, t[max(0, tire - 25):tire + 25].strip(),
                       "Uzun tire. Yerine nokta, virgül ya da iki nokta kullan.", (no, "H6"))
        for m in re.finditer(r"\d\s*%", t):
            rapor.ekle("BİLGİ", "H5", no, m.group(0), "Yüzde işareti sayının önüne gelir: %5.")
        for m in re.finditer(r"(?<![\w.])\d+\.\d{1,2}(?![\d.])", t):
            rapor.ekle("BİLGİ", "H5", no, m.group(0),
                       "Ondalık için virgül kullan: 3,5. Sürüm numarasıysa geç.")
        for m in re.finditer(r"\d+(?:[.,]\d+)?(?:mm|cm|km|kg|kW|kV|mA|Nm|Hz|bar|ms|V|A|W|°C)(?![^\W_])", t):
            rapor.ekle("BİLGİ", "H5", no, m.group(0), "Sayı ile birim arasında boşluk bırak: 80 °C, 24 V.")
        if re.search("[\U0001F300-\U0001FAFF☀-➿]", t):
            rapor.ekle("UYARI", "P5", no, kisa(t, 50), "Emoji ya da süs simgesi.", (no, "P5e"))
        if kalin_ortada:
            rapor.ekle("BİLGİ", "P5", no, kisa(t, 50),
                       "Cümle ortasında kalın yazı. Gerekli değilse kaldır.", (no, "P5k"))


def maskele(cumle):
    """Tırnak içini boşlukla değiştirir. Tırnak içi alıntı ya da örnek sayılır."""
    return TIRNAK_RE.sub(lambda m: " " * len(m.group(0)), cumle)


def cumle_denetle(rapor, no, cumle, tur, sozluk, sinir, talimat_siniri):
    kelimeler = KELIME_RE.findall(cumle)
    maskeli = maskele(cumle)
    kucuk_cumle = kucuk(maskeli)
    maskeli_kelimeler = KELIME_RE.findall(maskeli)

    if tur != "baslik":
        limit = talimat_siniri if tur == "adim" else sinir
        # Tırnak içindeki her parça tek kelime sayılır.
        uzunluk = len(maskeli_kelimeler) + len(TIRNAK_RE.findall(cumle))
        if uzunluk > limit:
            ad = "Talimat" if tur == "adim" else "Cümle"
            rapor.ekle("UYARI", "C1", no, kisa(cumle),
                       f"{ad} {uzunluk} kelime (sınır {limit}). Böl.")
        elif len(maskeli_kelimeler) >= 8:
            # Kısa ama yoğun cümle: uzun kelimeler, ek ve fiilimsi yığını.
            hece = sum(hece_say(k) for k in maskeli_kelimeler) / len(maskeli_kelimeler)
            puan = 198.825 - 40.175 * hece - 2.610 * uzunluk
            if puan < 30:
                rapor.ekle("UYARI", "C1", no, kisa(cumle),
                           f"Cümle kısa ama çok zor (Ateşman {sayi_yaz(puan)}). "
                           "Kelimeler uzun; ek ve fiilimsi yığınını çöz.")

    for g in sozluk:
        for m in g["desen"].finditer(kucuk_cumle):
            rapor.ekle(g["seviye"], g["kod"], no, m.group(0),
                       f'Yerine: {g["yerine"]}' if g["yerine"] else "Kaçın.",
                       (no, cumle, m.start(), "sozluk"))

    for m in re.finditer(SINIR_ONCE + r"[^\W\d_]+(?:mekte|makta)(?:dır|dir|dırlar|dirler|yız|yiz|yım|yim|sınız|siniz|ydı|ydi)?" + SINIR_SONRA, kucuk_cumle):
        rapor.ekle("UYARI", "C4", no, m.group(0),
                   'Bürokratik kip. Geniş zaman ya da şimdiki zaman kullan: "toplar", "topluyor".',
                   (no, cumle, m.start(), "sozluk"))
    for m in re.finditer(SINIR_ONCE + r"[^\W\d_]+(?:mıştır|miştir|muştur|müştür|mıştı|mişti|muştu|müştü)" + SINIR_SONRA, kucuk_cumle):
        rapor.ekle("UYARI", "C4", no, m.group(0), 'Bürokratik kip. "-dı" kullan: "yapıldı", "değişti".',
                   (no, cumle, m.start(), "sozluk"))

    zarf = []
    sifat = []
    for k in maskeli_kelimeler:
        kk = kucuk(k.split("'")[0].split("’")[0])
        if len(kk) >= 4 and kk not in ZARF_FIIL_DISI and ZARF_FIIL_RE.search(kk):
            zarf.append(k)
        if SIFAT_FIIL_RE.search(kk) and not kk.startswith(SIFAT_FIIL_DISI):
            sifat.append(k)
    if len(zarf) >= 2:
        rapor.ekle("UYARI", "C6", no, ", ".join(zarf[:4]),
                   f"Bir cümlede {len(zarf)} zarf-fiil olabilir. Böl. (Betik yanılabilir.)")
    if len(sifat) >= 2:
        rapor.ekle("UYARI", "C7", no, ", ".join(sifat[:4]),
                   f"Bir cümlede {len(sifat)} sıfat-fiil (-dığı, -acağı). İç içe yapıyı böl.")

    olarak = len(re.findall(SINIR_ONCE + "olarak" + SINIR_SONRA, kucuk_cumle))
    if olarak >= 2:
        rapor.ekle("BİLGİ", "C5", no, kisa(cumle), f'"olarak" {olarak} kez geçiyor. Cümleyi sadeleştir.')

    if re.search(r"[^\W\d_]+(?:mamas|memes|mamak|memek)[^\W\d_]*\s+(?:mümkün değil|olanaksız|imkansız|söz konusu değil)", kucuk_cumle) \
            or re.search(SINIR_ONCE + r"[^\W\d_]+(?:maz|mez)\s+değil", kucuk_cumle):
        rapor.ekle("UYARI", "C8", no, kisa(cumle), "Çift olumsuz. Olumlu yaz.")

    if re.search(SINIR_ONCE + r"(?:sadece|yalnızca|salt)" + SINIR_SONRA + r".{0,80}?" + SINIR_ONCE + "değil" + SINIR_SONRA, kucuk_cumle) \
            or re.search(SINIR_ONCE + r"değil\s*[,;]\s*(?:aynı zamanda|bilakis|tam tersine|asıl)", kucuk_cumle):
        rapor.ekle("UYARI", "Y1", no, kisa(cumle), '"X değil, Y" karşıtlığı. Y\'yi doğrudan söyle.')
    elif re.search(SINIR_ONCE + r"değil\s*,\s", kucuk_cumle):
        rapor.ekle("BİLGİ", "Y1", no, kisa(cumle), '"... değil, ..." karşıtlık kalıbı olabilir. Kontrol et.')

    return kelimeler


def denetle(metin, sozluk, sinir=20, talimat_siniri=15, alinti_dahil=False):
    metin = unicodedata.normalize("NFC", metin)
    rapor = Rapor()
    bloklar, satir_bilgisi, atlanan = bloklara_ayir(metin, alinti_dahil)
    satir_denetle(rapor, satir_bilgisi)

    toplam_kelime = toplam_hece = cumle_sayisi = 0
    en_uzun = (0, 0, "")
    for blok in bloklar:
        cumleler = cumlelere_ayir(blok)
        if blok["tur"] == "paragraf" and len(cumleler) > 6:
            rapor.ekle("UYARI", "P2", blok["satirlar"][0][0], kisa(cumleler[0][1], 50),
                       f"Paragraf {len(cumleler)} cümle (sınır 6). Böl.")
        for no, cumle in cumleler:
            kelimeler = cumle_denetle(rapor, no, cumle, blok["tur"], sozluk, sinir, talimat_siniri)
            if blok["tur"] == "baslik" or not kelimeler:
                continue
            cumle_sayisi += 1
            toplam_kelime += len(kelimeler)
            toplam_hece += sum(hece_say(k) for k in kelimeler)
            if len(kelimeler) > en_uzun[0]:
                en_uzun = (len(kelimeler), no, cumle)

    atesman = None
    if cumle_sayisi and toplam_kelime:
        atesman = 198.825 - 40.175 * (toplam_hece / toplam_kelime) - 2.610 * (toplam_kelime / cumle_sayisi)

    rapor.bulgular.sort(key=lambda b: (b["satir"], SEVIYE_SIRA[b["seviye"]], b["kod"]))
    return {
        "ozet": {
            "cumle": cumle_sayisi,
            "kelime": toplam_kelime,
            "ortalama_kelime": (toplam_kelime / cumle_sayisi) if cumle_sayisi else 0,
            "hece_kelime": (toplam_hece / toplam_kelime) if toplam_kelime else 0,
            "en_uzun": {"kelime": en_uzun[0], "satir": en_uzun[1], "cumle": kisa(en_uzun[2])},
            "atesman": atesman,
            "duzey": duzey(atesman),
            "atlanan": atlanan,
            "sayilar": {s: sum(1 for b in rapor.bulgular if b["seviye"] == s) for s in SEVIYE_SIRA},
        },
        "bulgular": rapor.bulgular,
    }


def duzey(p):
    if p is None:
        return "-"
    if p >= 90:
        return "çok kolay"
    if p >= 70:
        return "kolay"
    if p >= 50:
        return "orta güçlükte"
    if p >= 30:
        return "zor"
    return "çok zor"


def yazdir(ad, sonuc):
    o = sonuc["ozet"]
    print(f"Sade Türkçe denetimi: {ad}")
    if o["cumle"]:
        print(f"Cümle: {o['cumle']}, ortalama {sayi_yaz(o['ortalama_kelime'])} kelime, "
              f"en uzun {o['en_uzun']['kelime']} kelime (satır {o['en_uzun']['satir']})")
        print(f"Ateşman: {sayi_yaz(o['atesman'])} ({o['duzey']}). Hedef: genel metin en az 70, "
              f"teknik metin en az 60.")
    else:
        print("Denetlenecek cümle bulunamadı.")
    s = o["sayilar"]
    print(f"HATA: {s['HATA']}  UYARI: {s['UYARI']}  BİLGİ: {s['BİLGİ']}")
    atl = {k: v for k, v in o["atlanan"].items() if v}
    if atl:
        print("Denetlenmeyen satırlar: " + ", ".join(f"{k} {v}" for k, v in atl.items()))
    if sonuc["bulgular"]:
        print()
    for b in sonuc["bulgular"]:
        print(f"[{b['seviye']}] {b['kod']} satır {b['satir']}: \"{b['alinti']}\"  {b['mesaj']}")


def main():
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    ap = argparse.ArgumentParser(description="Sade Türkçe denetimi")
    ap.add_argument("dosya", help='Denetlenecek dosya. Standart girdi için "-"')
    ap.add_argument("--json", action="store_true", help="JSON çıktı ver")
    ap.add_argument("--sinir", type=int, default=20, help="Açıklama cümlesi kelime sınırı (20)")
    ap.add_argument("--talimat-siniri", type=int, default=15, help="Numaralı adım kelime sınırı (15)")
    ap.add_argument("--alinti", action="store_true", help='Alıntı satırlarını (">") da denetle')
    ap.add_argument("--sozluk", action="append", default=[], help="Ek sözlük dosyası (md)")
    args = ap.parse_args()

    if args.dosya == "-":
        metin = sys.stdin.read()
        ad = "standart girdi"
    else:
        metin = Path(args.dosya).read_text(encoding="utf-8")
        ad = args.dosya

    dosyalar = sorted(REF_DIR.glob("*.md")) + [Path(p) for p in args.sozluk]
    sozluk = sozluk_oku(dosyalar)
    sonuc = denetle(metin, sozluk, args.sinir, args.talimat_siniri, args.alinti)

    if args.json:
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    else:
        yazdir(ad, sonuc)
    sys.exit(1 if sonuc["ozet"]["sayilar"]["HATA"] else 0)


if __name__ == "__main__":
    main()
