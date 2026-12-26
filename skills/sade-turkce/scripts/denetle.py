#!/usr/bin/env python3
"""Sade Türkçe denetim betiği.

Kullanım:
    python3 denetle.py metin.md
    python3 denetle.py bolum1.md bolum2.md
    echo "Metin." | python3 denetle.py -
    python3 denetle.py metin.md --json
    python3 denetle.py talimat.md --tur talimat --fail-on uyari

Betik metni değiştirmez. Yalnız bulguları listeler.
Kod blokları, satır içi kod, alıntılar (">") ve YAML başlığı denetlenmez.
Tablo hücreleri denetlenir. İlk başlığı "Kaçın" ya da "Eşanlamlı" ile başlayan tablolar
sözlük sayılır ve denetlenmez.
"<!-- denetle: kapat -->" ile "<!-- denetle: aç -->" arasındaki satırlar denetlenmez.
Kural koduyla yalnız o kurallar susturulur:
    <!-- denetle: kapat C1 C4 -->  ...  <!-- denetle: aç C1 C4 -->
    <!-- denetle: sonraki-satır C3 -->   (kod yazılmazsa sonraki satırın bütün bulguları)
İngilizce cümleler denetlenmez. Tırnak içindeki parçalar ve [EKSİK: ...] yer tutucuları kelime
denetimine girmez; cümle uzunluğunda tek kelime sayılır.
Kelime listeleri ../references/ içindeki sozluk.md ve yapay-zeka-kaliplari.md
dosyalarının "Kaçın" tablolarından okunur.
Yalnız Python 3 standart kütüphanesini kullanır.

Çıkış kodu: 0 temiz, 1 bulgu var, 2 dosya okunamadı ya da seçenek yanlış.
Varsayılan olarak yalnız HATA 1 döndürür. "--fail-on uyari" ile UYARI da 1 döndürür.
"""

import argparse
import json
import re
import signal
import sys
import unicodedata

from ortak import REF_DIR, SEMBOL_BIRIMLER, dosya_oku, kucuk, utf8_ayarla

# Yalnız bu iki dosya kural kaynağıdır. Başka başvuru dosyaları kural sayılmaz.
KURAL_DOSYALARI = ("sozluk.md", "yapay-zeka-kaliplari.md")

UNLU = set("aeıioöuüâîûAEIİOÖUÜÂÎÛ")
W = r"[^\W_]"  # harf ya da rakam
SINIR_ONCE = r"(?<![^\W_])"
SINIR_SONRA = r"(?![^\W_])"
KELIME_RE = re.compile(r"\d+(?:[.,]\d+)+|[^\W_]+(?:['’][^\W_]+)?(?:-[^\W_]+)*")

KISALTMALAR = {
    "vb", "vs", "örn", "ör", "bkz", "dr", "prof", "doç", "no", "sn", "yy", "müh",
    "md", "mad", "vd", "ltd", "şti", "inc", "st", "s", "sf", "yön", "nm", "dk",
    "uzm", "yrd", "öğr", "gör", "müd", "apt", "blv", "çev", "haz",
}
# Küçük harfle yazılınca normal kelime olan kısaltmalar: "Tel. 0262" ama "bakır tel."
BUYUK_KISALTMALAR = {"av", "tel", "mah", "cad", "sok"}
# Tek büyük harf ya da noktalı büyük harfler: "M. Yılmaz", "T.C.", "A.Ş."
NOKTALI_KISALTMA_RE = re.compile(r"(?:[A-ZÇĞİÖŞÜ]\.)*[A-ZÇĞİÖŞÜ]")

# Zarf-fiil gibi biten ama zarf-fiil olmayan kelimeler
ZARF_FIIL_DISI = {
    "ekip", "sahip", "kulüp", "grup", "tip", "kip", "çip", "jip", "zip", "hip",
    "kalıp", "kayıp", "garip", "talip", "nasip", "rakip", "takip", "tertip",
    "tahrip", "terkip", "ayıp", "setup", "backup", "startup", "pickup", "popup",
    "cleanup", "lineup", "erken", "diken", "tüp", "küp", "dip", "slip",
    "ince", "boyunca", "süresince", "gereğince", "uyarınca", "değişken", "üretken",
    "gerek", "toprak", "yaprak", "bayrak", "durak", "merak", "bırak", "tarak", "direk",
    "kürek", "yürek", "müşterek", "iletken", "yarıiletken", "etken", "köken", "yelken",
    "mesken", "token", "basınca", "bilince", "karınca", "kalınca", "kutup", "mektup",
    "üslup", "mensup", "münasip", "cazip", "tabip", "hatip", "katip", "klip", "grip",
    "chip", "strip", "düşünce", "prensip", "edilgen",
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
    "lastiğ", "bacağ", "atığ", "artığ", "katığ", "sandığ", "yastığ", "ocağ", "uçağ",
    "koltuğ", "fıstığ", "fındığ", "kütüğ", "düdüğ", "yırtığ", "geleceğ", "alacağ",
    "tetiğ", "karakteristiğ", "pnömatiğ", "manyetiğ", "sentetiğ", "taktiğ",
)
# "-mekte / -makta" ile biten isimler: "basamakta" bulunma halidir, fiil değildir.
MEKTE_ISIM_RE = re.compile(
    r"(?:ekmek|yemek|çakmak|(?:baş)?parmak|ırmak|tokmak|kaymak)t[ae]|(?:alt|üst)?basamakta(?:dır)?")
# "-malıdır" gibi biten isimler: "işin temelidir"
MALI_ISIM = {"temelidir", "emelidir", "amelidir"}
# Cümle başında büyük harfle yazılan, sorun olmayan q, w, x kelimeleri (H3)
YERLESIK_QWX = {"web", "windows", "word", "excel", "watt", "newton", "wifi", "max"}

# "Robot neden kullanılmadı?" gibi olumsuz "neden" sorusu okura hesap sorar (N2).
SUCLAYICI_SORU_RE = re.compile(
    # Edilgen olumsuz ("kullanılmadı", "edilmemektedir") ya da ikinci çoğul olumsuz ("gelmediniz").
    # Makine öznesi olan etken soru ("Sensör neden ölçmüyor?") arıza sorusudur, sayılmaz.
    # "-lAn" edilgeni de sayılır: "temizlenmedi", "tamamlanmadı". "neden olan" bir nedendir, soru değildir.
    r"(?<![^\W_])(?:neden|niçin|niye)(?![^\W_])(?!\s+ol)(?P<ara>.*?)(?P<fiil>[^\W\d_]*"
    r"(?:(?:[ıiuü][ln]|l[ae]n)m[ae](?:d[ıi]|z|m[ıi]ş|m[ae]kt[ae])|(?:[ıiuü][ln]|l[ae]n)m[ıiuü]yor|"
    r"m[ae]d[ıi]n[ıi]z|m[ıiuü]yorsunuz)"
    r"[^\W\d_]*).*\?\s*$",
    re.IGNORECASE)
# Dönüşlü ve geçişsiz fiil arıza sorusudur: "Motor neden ısınmadı?", "Parça neden kırılmadı?"
UYARI_BASI_RE = re.compile(r"\s*(?:\*\*)?(?:TEHLİKE|UYARI|DİKKAT|ÖNEMLİ|NOT)\b")
SUCLAYICI_DISI_KOK = ("ısın", "soğu", "kırıl", "bozul", "eril", "açıl", "kapan", "dolu", "boşal", "yanıl")
# Yazışmada selamdan sonraki ilk cümle "Amaç, ...", "Amacım ..." ya da "Amacımız ..." diye başlamaz (N1).
# "Merhaba Ali Bey," ve "Ali Bey, merhaba," selamdır. Selam ile ilk cümle aynı satırda da olabilir.
SELAM_RE = re.compile(
    r"\W*(?:[^,.!?:]{1,40},?\s+)??(?:merhaba(?:lar)?|selam(?:lar)?|günaydın|iyi (?:günler|akşamlar|çalışmalar)|"
    r"sayın|sevgili|değerli)(?![^\W_])[^,.!?:]{0,60}(?:[,.!:]+\s*|$)")
KONU_RE = re.compile(r"\W*konu\s*:")
AMAC_ACILIS_RE = re.compile(r"\W*(?:amaç|amacım|amacımız)(?![^\W_])(?!\s+(?:dışı|edin))")
YER_TUTUCU_RE = re.compile(r"\[(?:EKSİK|Eksik|eksik)\b[^\]\n]*\]")
TIRNAK_RE = re.compile(r'"[^"\n]*"|“[^”\n]*”|«[^»\n]*»|\[(?:EKSİK|Eksik|eksik)\b[^\]\n]*\]')

# Kural koduyla susturma yorumu
KAPATMA_RE = re.compile(
    r"<!--\s*denetle:\s*(kapat|aç|ac|sonraki-satır|sonraki-satir)((?:[\s,]+[A-Z]\d{1,2})*)\s*-->")

# İngilizce cümle tanıma: Türkçe harf yoksa ve bu kelimeler sıksa cümle İngilizcedir.
EN_KELIME = {
    "the", "and", "of", "to", "an", "is", "are", "was", "were", "that", "this", "these", "with",
    "for", "from", "by", "its", "or", "be", "as", "at", "which", "you", "your", "we", "our",
    "they", "their", "has", "have", "not", "will", "both", "then", "than", "into", "each", "when",
    "how", "what", "uses", "used", "also", "only", "any", "all", "more", "such", "it", "a",
}

# Süre bildiren "-dır" bildirme eki değildir: "yıllardır".
DIR_DISI = ("yıllardır", "aylardır", "günlerdir", "haftalardır", "saatlerdir", "sabahtır",
            "bugündür", "zamandır", "epeydir", "beridir", "kadır", "kudret")

SEVIYE_SIRA = {"HATA": 0, "UYARI": 1, "BİLGİ": 2}
KISA_CUMLE = 5        # açıklama ve yazışmada bu kadar ya da daha az kelime kısa sayılır
ORTALAMA_TABANI = 7   # açıklama ve yazışmada paragraf cümlelerinin en düşük ortalaması (C1)
TABAN_EN_AZ = 5       # ortalama tabanı en az bu kadar paragraf cümlesinde denetlenir


def sayi_yaz(x, basamak=1):
    return f"{x:.{basamak}f}".replace(".", ",")


def hece_say(kelime):
    n = sum(1 for c in kelime if c in UNLU)
    if n:
        return n
    # Ünlüsüz kelime: sayı ya da kısaltma (PLC). Kaba tahmin.
    rakam = len(re.findall(r"\d", kelime))
    if rakam:
        return min(rakam, 3)
    return max(1, len(re.sub(r"\W", "", kelime)))


def atesman_puani(hece_kelime, kelime_cumle):
    return max(0.0, min(100.0, 198.825 - 40.175 * hece_kelime - 2.610 * kelime_cumle))


# ---------------------------------------------------------------------------
# Sözlük
# ---------------------------------------------------------------------------

BOLUM_KODU = [
    ("eski", "K3"), ("şişkin", "C5"), ("yabancı", "K3"), ("belirsiz", "K5"),
    ("ascii", "H1"), ("ascıı", "H1"), ("kurum", "K1"), ("terim", "K1"),
]


def sozluk_oku(dosyalar):
    girdiler = []
    for dosya in dosyalar:
        satirlar = dosya_oku(dosya).splitlines()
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
                bolum = kucuk(s)  # "ASCII" burada "ascıı" olur; BOLUM_KODU ikisini de tanır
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
            if "yumuşak" in kucuk(notu):
                seviye = "BİLGİ"
            else:
                seviye = "HATA" if kod == "H1" else "UYARI"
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

def temizle(t):
    """Satır içi kodu ve bağlantıları tek kelimeye indirir. Yerine gelen kelime büyük harfle
    başlar; yoksa kodla başlayan cümle önceki cümleye eklenir."""
    t = re.sub(r"`[^`]*`", " Kod ", t)
    onceki = None
    while onceki != t:  # iç içe bağlantı: [![rozet](url)](url)
        onceki = t
        t = re.sub(r"!?\[([^\[\]]*)\]\([^()]*\)", r"\1", t)
    return re.sub(r"https?://\S+", " Bağlantı ", t)


def kalin_ortada_mi(t):
    """Satır başındaki kalın etiket dışında kalın yazı var mı?"""
    t = re.sub(r"`[^`]*`", " kod ", t)
    t = re.sub(r"^(?:(?:[-*+]|\d+[.)]|#{1,6}|>)\s+)*", "", t.strip())
    t = re.sub(r"^\*\*(?=\S).+?(?<=\S)\*\*", "", t)
    return bool(re.search(r"\*\*(?=\S).+?(?<=\S)\*\*", t))


def tablo_hucreleri(satir):
    satir = re.sub(r"^\||(?<!\\)\|$", "", temizle(satir).strip())
    return [h.strip().replace("\\|", "|") for h in re.split(r"(?<!\\)\|", satir)]


def bloklara_ayir(metin, alinti_dahil):
    """Metni bloklara ayırır. Blok: başlık, adım, madde, tablo hücresi ya da paragraf."""
    bloklar = []
    atlanan = {"kod": 0, "sözlük tablosu": 0, "alıntı": 0, "kapalı": 0}
    satir_bilgisi = []  # karakter denetimleri için (satır no, temiz metin, kalın ortada mı)
    kod_icinde = False
    on_bilgi = False
    kapali = False
    yorum = False
    onceki_tur = None
    tablo = None  # None: tablo dışı, "sozluk": atlanan tablo, "normal": denetlenen tablo

    for no, ham in enumerate(metin.split("\n"), 1):
        st = ham.strip()

        if no == 1 and st == "---":
            on_bilgi = True
            continue
        if on_bilgi:
            if st == "---":
                on_bilgi = False
            continue
        if kod_icinde or st.startswith(("```", "~~~")):
            if st.startswith(("```", "~~~")):
                kod_icinde = not kod_icinde
                atlanan["kod"] += 1
                onceki_tur = tablo = None
            continue
        if yorum:
            yorum = "-->" not in st
            continue
        m = re.match(r"<!--\s*denetle:\s*(kapat|aç|ac)\s*-->", st)
        if m:
            kapali = m.group(1) == "kapat"
            onceki_tur = tablo = None
            continue
        if st.startswith("<!--"):
            yorum = "-->" not in st
            continue
        if kapali:
            atlanan["kapalı"] += bool(st)
            continue
        if not st.startswith("|"):
            tablo = None
        if not st:
            onceki_tur = None
            continue
        if st.startswith("|"):
            onceki_tur = None
            hucreler = tablo_hucreleri(st)
            baslik_satiri = tablo is None
            if baslik_satiri:
                tablo = "sozluk" if kucuk(hucreler[0]).startswith(("kaçın", "eşanlamlı")) else "normal"
            if tablo == "sozluk":
                atlanan["sözlük tablosu"] += 1
                continue
            for h in hucreler:
                if not re.search(r"[^\W_]", h):  # ayırıcı satır, boş hücre, tek simge
                    continue
                kalin = kalin_ortada_mi(h)
                h = h.replace("**", "").replace("__", "")
                satir_bilgisi.append((no, h, kalin))
                bloklar.append({"tur": "baslik" if baslik_satiri else "hucre", "satirlar": [(no, h)]})
            continue
        if st.startswith(">"):
            if not alinti_dahil:
                atlanan["alıntı"] += 1
                onceki_tur = None
                continue
            st = st.lstrip(">").strip()
            if not st:
                continue

        t = temizle(st)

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

        t = t.replace("**", "").replace("__", "")
        satir_bilgisi.append((no, t, kalin_ortada_mi(st)))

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


def kisaltma_mi(once):
    """Noktadan önceki metin bir kısaltmayla mı bitiyor?"""
    kelimeler = once.split()
    if not kelimeler:
        return False
    son = re.sub(r"^\W+", "", kelimeler[-1])
    # "45 Nm." ya da "24 V." birimdir, kısaltma değildir: cümle burada biter.
    if len(kelimeler) > 1 and re.fullmatch(r"[±+-]?\d[\d.,]*", kelimeler[-2]) and son in SEMBOL_BIRIMLER:
        return False
    if NOKTALI_KISALTMA_RE.fullmatch(son):
        return True
    parcalar = kucuk(son).split(".")
    if all(p in KISALTMALAR for p in parcalar):
        return True
    return parcalar[-1] in BUYUK_KISALTMALAR and son[:1].isupper()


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
        if kisaltma_mi(once):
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


# Boşluksuz yazılan birimler (H5). Açı simgesi bitişik yazılır; "4K" gibi adlar birim değildir.
BITISIK_BIRIM_RE = re.compile(
    r"(?<![^\W_])\d+(?:[.,]\d+)*(?:"
    + "|".join(re.escape(b) for b in sorted(SEMBOL_BIRIMLER, key=len, reverse=True)
               if b not in ("°", "K", "€", "$", "₺"))
    + r")[²³]?(?![^\W_])"
)


ONDALIK_RE = re.compile(r"(?<![\w.])(?:\d+\.(?:\d{1,2}|\d{4,})|0\.\d{3})(?!\d|\.\d)")
# "11.30 ve 16.00'da", "09.30, 11.30 ya da 16.00'da": saatleri birbirine bağlayan parça
SAAT_BAGI_RE = re.compile(r"\s*,\s*|\s+(?:ve|veya|ya da|ile)\s+")
BIRIM_ARDINDAN_RE = re.compile(
    r"\s?(?:" + "|".join(re.escape(b) for b in sorted(SEMBOL_BIRIMLER, key=len, reverse=True)) + r")(?![^\W_])")


def saat_bicimi_mi(m):
    saat, _, dakika = m.group(0).partition(".")
    return len(dakika) == 2 and int(saat) <= 24 and int(dakika) <= 59


def saat_konumlari(t):
    """Satırdaki saatlerin başlangıç konumları. Bağlı saatlerden biri saatse hepsi saattir."""
    konumlar, dizi, onceki = set(), [], None

    def diziyi_kapat():
        if any(saat_mi(t, m) for m in dizi):
            konumlar.update(m.start() for m in dizi)

    for m in ONDALIK_RE.finditer(t):
        # Birim alan değer saat değildir: "saat 11.30, 3.50 mm"
        if not saat_bicimi_mi(m) or BIRIM_ARDINDAN_RE.match(t, m.end()):
            continue
        if onceki and not SAAT_BAGI_RE.fullmatch(t, onceki.end(), m.start()):
            diziyi_kapat()
            dizi = []
        dizi.append(m)
        onceki = m
    diziyi_kapat()
    return konumlar


def saat_mi(t, m):
    """TDK saati noktayla yazar: 08.30, saat 14.00. Saat ondalık sayı sayılmaz."""
    if not saat_bicimi_mi(m):
        return False
    once = t[max(0, m.start() - 6):m.start()].lower()
    sonra = t[m.end():m.end() + 8]
    return ("saat" in once or re.match(r"\s?[-–—]\s?\d{1,2}\.\d{2}", sonra) is not None
            or re.search(r"\d{1,2}\.\d{2}\s?[-–—]\s?$", once) is not None
            or re.match(r"\s?(?:'?[tTdD][ae]|'?[dt][ea]n|'?[ae]\b)", sonra) is not None)


def satir_denetle(rapor, satir_bilgisi, sapka_izin):
    for no, t, kalin_ortada in satir_bilgisi:
        for m in re.finditer(r"[^\W\d_]*[âîûÂÎÛ][^\W\d_]*", "" if sapka_izin else t):
            k = m.group(0)
            duz = k.translate(str.maketrans("âîûÂÎÛ", "aiuAIU"))
            rapor.ekle("HATA", "H2", no, k, f'Şapkalı harf. Yerine: "{duz}"')
        for m in re.finditer(r"(?<![^\W_])[a-zçğıöşü][^\W\d_]*[qwx][^\W\d_]*", t):
            if len(m.group(0)) > 1:
                rapor.ekle("UYARI", "H3", no, m.group(0),
                           "q, w, x Türkçe kelimede olmaz. Özel isim, kod ya da yerleşik terim değilse düzelt.")
        aralik = re.search(r"\d[\d.,:]*\s?[–—]\s?\d[\d.,:]*", t)
        if aralik:
            rapor.ekle("BİLGİ", "H6", no, aralik.group(0),
                       "Sayı aralığında kısa çizgi kullan: 10-20, 09.30-10.30.", (no, "H6a"))
        t_tire = re.sub(r"(\d)\s?[–—]\s?(\d)", r"\1-\2", t)
        tire = next((t_tire.find(x) for x in ("—", " – ", " -- ") if x in t_tire), -1)
        if tire >= 0:
            rapor.ekle("UYARI", "H6", no, t_tire[max(0, tire - 25):tire + 25].strip(),
                       "Uzun tire. Yerine nokta, virgül ya da iki nokta kullan.", (no, "H6"))
        kivrik = re.search("[“”„‘’]", t)
        if kivrik:
            rapor.ekle("BİLGİ", "H6", no, t[max(0, kivrik.start() - 20):kivrik.end() + 20].strip(),
                       "Kıvrık tırnak. Düz tırnak kullan.", (no, "H6t"))
        for m in re.finditer(r"\d\s*%(?!\s?\d)", t):
            rapor.ekle("BİLGİ", "H5", no, m.group(0), "Yüzde işareti sayının önüne gelir: %5.")
        saatler = saat_konumlari(t)
        for m in ONDALIK_RE.finditer(t):
            if m.start() in saatler:
                continue
            rapor.ekle("BİLGİ", "H5", no, m.group(0),
                       "Ondalık için virgül kullan: 3,5. Sürüm numarasıysa geç.")
        for m in BITISIK_BIRIM_RE.finditer(t):
            rapor.ekle("BİLGİ", "H5", no, m.group(0), "Sayı ile birim arasında boşluk bırak: 80 °C, 24 V.")
        for m in YER_TUTUCU_RE.finditer(t):
            rapor.ekle("UYARI", "B3", no, m.group(0),
                       "Yer tutucu kaldı. Eksik bilgiyi kullanıcıdan alıp yaz, sonra yer tutucuyu sil.")
        if re.search("[\U0001F300-\U0001FAFF☀-➿]", t):
            rapor.ekle("UYARI", "P5", no, kisa(t, 50), "Emoji ya da süs simgesi.", (no, "P5e"))
        if kalin_ortada:
            rapor.ekle("BİLGİ", "P5", no, kisa(t, 50),
                       "Cümle ortasında kalın yazı. Gerekli değilse kaldır.", (no, "P5k"))


def maskele(cumle):
    """Tırnak içini boşlukla değiştirir. Tırnak içi alıntı ya da örnek sayılır."""
    return TIRNAK_RE.sub(lambda m: " " * len(m.group(0)), cumle)


def cumle_uzunlugu(cumle):
    """Kelime sayısı. Tırnak içindeki her parça tek kelime sayılır."""
    return len(KELIME_RE.findall(maskele(cumle))) + len(TIRNAK_RE.findall(cumle))


def ingilizce_mi(cumle):
    """Türkçe harf içermeyen ve İngilizce bağlaç, edat, yardımcı fiil sık geçen cümle."""
    if re.search("[çğıöşüÇĞİÖŞÜ]", cumle):
        return False
    kelimeler = [w.lower() for w in re.findall(r"[A-Za-z']+", maskele(cumle))]
    if len(kelimeler) < 4:
        return False
    n = sum(w in EN_KELIME for w in kelimeler)
    return n >= 2 and n / len(kelimeler) >= 0.2


def kapatma_haritasi(metin):
    """Satır numarası -> susturulan kural kodları ("*" hepsi)."""
    harita = {}
    etkin = set()
    sonraki = None
    for no, ham in enumerate(metin.split("\n"), 1):
        m = KAPATMA_RE.search(ham)
        if m:
            komut = m.group(1)
            kodlar = set(re.findall(r"[A-Z]\d{1,2}", m.group(2)))
            if komut == "kapat":
                etkin |= kodlar  # kodsuz "kapat" bloğu bloklara_ayir atlar
            elif komut in ("aç", "ac"):
                etkin = etkin - kodlar if kodlar else set()
            else:
                sonraki = kodlar or {"*"}
            continue
        kapsam = set(etkin)
        if sonraki is not None and ham.strip():
            kapsam |= sonraki
            sonraki = None
        if kapsam:
            harita[no] = kapsam
    return harita


def son_ek_dir_mi(cumle):
    kelimeler = re.findall(r"[^\W\d_]+", kucuk(maskele(cumle)))
    if not kelimeler:
        return False
    son = kelimeler[-1]
    return bool(re.search(r"[dt][ıiuü]r(?:l[ae]r)?$", son)) and not son.endswith(DIR_DISI)


def acilis_denetle(rapor, blok_cumleleri):
    """Yazışmada selamdan sonraki ilk cümlenin amaç kalıbıyla başlayıp başlamadığına bakar (N1).

    Bir dosyada birden çok yazı olabilir. Her selam yeni bir açılış sayılır.
    """
    acilis = True
    for blok, cumleler in blok_cumleleri:
        if blok["tur"] == "baslik":
            continue
        for no, cumle in cumleler:
            kalan = kucuk(cumle)
            if KONU_RE.match(kalan):
                # Konu satırı ile selam arasında boş satır yoksa ikisi tek cümle görünür.
                selam = re.search(r"\s(?=(?:merhaba|selam|günaydın|iyi günler|sayın)(?![^\W_]))", kalan)
                if not selam:
                    continue
                kalan = kalan[selam.end():]
            m = SELAM_RE.match(kalan)
            if m:
                acilis = True
                kalan = kalan[m.end():]
            # "Ali Bey," gibi yalnız hitap olan satır açılışı bitirmez.
            if not kalan.strip() or kalan.rstrip().endswith(","):
                continue
            if acilis and AMAC_ACILIS_RE.match(kalan):
                rapor.ekle("UYARI", "N1", no, kisa(cumle),
                           "Yazı amaç kalıbıyla başlıyor. Doğrudan durumla ya da istekle başla. "
                           "Amaç gerekiyorsa cümlenin içinde geçsin.")
            acilis = False


def tekduzelik_denetle(rapor, cumleler, metin_turu=None):
    """Paragrafta art arda -dır ile biten ya da çok kısa cümleleri bulur (C11, C1).

    Açıklama ve yazışmada art arda üç kısa cümle (5 kelime ya da daha az) UYARI olur.
    Tür verilmezse art arda beş çok kısa cümle (4 kelime ya da daha az) BİLGİ olur.
    """
    def seri(kosul, en_az):
        bas = None
        uzunluk = 0
        for i, (no, cumle) in enumerate(cumleler + [(None, None)]):
            if cumle is not None and kosul(cumle):
                if bas is None:
                    bas = i
                uzunluk += 1
                continue
            if bas is not None and uzunluk >= en_az:
                yield cumleler[bas][0], cumleler[bas][1], uzunluk
            bas, uzunluk = None, 0

    for no, cumle, n in seri(son_ek_dir_mi, 3):
        rapor.ekle("BİLGİ", "C11", no, kisa(cumle),
                   f"Art arda {n} cümle -dır ile bitiyor. Bir kısmını geniş zamanla ya da -dır eki olmadan kur.")
    if metin_turu in ("aciklama", "yazisma"):
        seviye, kosul, en_az = "UYARI", (lambda c: cumle_uzunlugu(c) <= KISA_CUMLE), 3
    else:
        seviye, kosul, en_az = "BİLGİ", (lambda c: cumle_uzunlugu(c) < 5), 5
    for no, cumle, n in seri(kosul, en_az):
        rapor.ekle(seviye, "C1", no, kisa(cumle),
                   f"Art arda {n} çok kısa cümle. Metin telgraf gibi olmasın; bağlı bilgileri birleştir.")


def qwx_ozel_isimler(satir_bilgisi):
    """Cümle ortasında da büyük harfle yazılan q, w, x kelimeleri özel isimdir."""
    isimler = set()
    for _, t, _ in satir_bilgisi:
        isimler.update(re.findall(r"(?<=[^\W_] )[A-ZÇĞİÖŞÜ][a-zçğıöşüqwx]+", t))
    return isimler


def cumle_denetle(rapor, no, cumle, tur, sozluk, sinir, talimat_siniri, metin_turu, qwx_isimler):
    kelimeler = KELIME_RE.findall(cumle)
    maskeli = maskele(cumle)
    kucuk_cumle = kucuk(maskeli)
    maskeli_kelimeler = KELIME_RE.findall(maskeli)
    if metin_turu:
        talimat = metin_turu == "talimat" and tur != "baslik"
    else:
        talimat = tur == "adim"

    if tur != "baslik":
        limit = talimat_siniri if talimat else sinir
        uzunluk = cumle_uzunlugu(cumle)
        if uzunluk > limit:
            ad = "Talimat" if talimat else "Cümle"
            rapor.ekle("UYARI", "C1", no, kisa(cumle),
                       f"{ad} {uzunluk} kelime (sınır {limit}). Böl.")
        elif len(maskeli_kelimeler) >= 8:
            # Sınırı aşmayan ama yoğun cümle: uzun kelimeler, ek ve fiilimsi yığını.
            hece = sum(hece_say(k) for k in maskeli_kelimeler) / len(maskeli_kelimeler)
            puan = atesman_puani(hece, uzunluk)
            if puan < 30:
                rapor.ekle("UYARI", "C1", no, kisa(cumle),
                           f"Cümle yoğun ve çok zor (Ateşman {sayi_yaz(puan)}). "
                           "Kelimeler uzun; ek ve fiilimsi yığınını çöz.")

    if talimat:
        for m in re.finditer(SINIR_ONCE + r"[^\W\d_]*[ıiuü]n[ıiuü]z(?=\s*(?:[.,;:!]|$)|\s+(?:ve|veya|ya da)\s)", kucuk_cumle):
            rapor.ekle("UYARI", "T1", no, m.group(0), 'Resmi emir. "-ın" kullan: "sıkın", "kapatın".')
        for m in re.finditer(SINIR_ONCE + r"[^\W\d_]+m[ae]l[ıi](?:d[ıi]r(?:l[ae]r)?|s[ıi]n[ıi]z)" + SINIR_SONRA, kucuk_cumle):
            if m.group(0) not in MALI_ISIM:
                rapor.ekle("UYARI", "T1", no, m.group(0), 'Talimatta emir kipi kullan: "kapatılmalıdır" yerine "kapatın".')

    m = re.match(r"\W*([A-ZÇĞİÖŞÜQWX][a-zçğıöşü]+)(?![^\W_]|-)", maskeli)
    if m and re.search("[qwxQWX]", m.group(1)) and m.group(1) not in qwx_isimler \
            and kucuk(m.group(1)) not in YERLESIK_QWX:
        rapor.ekle("BİLGİ", "H3", no, m.group(1), "q, w, x Türkçe kelimede olmaz. Özel isim ya da markaysa geç.")

    # Uzun eşleşmenin içinde kalan kısa eşleşme yazılmaz: "en son teknoloji" varken "son teknoloji".
    # Eşitlikte daha ciddi bulgu, sonra ek sözlük önce gelir.
    eslesmeler = [(m.start(), m.end(), sira, g) for sira, g in enumerate(sozluk)
                  for m in g["desen"].finditer(kucuk_cumle)]
    eslesmeler.sort(key=lambda e: (e[0] - e[1], SEVIYE_SIRA[e[3]["seviye"]], -e[2]))
    dolu = []
    for bas, son, _, g in eslesmeler:
        if any(b <= bas and son <= s for b, s in dolu):
            continue
        dolu.append((bas, son))
        if g["kod"] == "T1" and metin_turu in ("aciklama", "yazisma"):
            continue
        seviye, mesaj = g["seviye"], (f'Yerine: {g["yerine"]}' if g["yerine"] else "Kaçın.")
        # "tarafından" Türkçenin kendi yapısıdır. Açıklamada işi yapan önemliyse kalabilir (C3).
        if g["kod"] == "C3" and metin_turu in ("aciklama", "yazisma") and seviye == "UYARI":
            seviye, mesaj = "BİLGİ", mesaj.rstrip(".") + ". İşi yapan gerçekten önemliyse kalabilir."
        rapor.ekle(seviye, g["kod"], no, kucuk_cumle[bas:son], mesaj, (no, cumle, bas, "sozluk"))

    # Tırnak maskesi boşluk bırakır; virgül denetimi tırnaklı metinde yapılır.
    tirnakli = kucuk(cumle)
    for m in re.finditer(r",\s*(?:ve|veya|yahut)\s", tirnakli):
        if any(t.start() <= m.start() < t.end() for t in TIRNAK_RE.finditer(tirnakli)):
            continue
        rapor.ekle("UYARI", "H7", no, tirnakli[max(0, m.start() - 15):m.end() + 10].strip(),
                   "TDK: ve, veya, yahut önünde virgül olmaz.", (no, cumle, m.start(), "H7"))

    for m in re.finditer(SINIR_ONCE + r"[^\W\d_]+(?:mekte|makta)(?:dır|dir|dırlar|dirler|yız|yiz|yım|yim|sınız|siniz|ydı|ydi)?" + SINIR_SONRA, kucuk_cumle):
        if MEKTE_ISIM_RE.fullmatch(m.group(0)) or any(b <= m.start() and m.end() <= s for b, s in dolu):
            continue
        rapor.ekle("UYARI", "C4", no, m.group(0),
                   'Bürokratik kip. Geniş zaman ya da şimdiki zaman kullan: "toplar", "topluyor".',
                   (no, cumle, m.start(), "sozluk"))
    for m in re.finditer(SINIR_ONCE + r"[^\W\d_]+(?:mıştır|miştir|muştur|müştür)" + SINIR_SONRA, kucuk_cumle):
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


def denetle(metin, sozluk, sinir=20, talimat_siniri=15, alinti_dahil=False, metin_turu=None, sapka_izin=False):
    metin = unicodedata.normalize("NFC", metin)
    rapor = Rapor()
    bloklar, satir_bilgisi, atlanan = bloklara_ayir(metin, alinti_dahil)
    kapatma = kapatma_haritasi(metin)

    # İngilizce cümleleri ayır. Bloğun bütün cümleleri İngilizceyse satırları da denetlenmez.
    blok_cumleleri = []
    ingilizce_satirlar = set()
    atlanan["İngilizce cümle"] = 0
    for blok in bloklar:
        tum = cumlelere_ayir(blok)
        turkce = [(no, c) for no, c in tum if blok["tur"] == "baslik" or not ingilizce_mi(c)]
        atlanan["İngilizce cümle"] += len(tum) - len(turkce)
        if tum and not turkce:
            ingilizce_satirlar.update(no for no, _ in blok["satirlar"])
        blok_cumleleri.append((blok, turkce))

    satir_denetle(rapor, [s for s in satir_bilgisi if s[0] not in ingilizce_satirlar], sapka_izin)
    qwx_isimler = qwx_ozel_isimler(satir_bilgisi)

    toplam_kelime = toplam_hece = toplam_uzunluk = cumle_sayisi = 0
    en_uzun = (0, 0, "")
    paragraf_uzunluklari = []  # (satır, kelime): telgraf metni bulmak için (C1)
    for blok, cumleler in blok_cumleleri:
        if blok["tur"] == "paragraf" and len(cumleler) > 6:
            rapor.ekle("UYARI", "P2", blok["satirlar"][0][0], kisa(cumleler[0][1], 50),
                       f"Paragraf {len(cumleler)} cümle (sınır 6). Böl.")
        # Uyarı paragrafı kısa komut ister (U2), telgraf tabanına girmez.
        uyari_paragrafi = bool(cumleler) and bool(UYARI_BASI_RE.match(cumleler[0][1]))
        if blok["tur"] == "paragraf" and metin_turu != "talimat" and not uyari_paragrafi:
            tekduzelik_denetle(rapor, cumleler, metin_turu)
        for no, cumle in cumleler:
            kelimeler = cumle_denetle(rapor, no, cumle, blok["tur"], sozluk, sinir, talimat_siniri,
                                      metin_turu, qwx_isimler)
            sm = SUCLAYICI_SORU_RE.search(maskele(cumle)) if metin_turu in ("aciklama", "yazisma") else None
            if sm and not kucuk(sm.group("fiil")).startswith(SUCLAYICI_DISI_KOK):
                rapor.ekle("UYARI", "N2", no, kisa(cumle),
                           'Soru suçlama gibi okunabilir. Engeli sor: "... zorlaştıran bir şey var mı?"')
            if blok["tur"] == "baslik" or not kelimeler:
                continue
            uzunluk = cumle_uzunlugu(cumle)
            if uzunluk > en_uzun[0]:
                en_uzun = (uzunluk, no, cumle)
            if blok["tur"] == "hucre":  # tek kelimelik hücreler ortalamayı bozar
                continue
            # Selam ve kapanış ("Merhaba,", "Teşekkürler") noktalama ile bitmez, ortalamaya girmez.
            if blok["tur"] == "paragraf" and not uyari_paragrafi and re.search(r"[.!?][\"'”’)\]]*\s*$", cumle):
                paragraf_uzunluklari.append((no, uzunluk))
            cumle_sayisi += 1
            toplam_kelime += len(kelimeler)
            toplam_uzunluk += uzunluk
            toplam_hece += sum(hece_say(k) for k in kelimeler)

    if metin_turu == "yazisma":
        acilis_denetle(rapor, blok_cumleleri)

    # Talimat adımı ve madde dışındaki düz yazı telgraf gibi kesilmiş mi? (C1)
    if metin_turu != "talimat" and len(paragraf_uzunluklari) >= TABAN_EN_AZ:
        ortalama = sum(u for _, u in paragraf_uzunluklari) / len(paragraf_uzunluklari)
        if ortalama < ORTALAMA_TABANI:
            seviye = "UYARI" if metin_turu in ("aciklama", "yazisma") else "BİLGİ"
            rapor.ekle(seviye, "C1", paragraf_uzunluklari[0][0], f"ortalama {sayi_yaz(ortalama)} kelime",
                       f"Düz yazı cümleleri çok kısa (en az {ORTALAMA_TABANI} olsun). "
                       "Bağlı bilgileri \"ve\", \"çünkü\", \"bu yüzden\" ile birleştir.")

    atesman = None
    if cumle_sayisi:
        atesman = atesman_puani(toplam_hece / toplam_kelime, toplam_uzunluk / cumle_sayisi)

    # Kural koduyla susturulan bulgular raporda yer almaz, sayıları özette görünür.
    susturulan = 0
    kalan = []
    for b in rapor.bulgular:
        kapsam = kapatma.get(b["satir"], ())
        if "*" in kapsam or b["kod"] in kapsam:
            susturulan += 1
        else:
            kalan.append(b)
    rapor.bulgular = kalan
    rapor.bulgular.sort(key=lambda b: (b["satir"], SEVIYE_SIRA[b["seviye"]], b["kod"]))
    return {
        "ozet": {
            "cumle": cumle_sayisi,
            "kelime": toplam_kelime,
            "ortalama_kelime": (toplam_uzunluk / cumle_sayisi) if cumle_sayisi else 0,
            "paragraf_ortalama": (sum(u for _, u in paragraf_uzunluklari) / len(paragraf_uzunluklari))
            if paragraf_uzunluklari else None,
            "hece_kelime": (toplam_hece / toplam_kelime) if toplam_kelime else 0,
            "en_uzun": {"kelime": en_uzun[0], "satir": en_uzun[1], "cumle": kisa(en_uzun[2])},
            "atesman": atesman,
            "duzey": duzey(atesman),
            "atlanan": atlanan,
            "susturulan": susturulan,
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
        print("Denetlenmeyen: " + ", ".join(f"{k} {v}" for k, v in atl.items()))
    if o["susturulan"]:
        print(f"Yorumla susturulan bulgu: {o['susturulan']}")
    if sonuc["bulgular"]:
        print()
    for b in sonuc["bulgular"]:
        print(f"[{b['seviye']}] {b['kod']} satır {b['satir']}: \"{b['alinti']}\"  {b['mesaj']}")


def main():
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    utf8_ayarla()
    ap = argparse.ArgumentParser(description="Sade Türkçe denetimi")
    ap.add_argument("dosya", nargs="+", help='Denetlenecek dosya(lar). Standart girdi için "-"')
    ap.add_argument("--json", action="store_true",
                    help="JSON çıktı ver (birden çok dosyada liste)")
    ap.add_argument("--tur", choices=("talimat", "aciklama", "yazisma"),
                    help="Metin türü. talimat: tüm cümleler talimat sınırına ve T1'e girer. "
                         "aciklama, yazisma: numaralı maddeler de açıklama sayılır. "
                         "Verilmezse yalnız numaralı adımlar talimattır")
    ap.add_argument("--fail-on", choices=("hata", "uyari"), default="hata",
                    help="Hangi bulguda 1 ile çıksın (hata)")
    ap.add_argument("--sapka-izin", action="store_true", help="Şapkalı harfe (H2) izin ver")
    ap.add_argument("--sinir", type=int, default=20, help="Açıklama cümlesi kelime sınırı (20)")
    ap.add_argument("--talimat-siniri", type=int, default=15, help="Talimat cümlesi kelime sınırı (15)")
    ap.add_argument("--alinti", action="store_true", help='Alıntı satırlarını (">") da denetle')
    ap.add_argument("--sozluk", action="append", default=[], help="Ek sözlük dosyası (md)")
    args = ap.parse_args()

    sozluk = sozluk_oku([REF_DIR / ad for ad in KURAL_DOSYALARI] + args.sozluk)
    metinler = [("standart girdi" if yol == "-" else yol, dosya_oku(yol)) for yol in args.dosya]
    sonuclar = [(ad, denetle(metin, sozluk, args.sinir, args.talimat_siniri, args.alinti,
                             args.tur, args.sapka_izin)) for ad, metin in metinler]

    if args.json:
        veri = [{"dosya": ad, **sonuc} for ad, sonuc in sonuclar]
        print(json.dumps(veri if len(veri) > 1 else veri[0], ensure_ascii=False, indent=2))
    else:
        for sira, (ad, sonuc) in enumerate(sonuclar):
            if sira:
                print()
            yazdir(ad, sonuc)
    kiran = ("HATA", "UYARI") if args.fail_on == "uyari" else ("HATA",)
    sys.exit(1 if any(sonuc["ozet"]["sayilar"][s] for _, sonuc in sonuclar for s in kiran) else 0)


if __name__ == "__main__":
    main()
