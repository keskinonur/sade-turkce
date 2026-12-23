#!/usr/bin/env python3
"""Terim ve bilgi çıkarma. Kaynak ile sade metni karşılaştırma.

Kullanım:
    python3 cikar.py kaynak.md
        Aday terimleri ve korunacak bilgileri Markdown olarak yazar.
    python3 cikar.py bolum1.md bolum2.md bolum3.md
        Birden çok belgeyi birlikte tarar (büyük iş).
    python3 cikar.py kaynak.md --karsilastir sade.md
        Kaynaktaki sayı, birim, kısaltma, özel isim ve uyarılar sade metinde var mı?
        Sade metinde kaynakta olmayan bir değer var mı?

Betik aday listesi verir, karar vermez. Terim seçimini insan ya da ajan yapar.
Eşanlamlı grupları ../references/sozluk.md içindeki "Eşanlamlı" tablosundan okunur.
Yalnız Python 3 standart kütüphanesini kullanır.
Karşılaştırmada eksik değer, birim farkı ya da eksik uyarı varsa 1 ile çıkar.
Dosya okunamazsa 2 ile çıkar.
"""

import argparse
import re
import signal
import sys
import unicodedata
from collections import Counter, defaultdict, namedtuple
from pathlib import Path

from ortak import REF_DIR, SEMBOL_BIRIMLER, dosya_oku, kucuk, utf8_ayarla

BUYUK = "A-ZÇĞİÖŞÜ"
KUCUK = "a-zçğıöşü"
# En ciddi seviye başta
UYARI_SEVIYELERI = ("TEHLİKE", "UYARI", "DİKKAT", "ÖNEMLİ", "NOT")

# --- Birimler -------------------------------------------------------------
# Uzun kelime birimleri her eki alır: "12 dakikadır", "20.000 vuruşta".
UZUN_BIRIMLER = (
    "milimetre", "santimetre", "kilometre", "metre", "mikron", "kilogram", "gram", "litre",
    "dakika", "saniye", "saat", "hafta", "vuruş", "adet", "tane", "devir", "derece",
    "volt", "amper", "watt", "newton",
)
# Kısa kelime birimlerinde yalnız bilinen ekler aranır. Yoksa "2 turuncu" ve "5 yıldız" da birim olur.
KISA_BIRIMLER = ("gün", "ay", "yıl", "tur", "kez", "kere", "defa", "ton")
_KISA_EK = (r"(?:l[ae]r|l[ıiuü][kğ]|s[ıiuü]z)?"
            r"(?:[ıiuü](?:n(?:[dt]?[ae]n?)?)?|[dt][ae]n?(?:ki)?|[dt][ıiuü]r|[ae]|l[ae])?")


def _secenek(liste):
    return "|".join(re.escape(b) for b in sorted(liste, key=len, reverse=True))


_SEMBOL = rf"(?:{_secenek(SEMBOL_BIRIMLER)})[²³]?"
BIRIM_RE = re.compile(
    rf"\s?(?:(?P<sembol>{_SEMBOL}(?:/{_SEMBOL})?)(?![^\W_])"
    rf"|(?P<uzun>{_secenek(UZUN_BIRIMLER)})[^\W\d_]*"
    rf"|(?P<kisa>{_secenek(KISA_BIRIMLER)}){_KISA_EK}(?![^\W_]))"
)
YUZDE_SONDA_RE = re.compile(r"\s?%(?!\s?\d)")
# Aynı birimin farklı yazımları tek biçime çevrilir: "12 dakika" ile "12 dk" aynıdır.
BIRIM_KANONIK = {
    "milimetre": "mm", "santimetre": "cm", "kilometre": "km", "metre": "m", "mikron": "µm",
    "μm": "µm", "kilogram": "kg", "gram": "g", "litre": "L", "l": "L", "lt": "L", "mL": "ml",
    "dakika": "dk", "saniye": "sn", "s": "sn", "h": "saat", "volt": "V", "amper": "A",
    "watt": "W", "newton": "N", "kere": "kez", "defa": "kez", "tane": "adet", "lx": "lux",
    "rpm": "d/dk", "dev/dk": "d/dk", "devir/dk": "d/dk", "devir/dakika": "d/dk", "kB": "KB",
    "€": "EUR", "$": "USD", "₺": "TL", "min": "dk", "gr": "g", "Kw": "kW",
}
# Düşmesi bilgi kaybı sayılmayan birimler: "5 adet vuruş" yerine "5 vuruş" yazılabilir.
SAYAC_BIRIMLER = {"adet"}
SAYILAN_BIRIMLER = {"vuruş", "tur", "kez"}
# Birbirinin yerine geçebilen birimler
UYUMLU_BIRIMLER = {frozenset(("derece", "°")), frozenset(("derece", "°C"))}

# Tek haneli sayıyı teknik bilgiye çeviren isimler: "Hat 3", "Vana 4". "Adım" yok,
# çünkü sadeleştirmede adım numarası değişebilir.
ETIKET_ISIMLERI = set("""
hat faz vana tip bölüm madde şekil tablo seviye kademe konum pozisyon istasyon hücre makine pres
robot sensör motor pompa silo tank kanal giriş çıkış kart modül eksen bölge alan kat kapı depo
vardiya grup sınıf rev revizyon sürüm versiyon no numara kalıp program mod reçete parti lot
blok konveyör dolap pano düğme valf röle port aşama zon operasyon fırın kazan seri numune kod
nozul palet raf kol ünite cihaz
""".split())

YARDIMCI_FIIL = ("edil", "eder", "edin", "etme", "ediy", "yapıl", "yapma", "olur", "olma",
                 "olar", "olan", "gerek", "sağla", "gerçekleş")
# Eksi işareti, aralık tiresi değilse sayıya aittir: "-20 °C" eksi, "10-20 °C" aralık.
SAYI_RE = re.compile(
    r"(?:(?:±|\+/-)\s?|(?<![\w.,°)\]])(?<!\d )(?<!\d%)(?<!\d %)[-−–](?=\d))?"
    r"(?:(?<![^\W_])|(?<=\d[xX]))\d+(?:[.,]\d+)*"
)
ARALIK_RE = re.compile(r"\s?(?:[-–—…]|\.{2,3}|ile|ila)\s?")
# Gün ve ay adı bir tarihtir: "2 Şubat", "30 Ocak'ta". Ay adı birim gibi saklanır, böylece
# "2 Şubat" yerine "2 Mart" yazılırsa fark görünür. Ek kesmeyle ya da bitişik gelebilir:
# "2 Şubat'ta", "15 ocakta". "ocak", "ekim" ve "aralık" küçük harfle başka anlama da gelir
# ("4 ocak var", "10 aralığında"): bunlar küçük harfle yalnız -ta/-da/-tan/-dan ekiyle ya da
# ardından yıl gelince ay sayılır.
AYLAR = ("ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim",
         "kasım", "aralık")
AY_YUMUSAK = {"ocağ": "ocak", "aralığ": "aralık"}
AY_EKLERI = {"", "ta", "te", "da", "de", "tan", "ten", "dan", "den", "a", "e", "ya", "ye", "ı", "i", "u", "ü",
             "yı", "yi", "ın", "in", "un", "ün", "nın", "nin", "dır", "dir", "tır", "tir", "dır", "la", "le"}
AY_ZAMAN_EKLERI = {"ta", "te", "da", "de", "tan", "ten", "dan", "den"}
AY_BELIRSIZ = ("ocak", "ekim", "aralık")
AY_RE = re.compile(r"\s+([^\W\d_]+)(?:['’]([^\W\d_]+))?(?![^\W\d_])")
KISALTMA_RE = re.compile(rf"(?<![^\W_])[{BUYUK}][{BUYUK}0-9]+(?:[-/][{BUYUK}0-9]+)*(?![^\W_])")
OZEL_ISIM_RE = re.compile(rf"(?<=[^\s.!?:;(\"“]\s)[{BUYUK}][{KUCUK}]+(?:['’][{KUCUK}]+)?")
ROMEN_RE = re.compile(r"[IVXLC]+")
# Bölüm numarası ve bölüm atfı değer değildir: "4.1 Depolama", "4.1 ve 4.2 maddelerinde".
# Satır başındaki "N.N" yalnız büyük harfle başlayan bir başlık izlerse bölüm numarasıdır:
# "14.30 itibarıyla", "0.5 ile 1.5 bar", "15.03 tarihinde" birer değerdir.
BOLUM_NO_RE = re.compile(rf"^\d{{1,2}}(?:\.\d{{1,2}})+\.?(?:\s+(?=[{BUYUK}])|[^\W\d_]-?\)\s*)")
# Atıf, ek almış "madde" ya da "bölüm" ister: "4.1 maddesinde". "2.5 kısım A" bir orandır.
BOLUM_ATIF_RE = re.compile(r"(?:\s*(?:,|ve|ile|veya|-|–)\s*\d{1,2}(?:\.\d{1,2})+)*\.?\s+(?:madde|bölüm)[^\W\d_]+",
                           re.I)
# Belge ve parça kodu tek bir değerdir: "ÖRN-07-02", "KX-200", "Loctite-243".
KOD_RE = re.compile(r"(?<![^\W_])[^\W\d_]+(?:-[^\W_]+)*-\d[^\W_]*(?:-[^\W_]+)*")

# ---------------------------------------------------------------------------
# Anlam işaretleri: olumsuzluk, zorunluluk, olasılık (B kuralları)
# Sadeleştirmede bunların sayısı değişirse anlam değişmiş olabilir.
# ---------------------------------------------------------------------------

# Fiil olumsuzluğu: açmayın, açmaz, açmadı, açmamış, açmayacak, açmamalı, açmaması, açmayan,
# açmıyor. "-madan önce" ve "-maksızın" sayılmaz: sadeleştirmede doğal olarak değişebilirler.
OLUMSUZ_EK_RE = re.compile(
    r"^[^\W\d_]{2,}m[ae](?:y[ıi]n(?:[ıi]z)?|y[ıi]z|z(?:l[ae]r|s[ae]\w*|d[ıi])?|d[ıi](?!r)\w*|m[ıi]ş\w*|"
    r"y[ae]c[ae][kğ]\w*|m[ae]l[ıi]\w*|m[ae]s[ıi]\w*|m[ae][kğ]\w*|y[ae]n\w*)$"
    r"|^[^\W\d_]{2,}m[ıiuü]yor\w*$")
# "Kullanma.", "Binme." gibi tekil olumsuz emir yalnız noktayla biten cümlenin son kelimesiyse
# sayılır. Başlıktaki ya da cümle içindeki "depolama", "taşıma" isimdir.
OLUMSUZ_EMIR_RE = re.compile(r"^[^\W\d_]{2,}m[ae]$")
OLUMSUZ_EMIR_DISI = {"kelime", "kademe", "şartname", "öneme", "sisteme", "probleme"}
# "kaynak sonrası taşlama" bir işlemin adıdır, emir değildir. "ile", "için" ve "sırasında" bu listeye
# girmez: "Yükü tek çatal ile kaldırma.", "Çalışma sırasında dokunma." yasaktır.
OLUMSUZ_EMIR_ONCESI_DISI = {"sonrası", "öncesi"}
OLUMSUZ_KELIME = {"değil", "değildir", "değiller", "değilse", "yok", "yoktur", "hiç", "hiçbir",
                  "hiçbiri", "asla"}
# Emir olumsuzluğu ve yasak: soru indirimi bunların kaybını hiçbir zaman örtmez.
OLUMSUZ_EMIR_EK_RE = re.compile(r"^[^\W\d_]{2,}m[ae]y[ıi]n(?:[ıi]z)?$")
OLUMSUZ_ONEK = ("yasak",)
# "Sadece X değil, aynı zamanda Y" bir yapay zeka kalıbıdır (Y1). Silinmesi anlam kaybı değildir.
Y1_DEGIL_RE = (
    re.compile(r"((?:sadece|yalnızca|salt)\s.{0,80}?\s)değil"),
    re.compile(r"değil(\s*[,;]\s*(?:aynı zamanda|bilakis|tam tersine))"),
)

ZORUNLU_EK_RE = re.compile(r"^[^\W\d_]+m[ae]l[ıi](?:d[ıi]r|s[ıi]n[ıi]z|y[ıi]z)?$")
ZORUNLU_DISI = {"temeli", "temelidir", "emeli", "emelidir", "ameli"}
ZORUNLU_ONEK = ("gerek", "zorunlu", "mecbur")
ZORUNLU_KELIME = {"şart", "şarttır", "mutlaka", "kesinlikle"}
# Cümle sonundaki "-ın / -yın / -ınız" emir kipi de zorunluluktur: "yapılmalıdır" ile "yapın" eşittir.
EMIR_RE = re.compile(r"^[^\W\d_]{2,}y?[ıiuü]n(?:[ıiuü]z)?$")
# "görebilirsiniz", "yapıyorsunuz" emir değildir. "basınız", "kesiniz" emirdir.
BILDIRME_2COGUL_RE = re.compile(r"(?:[aeıiuü]r|yor|c[ae]k|m[ıiuü]ş)s[ıiuü]n[ıiuü]z$")
EMIR_DISI = {"için", "bütün", "ürün", "metin", "zemin", "derin", "kalın", "keskin", "sakin",
             "tahmin", "temin", "yemin", "zeytin", "engin", "ilkin", "beyin", "sonun",
             "yakın", "akın", "kadın", "altın", "satın", "dün", "gün"}

IHTIMAL_EK_RE = re.compile(r"^[^\W\d_]{2,}[ae]bil[^\W\d_]*$")
IHTIMAL_ONEK = ("olası", "muhtemel", "yaklaşık", "genellikle", "çoğunlukla", "tahmin", "civarında")
IHTIMAL_KELIME = {"belki", "görünüyor", "görünmektedir"}

# Birinci çoğul şahıs: "-acağız", "-ıyoruz", "-dık", "-ırız", "-ımız", "biz". Kaynakta yoksa sade
# metin bir özne uydurmuş olabilir: "paylaşılacaktır" yerine "paylaşacağız" (B4).
# "-tık" yalnız ünsüzden sonra sayılır: "betik", "otomatik" sayılmaz. Son iki ünlüsü uyumsuz kelime
# alıntıdır: "plastik", "optik", "taktik" sayılmaz.
BIRINCI_COGUL_RE = re.compile(
    r"^[^\W\d_]+(?:[ae]c[ae][ğk][ıi]z|[ıiuü]?yor[uü]z|[aeıioöuülmnrvyzbcdgğj]d[ıiuü]k"
    r"|[çfhkpsşt]t[ıiuü]k|[aeıioöuü]r[ıiuü]z|m[ae]l[ıi]y[ıi]z"
    r"|[aeıioöuü]m[ıiuü]z(?:[ıiuü]n?|[ae]|[dt][ae]n?|l[ae]|[ıiuü]n[dt][ae]n?|[ıiuü]n[ae])?)$")
BIRINCI_COGUL_KELIME = {"biz", "bizim", "bize", "bizi", "bizde", "bizden", "bizce", "bizimle"}
BIRINCI_COGUL_DISI = {"artık", "sandık", "fındık", "sadık", "sidik", "lojistik", "istatistik", "mistik"}
BIRINCI_COGUL_DISI_ONEK = ("temiz", "günümüz", "optimiz", "minimiz", "maksimiz", "customiz")
KALIN_UNLU, INCE_UNLU = set("aıou"), set("eiöü")
# Ekteki dar ünlü önceki ünlüye uyar: a/ı→ı, e/i→i, o/u→u, ö/ü→ü. "makbuz" bu yüzden ek değildir.
DAR_UNLU = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "i": "i", "ö": "ü", "ü": "ü"}
# "-DIk" hem "yaptık" (biz) hem "beklenmedik olay" (sıfat-fiil) olabilir. Fiil cümlenin sonunda
# ya da bağlaçtan veya virgülden önce gelir.
DIK_RE = re.compile(r"[dt][ıiuü]k$")
DIK_SONRASI = {",", "ve", "ama", "fakat", "ancak", "çünkü", "ki", "de", "da", "ya", "yani"}


def birinci_cogul_mu(w):
    if w in BIRINCI_COGUL_KELIME:
        return True
    if w in BIRINCI_COGUL_DISI or w.startswith(BIRINCI_COGUL_DISI_ONEK) or not BIRINCI_COGUL_RE.match(w):
        return False
    unlu = [h for h in w if h in KALIN_UNLU or h in INCE_UNLU]
    if len(unlu) < 2:
        return False
    if unlu[-1] in "ıiuü" and DAR_UNLU[unlu[-2]] != unlu[-1]:
        return False
    return (unlu[-2] in KALIN_UNLU) == (unlu[-1] in KALIN_UNLU)

YER_TUTUCU_RE = re.compile(r"\[(?:EKSİK|Eksik|eksik)\b[^\]\n]*\]")


def anlam_isaretleri(t):
    """Satırdaki olumsuzluk, zorunluluk, olasılık ve birinci çoğul şahıs kelimelerini döndürür.
    "olumsuz soru", olumsuzluğun soru cümlesindeki kısmıdır (N2 ile engel sorusuna dönebilir)."""
    k = kucuk(t)
    for desen in Y1_DEGIL_RE:
        k = desen.sub(lambda m: m.group(1), k)
    bulunan = {"olumsuzluk": [], "olumsuz soru": [], "olumsuz emir": [], "zorunluluk": [], "olasılık": [],
               "birinci çoğul": []}
    # Cümle sonu: noktalama, ardından kapanan tırnak ya da parantez, sonra boşluk. "2.5" ve "vb.)"
    # içindeki nokta cümleyi bölmez, ama cümlenin içinde kalır.
    for cm in re.finditer(r"((?:[^.!?;]|[.!?;](?![\"'”’)\]]*(?:\s|$)))*)([.!?;][\"'”’)\]]*(?=\s|$)|$)", k):
        # Nokta kelimeye bitişik olmalı: tablo ayracı " . " cümle sonu değildir.
        cumle = cm.group(1)
        noktali = cm.group(2)[:1] in (".", "!", ";") and cumle[-1:].strip() != ""
        soru = cm.group(2)[:1] == "?"
        jetonlar = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?|,", cumle)
        kelimeler = [kok(w) for w in jetonlar if w != ","]
        sonrakiler = [jetonlar[j + 1] if j + 1 < len(jetonlar) else None
                      for j, w in enumerate(jetonlar) if w != ","]
        unlemli = cm.group(2)[:1] == "!"
        for i, w in enumerate(kelimeler):
            son = i == len(kelimeler) - 1
            # Tekil olumsuz emir: "Asansöre binme.", "Dokunma!". Tek kelime yalnız ünlemle sayılır.
            tekil_emir = (son and noktali and OLUMSUZ_EMIR_RE.match(w) and w not in OLUMSUZ_EMIR_DISI
                          and (len(kelimeler) >= 2 or unlemli) and ":" not in cumle
                          and (i == 0 or kelimeler[i - 1] not in OLUMSUZ_EMIR_ONCESI_DISI))
            if (w in OLUMSUZ_KELIME or w.startswith(OLUMSUZ_ONEK) or OLUMSUZ_EK_RE.match(w) or tekil_emir
                    or (w == "yoksa" and not soru)):  # "A mı yoksa B mi?" bağlaçtır
                bulunan["olumsuzluk"].append(w)
                if soru:
                    bulunan["olumsuz soru"].append(w)
                elif tekil_emir or w.startswith(OLUMSUZ_ONEK) or OLUMSUZ_EMIR_EK_RE.match(w):
                    bulunan["olumsuz emir"].append(w)
            if (w in ZORUNLU_KELIME or w.startswith(ZORUNLU_ONEK)
                    or (ZORUNLU_EK_RE.match(w) and w not in ZORUNLU_DISI)
                    or (son and EMIR_RE.match(w) and w not in EMIR_DISI and not BILDIRME_2COGUL_RE.search(w))):
                bulunan["zorunluluk"].append(w)
            if w in IHTIMAL_KELIME or w.startswith(IHTIMAL_ONEK) or IHTIMAL_EK_RE.match(w):
                bulunan["olasılık"].append(w)
            if birinci_cogul_mu(w) and (w in BIRINCI_COGUL_KELIME or not DIK_RE.search(w)
                                        or sonrakiler[i] is None or kucuk(sonrakiler[i]) in DIK_SONRASI):
                bulunan["birinci çoğul"].append(w)
    return bulunan

DURAK = set("""
ve ile bir bu şu o da de için gibi daha çok en ya veya ama ancak sonra önce her olan
olarak kadar göre ise mi mı mu mü ki ne değil var yok tüm bütün bunu bunun buna şunu
olur olmalı olabilir yapın edin her iki ayrıca yine hem sadece yalnız kez şekilde
""".split())


Deger = namedtuple("Deger", "kanonik birim etiket goster yer baglam onemli")


def kok(kelime):
    """Kesme işaretinden sonraki eki atar."""
    return re.split(r"['’]", kelime)[0]


def sayi_kanonik(sayi):
    isaret = ""
    if sayi.startswith(("±", "+/-")):
        isaret = "±"
    elif sayi[0] in "-−–":
        isaret = "-"
    s = re.sub(r"^\D+", "", sayi)
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?", s):  # 1.200 ya da 1.250,50
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})+\.\d+", s):  # 1,250.50
        s = s.replace(",", "")
    if re.fullmatch(r"\d+[.,]\d+", s):  # 3,5 ya da 3.5 ondalık
        s = s.replace(",", ".").rstrip("0").rstrip(".")
    return isaret + s


def birim_kanonik(ham):
    if ham in BIRIM_KANONIK:
        return BIRIM_KANONIK[ham]
    return "/".join(BIRIM_KANONIK.get(p, p) for p in ham.split("/")) if ham != "d/dk" else ham


def etiket_bul(t, bas, son):
    """Sayının bağlı olduğu teknik ismi döndürür: "Hat 3" -> "hat", "0 konumu" -> "konum"."""
    m = re.search(r"([^\W\d_]+)(?:\s+(?:no|numara)[.:]?)?[\s-]$", t[:bas])
    if m:
        kelime = m.group(1)
        if kucuk(kelime) in ETIKET_ISIMLERI:
            return kucuk(kelime)
        # Cümle ortasında büyük harfle yazılan isim: "... Reaktör 2 ..."
        once = t[:m.start()].rstrip()
        if son - bas <= 2 and re.fullmatch(rf"[{BUYUK}][{KUCUK}]{{2,}}", kelime) and once and once[-1] not in ".!?:;(\"“|":
            return kucuk(kelime)
    m = re.match(r"\s(konum|pozisyon)", t[son:])
    if m:
        return m.group(1)
    m = re.match(r"(?:\.|\s?(?:no|numara)['’]?l[ıu])\s([^\W\d_]+)", t[son:])  # "3. hat", "3 numaralı vana"
    if m:
        uyan = [e for e in ETIKET_ISIMLERI if kucuk(m.group(1)).startswith(e) and len(e) >= 3]
        return max(uyan, key=len, default="")
    return ""


def ay_adi(t, son, ham):
    """Sayıdan sonra ay adı geliyorsa ve sayı bir gün olabiliyorsa ayın adını döndürür, yoksa None."""
    am = AY_RE.match(t, son)
    if not am or not re.fullmatch(r"0?[1-9]|[12]\d|3[01]", ham):
        return None
    kelime = kucuk(am.group(1))
    for kok_, ay in [(a, a) for a in AYLAR] + list(AY_YUMUSAK.items()):
        if kelime.startswith(kok_) and kelime[len(kok_):] in AY_EKLERI:
            ek = kelime[len(kok_):] or kucuk(am.group(2) or "")
            break
    else:
        return None
    if am.group(1)[0].isupper() or ay not in AY_BELIRSIZ:
        return ay
    if ek in AY_ZAMAN_EKLERI or re.match(r"\s+(?:19|20)\d\d(?!\d)", t[am.end():]):
        return ay
    return None


def degerleri_bul(t, yer):
    """Bir satırdaki sayıları birimleri ve bağlamlarıyla çıkarır."""
    ham_liste = []
    # "03/05/2019" tek bir tarihtir. Noktalı yazımla aynı değer sayılır.
    t = re.sub(r"(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4})(?![\d/])", r"\1.\2.\3", t)
    for sm in SAYI_RE.finditer(t):
        ham = sm.group(0)
        if re.fullmatch(r"\d{1,2}(?:\.\d{1,2})+", ham) and BOLUM_ATIF_RE.match(t, sm.end()):
            continue
        # Madde ve bölüm başlığındaki sayı bir atıftır: "MADDE 4", "Bölüm 2". Küçük harfli "bu madde"
        # bir maddedir ve ardından birim gelen sayı bir değerdir: "Bu madde 40 °C", "Her bölüm 25 kg".
        if (re.search(r"(?<![^\W_])(?:MADDE|Madde|Bölüm|BÖLÜM|Kısım|KISIM)\s$", t[:sm.start()])
                and not BIRIM_RE.match(t, sm.end())):
            continue
        # Belge ve parça kodundaki sayı ayrı bir değer değildir. Kod bütün olarak ayrıca karşılaştırılır.
        if any(km.start() < sm.start() < km.end() for km in KOD_RE.finditer(t)):
            continue
        once = t[:sm.start()]
        if re.search(r"(?<![^\W_])[eE]ksi\s$", once) and ham[0].isdigit():  # "eksi 20 °C"
            ham = "-" + ham
        son = sm.end()
        birim = yazim = ""
        bm = BIRIM_RE.match(t, son)
        ay = ay_adi(t, son, ham)
        # Yıl ancak "gün ay" ardından gelirse tarihtir: "3 Mart 2026 günü". "Ocak 2000 °C" bir değerdir.
        if (re.fullmatch(r"(?:19|20)\d\d", ham)
                and re.search(rf"(?<![\d.,])\d{{1,2}}\s+(?:{'|'.join(AYLAR)})\s+$", kucuk(once))):
            pass  # "3 Mart 2026 günü": ay adından sonraki yıl birim almaz.
        elif re.search(r"%\s?$|(?<![^\W_])[yY]üzde\s$", once):
            birim = "%"
        elif re.search(r"[€$₺]\s?$", once):
            yazim = once.rstrip()[-1]
            birim = birim_kanonik(yazim)
        elif ay:
            am = AY_RE.match(t, son)
            yazim, birim = am.group(1), ay
            son = am.end()
        elif bm:
            yazim = bm.group("sembol") or bm.group("uzun") or bm.group("kisa")
            birim = birim_kanonik(yazim)
            son = bm.end()
            if birim == "yıl" and re.fullmatch(r"(?:19|20)\d\d", ham):  # "2026 yılında" bir tarihtir
                birim = yazim = ""
        elif YUZDE_SONDA_RE.match(t, son):
            birim = "%"
            son = YUZDE_SONDA_RE.match(t, son).end()
        etiket = "" if birim else etiket_bul(t, sm.start(), sm.end())
        ham_liste.append([sm, ham, birim, yazim, etiket, son])

    # Aralıkta birim bir kez yazılır: "10-20 °C", "-20 ile 40 °C", "%5-10"
    def aralik_mi(i):
        return ARALIK_RE.fullmatch(t, ham_liste[i][0].end(), ham_liste[i + 1][0].start())

    for i in range(len(ham_liste) - 2, -1, -1):
        sol, sag = ham_liste[i], ham_liste[i + 1]
        if not sol[2] and not sol[4] and sag[2] and aralik_mi(i):
            sol[2], sol[3] = sag[2], sag[3]
    for i in range(len(ham_liste) - 1):
        sol, sag = ham_liste[i], ham_liste[i + 1]
        if sol[2] == "%" and not sag[2] and aralik_mi(i):
            sag[2] = "%"

    cikti = []
    for sm, ham, birim, yazim, etiket, son in ham_liste:
        kanonik = sayi_kanonik(ham)
        rakam = len(re.sub(r"\D", "", kanonik))
        onemli = bool(birim or etiket) or rakam >= 2 or kanonik[0] in "±-"
        if birim == "%":
            goster = "%" + ham
        elif birim:
            goster = f"{ham} {yazim}"
        elif etiket:
            goster = f"{etiket} {ham}"
        else:
            goster = ham
        bas = t.rfind(" ", 0, max(0, sm.start() - 25)) + 1
        bit = t.find(" ", son + 15)
        baglam = t[bas: bit if bit > 0 else len(t)].strip()
        cikti.append(Deger(kanonik, birim, etiket, goster, yer, baglam, onemli))
    return cikti


# ---------------------------------------------------------------------------
# Okuma
# ---------------------------------------------------------------------------

def satirlari_oku(metin):
    """Kod ve YAML başlığı dışındaki satırları (satır no, temiz metin, başlık mı) olarak döndürür.
    Tablolar ve alıntılar dahildir, çünkü değer içerebilirler."""
    metin = unicodedata.normalize("NFC", metin)
    cikti = []
    kod = on_bilgi = False
    for no, ham in enumerate(metin.split("\n"), 1):
        st = ham.strip()
        if no == 1 and st == "---":
            on_bilgi = True
            continue
        if on_bilgi:
            on_bilgi = st != "---"
            continue
        if st.startswith(("```", "~~~")):
            kod = not kod
            continue
        if kod or not st or re.fullmatch(r"\|?[\s:|-]+\|?", st):
            continue
        t = re.sub(r"`[^`]*`", " ", st)
        t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
        t = re.sub(r"https?://\S+", " ", t)
        t = t.lstrip(">").strip()
        # E-posta konu satırı bir etikettir: N2 onu tarafsız yazdırır, olumsuzluğu anlam işareti sayılmaz.
        baslik = t.startswith("#") or bool(re.match(r"(?:\*\*)?Konu\s*:", t, re.I))
        # Liste etiketi değer değildir: "1.", "2)", "(3)", "4-", "18-A)". "3- 5 mm" bir aralıktır.
        t = re.sub(r"^(?:#{1,6}|[-*+]|\d+[.)]|\(\d{1,2}\)|\d{1,2}(?:-?[^\W\d_]\)|-(?!\s*\d)))\s+", "", t)
        bm = BOLUM_NO_RE.match(t)
        if bm and not BIRIM_RE.match(t, bm.end() - 1):
            t = t[bm.end():]
        t = t.replace("**", "").replace("__", "").replace("|", " . ")
        cikti.append((no, t, baslik))
    return cikti


def esanlamli_gruplari():
    gruplar = []
    try:
        satirlar = (REF_DIR / "sozluk.md").read_text(encoding="utf-8").splitlines()
    except OSError:
        return gruplar
    tabloda = False
    kod = False
    for satir in satirlar:
        s = satir.strip()
        if s.startswith(("```", "~~~")):
            kod = not kod
            continue
        if kod:
            continue
        if not s.startswith("|"):
            tabloda = False
            continue
        hucreler = [h.strip() for h in s.strip("|").split("|")]
        if kucuk(hucreler[0]).startswith("eşanlamlı"):
            tabloda = True
            continue
        if tabloda and not set(hucreler[0]) <= set("-: "):
            uyeler = [kucuk(u.strip()) for u in hucreler[0].split(",") if u.strip()]
            if len(uyeler) >= 2:
                gruplar.append(uyeler)
    return gruplar


# ---------------------------------------------------------------------------
# Çıkarma
# ---------------------------------------------------------------------------

def cikar(dosyalar):
    sonuc = {
        "degerler": [],          # Deger
        "kisaltmalar": defaultdict(list),
        "kodlar": [],            # (kod, yer)
        "ozel": defaultdict(list),
        "ikililer": Counter(),
        "ikili_bicim": {},
        "uyarilar": [],          # (seviye, yer, metin)
        "kelimeler": Counter(),
        "kelime_sayisi": 0,
        "metin": "",             # küçük harfli metin, çok kelimeli eşanlamlılar için
        "isaretler": {"olumsuzluk": [], "olumsuz soru": [], "olumsuz emir": [], "zorunluluk": [],
                      "olasılık": [], "birinci çoğul": []},  # (kelime, yer)
        "yer_tutucular": [],     # (metin, yer)
    }
    for ad, metin in dosyalar:
        for no, t, baslik in satirlari_oku(metin):
            yer = f"{ad}:{no}" if len(dosyalar) > 1 else f"satır {no}"
            # [EKSİK: ...] yer tutucusu değer sayılmaz; ayrıca listelenir.
            for ym in YER_TUTUCU_RE.finditer(t):
                sonuc["yer_tutucular"].append((ym.group(0), yer))
            t = YER_TUTUCU_RE.sub(" ", t)
            if not baslik:
                for tur, kelimeler in anlam_isaretleri(t).items():
                    sonuc["isaretler"][tur] += [(w, yer) for w in kelimeler]
            tum_buyuk = len(re.findall(rf"[{KUCUK}]", t)) == 0 and len(t.split()) >= 3

            m = re.match(r"^(" + "|".join(UYARI_SEVIYELERI) + r")\s*[:!]", t)
            if m:
                sonuc["uyarilar"].append((m.group(1), yer, t))

            sonuc["degerler"] += degerleri_bul(t, yer)
            sonuc["kodlar"] += [(km.group(0), yer) for km in KOD_RE.finditer(t)]
            sonuc["metin"] += kucuk(t) + "\n"

            if not tum_buyuk and not baslik:
                for km in KISALTMA_RE.finditer(t):
                    k = km.group(0)
                    if k in UYARI_SEVIYELERI or ROMEN_RE.fullmatch(k):
                        continue
                    if not re.search(rf"[{BUYUK}].*[{BUYUK}]", k):
                        continue
                    sonuc["kisaltmalar"][k].append(yer)
                for om in OZEL_ISIM_RE.finditer(t):
                    sonuc["ozel"][kok(om.group(0))].append(yer)

            for cumle in re.split(r"[.!?;:]\s", t):
                kelimeler = [kucuk(kok(k)) for k in re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", cumle)]
                sonuc["kelime_sayisi"] += len(kelimeler)
                sonuc["kelimeler"].update(kelimeler)
                for a, b in zip(kelimeler, kelimeler[1:]):
                    if len(a) < 3 or len(b) < 3 or a in DURAK or b in DURAK or b.startswith(YARDIMCI_FIIL):
                        continue
                    anahtar = (a, b[:5])
                    sonuc["ikililer"][anahtar] += 1
                    sonuc["ikili_bicim"].setdefault(anahtar, Counter())[f"{a} {b}"] += 1
    return sonuc


def esanlamli_sayimi(metin, gruplar):
    """Küçük harfli metinde her grubun üyelerini sayar. Uzun üye önce aranır ve bulunduğu yer
    silinir. Böylece "taşıyıcı bant" ayrıca "bant" diye sayılmaz."""
    bulunan = []
    for grup in gruplar:
        kalan = metin
        sayim = {}
        for uye in sorted(grup, key=len, reverse=True):
            desen = r"(?<![^\W_])" + r"\s+".join(
                re.escape(p.rstrip("*")) + (r"[^\W_]*" if p.endswith("*") else "") for p in uye.split()
            ) + r"(?![^\W_])"
            kalan, n = re.subn(desen, " ", kalan)
            if n:
                sayim[uye.replace("*", "")] = n
        if len(sayim) >= 2:
            bulunan.append(sayim)
    return bulunan


# ---------------------------------------------------------------------------
# Çıktılar
# ---------------------------------------------------------------------------

def rapor_yaz(sonuc, gruplar):
    o = []
    kel = sonuc["kelime_sayisi"]
    kademe = "küçük" if kel < 300 else ("orta" if kel <= 3000 else "büyük")
    o.append("# Terim ve bilgi çıkarımı")
    o.append("")
    o.append(f"Yaklaşık {kel} kelime. Büyüklük kademesi: {kademe}. "
             "Kademeler için references/proje-sozlugu.md dosyasına bak.")
    o.append("")
    o.append("Bu liste adaydır. Terimleri seç, gereksizleri sil.")

    esan = esanlamli_sayimi(sonuc["metin"], gruplar)
    o += ["", "## Eşanlamlı şüphesi (K1)", ""]
    if esan:
        o.append("Aynı kavram için birden çok kelime kullanılmış olabilir. Her grupta bir kelime seç.")
        o.append("")
        for sayim in esan:
            o.append("- " + ", ".join(f"{k} ({n})" for k, n in sorted(sayim.items(), key=lambda x: -x[1])))
    else:
        o.append("Bulunmadı.")

    o += ["", "## Kısaltmalar (K6)", ""]
    if sonuc["kisaltmalar"]:
        o += ["| Kısaltma | Kez | İlk yer | Açılım |", "|---|---|---|---|"]
        for k, yerler in sorted(sonuc["kisaltmalar"].items(), key=lambda x: (-len(x[1]), x[0])):
            o.append(f"| {k} | {len(yerler)} | {yerler[0]} | ? |")
    else:
        o.append("Bulunmadı.")

    o += ["", "## Özel isimler", ""]
    ozel = {k: v for k, v in sonuc["ozel"].items() if len(k) > 2}
    if ozel:
        o.append(", ".join(f"{k} ({len(v)})" for k, v in sorted(ozel.items(), key=lambda x: (-len(x[1]), x[0]))))
    else:
        o.append("Bulunmadı.")

    o += ["", "## Sık geçen ikili kelimeler (aday terim)", ""]
    esik = 2 if kel < 1000 else 3
    adaylar = [(k, n) for k, n in sonuc["ikililer"].most_common(40) if n >= esik]
    if adaylar:
        for k, n in adaylar[:25]:
            o.append(f"- {sonuc['ikili_bicim'][k].most_common(1)[0][0]} ({n})")
    else:
        o.append("Bulunmadı.")

    o += ["", "## Korunacak değerler", ""]
    onemli = [d for d in sonuc["degerler"] if d.onemli]
    if onemli:
        o += ["| Değer | Yer | Bağlam |", "|---|---|---|"]
        for d in onemli:
            o.append(f"| {d.goster} | {d.yer} | {d.baglam.replace('|', ' ')} |")
    else:
        o.append("Bulunmadı.")
    kucuk_sayi = len(sonuc["degerler"]) - len(onemli)
    if kucuk_sayi:
        o.append("")
        o.append(f"Birimsiz ve bağlamsız tek haneli {kucuk_sayi} sayı listeye alınmadı.")

    o += ["", "## Uyarılar", ""]
    if sonuc["uyarilar"]:
        for seviye, yer, t in sonuc["uyarilar"]:
            o.append(f"- {yer}: {t}")
    else:
        o.append("Etiketli uyarı bulunmadı. Metinde etiketsiz güvenlik bilgisi olabilir; elle kontrol et.")
    return "\n".join(o)


def _anahtar(d):
    return (d.birim, d.etiket)


def degerleri_esle(kaynak, sade):
    """Değerleri (sayı, birim) çiftleriyle birer birer eşler. Kaynakta iki kez geçen değer
    sade metinde de iki kez aranır. Dört liste döndürür: eksik, birim, tekrar, fazla."""
    eksik, birim, tekrar, fazla = [], [], [], []
    for k in dict.fromkeys(d.kanonik for d in kaynak + sade):
        kd = [d for d in kaynak if d.kanonik == k]
        sd = [d for d in sade if d.kanonik == k]
        k_anahtar = Counter(map(_anahtar, kd))
        s_anahtar = Counter(map(_anahtar, sd))
        kalan_s = list(sd)

        def al(kosul):
            for s in kalan_s:
                if kosul(s):
                    kalan_s.remove(s)
                    return s
            return None

        # 1. Aynı birim, 2. birbirinin yerine geçen birim
        kalan_k = [d for d in kd if not al(lambda s: _anahtar(s) == _anahtar(d))]
        kalan_k = [d for d in kalan_k
                   if not al(lambda s: frozenset((s.birim, d.birim)) in UYUMLU_BIRIMLER)]
        # 3. Birimli değerler önce, birimsizler sonra
        kalan_k.sort(key=lambda d: (not d.birim, not d.onemli))
        dusen = []
        for d in kalan_k:
            if d.birim:
                # Tarih ancak tarihle eşlenir: "2 tane" ile "2 Şubat" aynı değer değildir.
                s = (al(lambda s: s.birim and (s.birim in AYLAR) == (d.birim in AYLAR))
                     or al(lambda s: not s.birim))
                if s is None:
                    dusen.append(d)
                elif s.birim:
                    if d.birim in SAYAC_BIRIMLER and s.birim in SAYILAN_BIRIMLER:
                        continue
                    birim.append(("HATA", f"{d.goster} ({d.yer}): sade metinde {s.goster} ({s.yer})"))
                elif d.birim not in SAYAC_BIRIMLER:
                    birim.append(("HATA", f"{d.goster} ({d.yer}): sade metinde birimsiz {s.goster} ({s.yer})"))
            else:
                s = al(lambda s: True)
                if s is None:
                    dusen.append(d)
                elif s.birim and d.onemli:
                    birim.append(("UYARI", f"{d.goster} ({d.yer}): sade metinde birim eklenmiş: {s.goster} ({s.yer})"))
                elif s.etiket and d.etiket:
                    birim.append(("UYARI", f"{d.goster} ({d.yer}): sade metinde {s.goster} ({s.yer})"))
        # 4. Eşi bulunmayanlar
        for d in dusen:
            if not d.onemli:
                continue
            if s_anahtar[_anahtar(d)]:
                satir = (d.goster, k_anahtar[_anahtar(d)], s_anahtar[_anahtar(d)])
                if satir[1:] not in [t[1:] for t in tekrar if t[0] == d.goster]:
                    tekrar.append(satir)
            else:
                eksik.append(d)
        for s in kalan_s:
            if s.onemli and not k_anahtar[_anahtar(s)] and not (kd and s.etiket):
                fazla.append(s)
    return eksik, birim, tekrar, fazla


def _kelime_listesi(liste):
    sayim = Counter(w for w, _ in liste)
    return ", ".join(w + (f" ({n})" if n > 1 else "") for w, n in sayim.most_common(8)) or "yok"


def anlam_bolumu(o, kaynak, sade):
    """Anlam işaretlerini karşılaştırır. HATA varsa True döndürür."""
    hata = False
    o += ["", "## Anlam işaretleri (B kuralları)", ""]
    o.append("Olumsuzluk, zorunluluk, olasılık ve birinci çoğul şahıs sayıları değişirse anlam değişmiş olabilir.")
    o += ["", "| İşaret | Kaynak | Sade metin |", "|---|---|---|"]
    for tur in ("olumsuzluk", "zorunluluk", "olasılık", "birinci çoğul"):
        o.append(f"| {tur} | {len(kaynak['isaretler'][tur])} | {len(sade['isaretler'][tur])} |")
    o.append("")
    bulgu = False

    def ekle(seviye, mesaj, k, s_):
        nonlocal bulgu
        bulgu = True
        o.append(f"- [{seviye}] {mesaj}")
        o.append(f"  Kaynakta: {_kelime_listesi(k)}. Sade metinde: {_kelime_listesi(s_)}.")

    ko, so = kaynak["isaretler"]["olumsuzluk"], sade["isaretler"]["olumsuzluk"]
    kq, sq = kaynak["isaretler"]["olumsuz soru"], sade["isaretler"]["olumsuz soru"]
    ke, se = kaynak["isaretler"]["olumsuz emir"], sade["isaretler"]["olumsuz emir"]
    if len(so) < len(ko) and len(so) - len(sq) >= len(ko) - len(kq) and len(se) >= len(ke):
        # Yalnız soru cümlelerindeki olumsuzluk azaldı: suçlayan soru engel sorusuna dönmüş olabilir.
        ekle("UYARI", f"B2 Olumsuz soru azaldı: kaynakta {len(kq)}, sade metinde {len(sq)}. Suçlayan bir soru "
             'engel sorusuna döndüyse sorun yok (N2). Sorunun istediği bilgi aynı kalmalı.', kq, sq)
    elif len(so) < len(ko):
        hata = True
        ekle("HATA", f"B2 Olumsuzluk azaldı: kaynakta {len(ko)}, sade metinde {len(so)}. Bir yasak ya da "
             'olumsuz ifade düşmüş olabilir. "Açmayın" kelimesinin "açın" olması en tehlikeli hatadır.', ko, so)
    elif len(so) > len(ko):
        ekle("UYARI", f"B2 Olumsuzluk arttı: kaynakta {len(ko)}, sade metinde {len(so)}. Olumlu bir ifade "
             "olumsuza dönmüş olabilir. Bir yasak bilerek olumsuz emre çevrildiyse sorun yok.", ko, so)

    kz, sz = kaynak["isaretler"]["zorunluluk"], sade["isaretler"]["zorunluluk"]
    if len(sz) < len(kz):
        ekle("UYARI", f"B1 Zorunluluk azaldı: kaynakta {len(kz)}, sade metinde {len(sz)}. "
             'Bir "-malı", "gerekir" ya da emir düşmüş olabilir.', kz, sz)
    elif len(sz) > len(kz):
        ekle("BİLGİ", f"B1 Zorunluluk arttı: kaynakta {len(kz)}, sade metinde {len(sz)}. Açıklama "
             "cümleleri emre çevrildiyse olağandır. Kaynakta zorunlu olmayan bir iş zorunlu olmasın.", kz, sz)

    ki, si = kaynak["isaretler"]["olasılık"], sade["isaretler"]["olasılık"]
    if len(si) < len(ki):
        ekle("UYARI", f"B1 Kesinlik arttı: kaynakta {len(ki)} olasılık işareti, sade metinde {len(si)}. "
             '"Artırabilir" yerine "artırır", "yaklaşık 12" yerine "12" yazmak uydurmadır. '
             'Uyarıda "olabilir" düşerse seviye de değişir (U1).', ki, si)
    elif len(si) > len(ki):
        ekle("UYARI", f"B1 Kesinlik azaldı: kaynakta {len(ki)} olasılık işareti, sade metinde {len(si)}. "
             "Kesin bir bilgi ya da komut olasılığa dönmüş olabilir.", ki, si)

    kb, sb = kaynak["isaretler"]["birinci çoğul"], sade["isaretler"]["birinci çoğul"]
    if len(sb) > len(kb):
        ekle("UYARI", f"B4 Birinci çoğul şahıs arttı: kaynakta {len(kb)}, sade metinde {len(sb)}. Kaynakta "
             'olmayan bir özne eklenmiş olabilir: "paylaşılacaktır" yerine "paylaşacağız". İşi yapanı '
             "kaynak söylemiyorsa edilgen bırak ya da [EKSİK: kim?] koy.", kb, sb)
    if not bulgu:
        o.append("Dört işaret de aynı sayıda.")

    if sade["yer_tutucular"]:
        o += ["", "## Yer tutucular", ""]
        o.append("Sade metin kullanıcıdan bilgi bekliyor (B3). Yayından önce doldur:")
        for metin_, yer in sade["yer_tutucular"]:
            o.append(f"- [BİLGİ] {metin_} ({yer})")
    return hata


def karsilastir(kaynak, sade):
    o = []
    hata = False
    eksik, birim, tekrar, fazla = degerleri_esle(kaynak["degerler"], sade["degerler"])

    o.append("# Kaynak ve sade metin karşılaştırması")
    o.append("")
    o.append(f"Kaynak: yaklaşık {kaynak['kelime_sayisi']} kelime. "
             f"Sade metin: yaklaşık {sade['kelime_sayisi']} kelime.")

    o += ["", "## Kaynakta var, sade metinde yok", ""]
    if eksik:
        hata = True
        for d in eksik:
            o.append(f"- [HATA] {d.goster} ({d.yer}): \"{d.baglam}\"")
    else:
        o.append("Eksik değer yok.")

    o += ["", "## Sade metinde var, kaynakta yok", ""]
    if fazla:
        o.append("Bu değerler uydurma olabilir. Kaynağı kontrol et.")
        for d in fazla:
            o.append(f"- [UYARI] {d.goster} ({d.yer}): \"{d.baglam}\"")
    else:
        o.append("Yeni değer yok.")

    if birim:
        o += ["", "## Birim farkı", ""]
        for seviye, mesaj in birim:
            hata = hata or seviye == "HATA"
            o.append(f"- [{seviye}] {mesaj}")

    if tekrar:
        o += ["", "## Daha az geçen değerler", ""]
        o.append("Tekrar silinmiş olabilir. Farklı bir bilgi düşmüşse geri ekle.")
        for goster, kn, sn in tekrar:
            o.append(f"- [UYARI] {goster}: kaynakta {kn} kez, sade metinde {sn} kez")

    sade_kodlar = {k for k, _ in sade["kodlar"]}
    eksik_kod = [(k, yer) for k, yer in dict(kaynak["kodlar"][::-1]).items() if k not in sade_kodlar]
    if eksik_kod:
        o += ["", "## Kodlar", ""]
        for k, yer in eksik_kod:
            onek = k.split("-")[0]
            benzer = sorted(s for s in sade_kodlar if s.split("-")[0] == onek)
            if benzer:
                o.append(f"- [UYARI] {k} ({yer}): sade metinde {', '.join(benzer)}. Kod değişmiş olabilir.")
            else:
                o.append(f"- [UYARI] {k} ({yer}): sade metinde yok. Belge ya da parça kodu düşmüş olabilir.")

    eksik_kis = sorted(set(kaynak["kisaltmalar"]) - set(sade["kisaltmalar"]))
    eksik_ozel = sorted(k for k in kaynak["ozel"] if len(k) > 2 and kucuk(k) not in sade["kelimeler"])
    o += ["", "## Kısaltma ve özel isimler", ""]
    if eksik_kis or eksik_ozel:
        if eksik_kis:
            o.append("- [BİLGİ] Sade metinde olmayan kısaltmalar: " + ", ".join(eksik_kis)
                     + ". Açılmış olabilir; kontrol et.")
        if eksik_ozel:
            o.append("- [BİLGİ] Sade metinde olmayan özel isimler: " + ", ".join(eksik_ozel)
                     + ". Bilgi düşmüş olabilir; kontrol et.")
    else:
        o.append("Hepsi yerinde.")

    hata = anlam_bolumu(o, kaynak, sade) or hata

    o += ["", "## Uyarılar", ""]
    ks = Counter(s for s, *_ in kaynak["uyarilar"])
    ss = Counter(s for s, *_ in sade["uyarilar"])
    if not ks and not ss:
        o.append("İki metinde de etiketli uyarı yok.")
    else:
        for seviye in UYARI_SEVIYELERI:
            if ks[seviye] or ss[seviye]:
                o.append(f"- {seviye}: kaynakta {ks[seviye]}, sade metinde {ss[seviye]}")
        # Her seviye için "bu seviyede ya da daha ciddi" uyarıları say. Sayı azaldıysa
        # bir uyarı ya düşmüş ya da daha hafif bir seviyeye inmiştir.
        inen = yukselen = False
        kt = st = 0
        for seviye in UYARI_SEVIYELERI:
            kt += ks[seviye]
            st += ss[seviye]
            inen = inen or st < kt
            yukselen = yukselen or st > kt
        if st < kt:
            o.append(f"- [HATA] Sade metinde eksik uyarı var: kaynakta {kt}, sade metinde {st}.")
        elif inen:
            o.append("- [HATA] Bir uyarının seviyesi düşürülmüş. Kaynaktaki seviyeyi geri koy.")
        elif st > kt:
            o.append("- [BİLGİ] Sade metinde daha çok etiketli uyarı var. "
                     "Kaynaktaki etiketsiz bir uyarı etiketlenmiş olabilir; kontrol et.")
        elif yukselen:
            o.append("- [BİLGİ] Bir uyarının seviyesi yükseltilmiş. Seviyeyi U1 kuralıyla kontrol et.")
        hata = hata or inen

    o += ["", "Not: Yazıyla yazılmış sayılar (\"üç\") ve bağlamı olmayan tek haneli sayılar karşılaştırılmaz.",
          "Anlam işaretleri cümle cümle eşlenmez, toplam sayılır. Koşulları ve adım sırasını sen kontrol et."]
    return "\n".join(o), hata


def oku(yol):
    ad = "standart girdi" if yol == "-" else Path(yol).name
    return ad, dosya_oku(yol)


def main():
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    utf8_ayarla()
    ap = argparse.ArgumentParser(description="Terim ve bilgi çıkarma, karşılaştırma")
    ap.add_argument("kaynak", nargs="+", help='Kaynak dosya(lar). Standart girdi için "-"')
    ap.add_argument("--karsilastir", nargs="+", metavar="SADE", help="Sade metin dosya(lar)ı")
    args = ap.parse_args()

    kaynak = cikar([oku(y) for y in args.kaynak])
    if args.karsilastir:
        sade = cikar([oku(y) for y in args.karsilastir])
        metin, hata = karsilastir(kaynak, sade)
        print(metin)
        sys.exit(1 if hata else 0)
    print(rapor_yaz(kaynak, esanlamli_gruplari()))


if __name__ == "__main__":
    main()
