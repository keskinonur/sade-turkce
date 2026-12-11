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

Betik aday listesi verir, karar vermez. Terim seçimini insan ya da Claude yapar.
Eşanlamlı grupları ../references/sozluk.md içindeki "Eşanlamlı" tablosundan okunur.
Yalnız Python 3 standart kütüphanesini kullanır.
Karşılaştırmada eksik değer ya da eksik uyarı varsa 1 ile çıkar.
"""

import argparse
import re
import signal
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

REF_DIR = Path(__file__).resolve().parent.parent / "references"

BUYUK = "A-ZÇĞİÖŞÜ"
KUCUK = "a-zçğıöşü"
UYARI_SEVIYELERI = ("TEHLİKE", "UYARI", "DİKKAT", "ÖNEMLİ", "NOT")
BIRIMLER = (
    "mm", "cm", "km", "m", "µm", "μm", "kg", "g", "ton", "N", "kN", "Nm", "MPa", "GPa",
    "bar", "Pa", "kPa", "V", "kV", "mV", "A", "mA", "W", "kW", "kWh", "MW", "Hz", "kHz",
    "rpm", "d/dk", "°C", "°", "K", "s", "sn", "ms", "dk", "saat", "gün", "hafta", "ay",
    "yıl", "adet", "kez", "tur", "vuruş", "L", "ml", "lt", "dB", "lux", "lx", "GB", "MB",
    "TL", "EUR", "USD", "€", "$",
)
# Ek alabilen kelime birimleri: "12 dakikadır", "20.000 vuruşta"
EKLI_BIRIMLER = ("dakika", "saniye", "saat", "hafta", "vuruş", "adet", "devir", "metre", "derece")
BIRIM_RE = re.compile(
    r"\s?(?:(" + "|".join(EKLI_BIRIMLER) + r")|("
    + "|".join(re.escape(b) for b in sorted(BIRIMLER, key=len, reverse=True))
    + r")(?![^\W_]))"
)
YARDIMCI_FIIL = ("edil", "eder", "edin", "etme", "ediy", "yapıl", "yapma", "olur", "olma",
                 "olar", "olan", "gerek", "sağla", "gerçekleş")
SAYI_RE = re.compile(r"(?<![^\W_])(±|\+/-)?\d+(?:[.,]\d+)*")
KISALTMA_RE = re.compile(rf"(?<![^\W_])[{BUYUK}][{BUYUK}0-9]+(?:[-/][{BUYUK}0-9]+)*(?![^\W_])")
OZEL_ISIM_RE = re.compile(rf"(?<=[^\s.!?:;(\"“]\s)[{BUYUK}][{KUCUK}]+(?:['’][{KUCUK}]+)?")
ROMEN_RE = re.compile(r"[IVXLC]+")

DURAK = set("""
ve ile bir bu şu o da de için gibi daha çok en ya veya ama ancak sonra önce her olan
olarak kadar göre ise mi mı mu mü ki ne değil var yok tüm bütün bunu bunun buna şunu
olur olmalı olabilir yapın edin her iki ayrıca yine hem sadece yalnız kez şekilde
""".split())


def kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def kok(kelime):
    """Kesme işaretinden sonraki eki atar."""
    return re.split(r"['’]", kelime)[0]


def sayi_kanonik(sayi):
    isaret = "±" if sayi.startswith(("±", "+/-")) else ""
    s = sayi.lstrip("±").replace("+/-", "")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):  # 1.200 binlik
        s = s.replace(".", "")
    elif re.fullmatch(r"\d+[.,]\d+", s):  # 3,5 ya da 3.5 ondalık
        s = s.replace(",", ".").rstrip("0").rstrip(".")
    return isaret + s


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
        t = re.sub(r"https?://\S+", " ", t)
        t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
        t = t.lstrip(">").strip()
        baslik = t.startswith("#")
        t = re.sub(r"^(#{1,6}|[-*+]|\d+[.)])\s+", "", t)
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
        "degerler": [],          # (kanonik, birim, ham, yer, bağlam, önemli)
        "kisaltmalar": defaultdict(list),
        "ozel": defaultdict(list),
        "ikililer": Counter(),
        "ikili_bicim": {},
        "uyarilar": [],          # (seviye, yer, metin)
        "kelimeler": Counter(),
        "kelime_sayisi": 0,
    }
    for ad, metin in dosyalar:
        for no, t, baslik in satirlari_oku(metin):
            yer = f"{ad}:{no}" if len(dosyalar) > 1 else f"satır {no}"
            tum_buyuk = len(re.findall(rf"[{KUCUK}]", t)) == 0 and len(t.split()) >= 3

            m = re.match(r"^(" + "|".join(UYARI_SEVIYELERI) + r")\s*[:!]", t)
            if m:
                sonuc["uyarilar"].append((m.group(1), yer, t))

            for sm in SAYI_RE.finditer(t):
                ham = sm.group(0)
                bm = BIRIM_RE.match(t, sm.end())
                birim = (bm.group(1) or bm.group(2)) if bm else ""
                yuzde = t[max(0, sm.start() - 2):sm.start()].strip().endswith("%")
                if yuzde:
                    birim = "%"
                kanonik = sayi_kanonik(ham)
                onemli = bool(birim) or bool(re.search(r"[.,±]", ham)) or len(kanonik.lstrip("±")) >= 2
                bas = t.rfind(" ", 0, max(0, sm.start() - 25)) + 1
                son = t.find(" ", (bm.end() if bm else sm.end()) + 15)
                baglam = t[bas: son if son > 0 else len(t)].strip()
                sonuc["degerler"].append((kanonik, birim, ham + (" " + birim if birim and birim != "%" else ""),
                                          yer, baglam, onemli))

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


def esanlamli_sayimi(kelimeler, gruplar):
    bulunan = []
    for grup in gruplar:
        sayim = {}
        for uye in grup:
            onek = uye.endswith("*")
            kok_ = uye.rstrip("*")
            if " " in kok_:
                continue
            n = sum(c for k, c in kelimeler.items() if (k.startswith(kok_) if onek else k == kok_))
            if n:
                sayim[kok_] = n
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

    esan = esanlamli_sayimi(sonuc["kelimeler"], gruplar)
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
    onemli = [d for d in sonuc["degerler"] if d[5]]
    if onemli:
        o += ["| Değer | Yer | Bağlam |", "|---|---|---|"]
        for kanonik, birim, ham, yer, baglam, _ in onemli:
            o.append(f"| {('%' if birim == '%' else '')}{ham} | {yer} | {baglam.replace('|', ' ')} |")
    else:
        o.append("Bulunmadı.")
    kucuk_sayi = sum(1 for d in sonuc["degerler"] if not d[5])
    if kucuk_sayi:
        o.append("")
        o.append(f"Birimsiz tek haneli {kucuk_sayi} sayı listeye alınmadı.")

    o += ["", "## Uyarılar", ""]
    if sonuc["uyarilar"]:
        for seviye, yer, t in sonuc["uyarilar"]:
            o.append(f"- {yer}: {t}")
    else:
        o.append("Etiketli uyarı bulunmadı. Metinde etiketsiz güvenlik bilgisi olabilir; elle kontrol et.")
    return "\n".join(o)


def karsilastir(kaynak, sade):
    o = []
    hata = False

    k_deg = {}
    for kanonik, birim, ham, yer, baglam, onemli in kaynak["degerler"]:
        if onemli:
            k_deg.setdefault(kanonik, []).append((birim, ham, yer, baglam))
    s_deg = {}
    for kanonik, birim, ham, yer, baglam, onemli in sade["degerler"]:
        if onemli:
            s_deg.setdefault(kanonik, []).append((birim, ham, yer, baglam))

    k_tum = {d[0] for d in kaynak["degerler"]}
    s_tum = {d[0] for d in sade["degerler"]}
    eksik = [(k, v) for k, v in k_deg.items() if k not in s_tum]
    fazla = [(k, v) for k, v in s_deg.items() if k not in k_tum]
    birim_farki = []
    for k in set(k_deg) & set(s_deg):
        kb = {b for b, *_ in k_deg[k]}
        sb = {b for b, *_ in s_deg[k]}
        if kb != sb and (kb - {""}) and (sb - {""}):
            birim_farki.append((k, kb, sb, s_deg[k][0][2]))

    o.append("# Kaynak ve sade metin karşılaştırması")
    o.append("")
    o.append(f"Kaynak: yaklaşık {kaynak['kelime_sayisi']} kelime. "
             f"Sade metin: yaklaşık {sade['kelime_sayisi']} kelime.")

    o += ["", "## Kaynakta var, sade metinde yok", ""]
    if eksik:
        hata = True
        for k, v in eksik:
            birim, ham, yer, baglam = v[0]
            o.append(f"- [HATA] {ham} ({yer}): \"{baglam}\"")
    else:
        o.append("Eksik değer yok.")

    o += ["", "## Sade metinde var, kaynakta yok", ""]
    if fazla:
        o.append("Bu değerler uydurma olabilir. Kaynağı kontrol et.")
        for k, v in fazla:
            birim, ham, yer, baglam = v[0]
            o.append(f"- [UYARI] {ham} ({yer}): \"{baglam}\"")
    else:
        o.append("Yeni değer yok.")

    if birim_farki:
        o += ["", "## Birim farkı", ""]
        for k, kb, sb, yer in birim_farki:
            o.append(f"- [UYARI] {k}: kaynakta {', '.join(sorted(kb - {''}))}, "
                     f"sade metinde {', '.join(sorted(sb - {''}))} ({yer})")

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

    o += ["", "## Uyarılar", ""]
    ks = Counter(s for s, *_ in kaynak["uyarilar"])
    ss = Counter(s for s, *_ in sade["uyarilar"])
    if not ks and not ss:
        o.append("İki metinde de etiketli uyarı yok.")
    else:
        for seviye in UYARI_SEVIYELERI:
            if ks[seviye] or ss[seviye]:
                durum = ""
                if ss[seviye] < ks[seviye]:
                    durum = "  [HATA] sade metinde eksik"
                    hata = True
                o.append(f"- {seviye}: kaynakta {ks[seviye]}, sade metinde {ss[seviye]}{durum}")
        if sum(ss.values()) > sum(ks.values()):
            o.append("- [BİLGİ] Sade metinde daha çok etiketli uyarı var. "
                     "Kaynaktaki etiketsiz bir uyarı etiketlenmiş olabilir; kontrol et.")

    o += ["", "Not: Yazıyla yazılmış sayılar (\"üç\") ve birimsiz tek haneli sayılar karşılaştırılmaz."]
    return "\n".join(o), hata


def oku(yol):
    if yol == "-":
        return "standart girdi", sys.stdin.read()
    return Path(yol).name, Path(yol).read_text(encoding="utf-8")


def main():
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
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
