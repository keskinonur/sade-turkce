#!/usr/bin/env python3
"""Eval sonucundaki her çıktıyı kaynak metinle cikar.py ile karşılaştırır.

LLM yargıçtan bağımsız bir denetimdir. Değer, birim, olumsuzluk ve uyarı kaybını sayar.
Düz yazı cümlelerinin ortalama kelime sayısını da verir (C1). Talimat adımları ve maddeler sayılmaz.

Kullanım:
    python3 araclar/eval_karsilastir.py evals/results/tur3.json
    python3 araclar/eval_karsilastir.py evals/results/tur3.json --ayrinti

Kaynak metin, senaryo isteminde ```text bloğundan ya da tırnak içinden alınır.
Sade metin, son yanıtta "Ne değişti" ya da "Kontrol et" başlığından önceki kısımdır.
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
BETIKLER = KOK / "skills" / "sade-turkce" / "scripts"
CIKAR = BETIKLER / "cikar.py"
sys.path.insert(0, str(BETIKLER))
import denetle  # noqa: E402

BOLUM_SONU = re.compile(
    r"^\s*(?:#+\s*|\*\*)?(?:Ne değişti|Neleri değiştirdim|Değişiklikler|Yaptığım değişiklikler|"
    r"Kontrol et|Notlar|Denetim)\b", re.M | re.I)
BASLIK = re.compile(r"^\s*(?:#+\s*|\*\*)?(?:Sade metin|Sade hali|Sadeleştirilmiş hali?)\b.*$", re.M | re.I)


def kaynak_bul(istem):
    m = re.search(r"```text\n(.*?)\n```", istem, re.S)
    if m:
        return m.group(1)
    m = re.search(r':\s*"(.*)"\s*$', istem, re.S)
    return m.group(1) if m else None


def son_yanit(iz):
    metinler = []
    for satir in iz.splitlines():
        try:
            olay = json.loads(satir)
        except ValueError:
            continue
        if olay.get("type") == "assistant":
            for parca in olay["message"].get("content", []):
                if parca.get("type") == "text":
                    metinler.append(parca["text"])
    return metinler[-1] if metinler else ""


def sade_metin(yanit):
    # Önce "Ne değişti" ya da "Kontrol et" bölümünden sonrasını at. Model sade metni "---"
    # çizgileri arasına koyup önüne kısa bir özet yazabilir: kalan parçaların en uzunu sade metindir.
    m = BOLUM_SONU.search(yanit)
    yanit = yanit[:m.start()] if m else yanit
    metin = max(re.split(r"^\s*---\s*$", yanit, flags=re.M), key=len)
    metin = BASLIK.sub("", metin)
    metin = re.sub(r"^> ?", "", metin, flags=re.M)
    # Model sade metni ```text bloğuna koyabilir. cikar.py kod bloğunu atladığı için çerçeveyi kaldır.
    metin = re.sub(r"^\s*```[\w-]*\s*$", "", metin, flags=re.M)
    return metin.strip()


def karsilastir(kaynak, sade):
    with tempfile.TemporaryDirectory() as klasor:
        k, s = Path(klasor) / "kaynak.md", Path(klasor) / "sade.md"
        k.write_text(kaynak, encoding="utf-8")
        s.write_text(sade, encoding="utf-8")
        sonuc = subprocess.run([sys.executable, str(CIKAR), str(k), "--karsilastir", str(s)],
                               capture_output=True, text=True, encoding="utf-8")
    bulgular = [ln.strip()[2:] for ln in sonuc.stdout.splitlines()
                if ln.strip().startswith(("- [HATA]", "- [UYARI]"))]
    return bulgular


_SOZLUK = None


def paragraf_ortalamasi(sade):
    """Düz yazı cümlelerinin ortalama kelime sayısı. Düz yazı yoksa None."""
    global _SOZLUK
    if _SOZLUK is None:
        _SOZLUK = denetle.sozluk_oku([denetle.REF_DIR / ad for ad in denetle.KURAL_DOSYALARI])
    return denetle.denetle(sade, _SOZLUK)["ozet"]["paragraf_ortalama"]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    veri = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ayrinti = "--ayrinti" in sys.argv
    print("| Senaryo | Kol | HATA (tekrar başına) | UYARI (tekrar başına) | Ort. cümle (kelime) |")
    print("|---|---|---|---|---|")
    notlar = []
    for vaka in veri["cases"]:
        kaynak = kaynak_bul(vaka["promptMarkdown"])
        if not kaynak:
            continue
        for kol in ("with", "without"):
            hata, uyari, ortalamalar = [], [], []
            for i, kosu in enumerate(vaka["arms"].get(kol, [])):
                if not kosu.get("graders"):
                    hata.append("?")
                    uyari.append("?")
                    continue
                sade = sade_metin(son_yanit(kosu["graders"][0]["evidence"]))
                bulgular = karsilastir(kaynak, sade)
                ort = paragraf_ortalamasi(sade)
                if ort is not None:
                    ortalamalar.append(ort)
                h = [b for b in bulgular if b.startswith("[HATA]")]
                hata.append(str(len(h)))
                uyari.append(str(len(bulgular) - len(h)))
                if ayrinti and bulgular:
                    notlar.append(f"\n{vaka['name']} {kol}#{i}:")
                    notlar += [f"  {b}" for b in bulgular]
            ad = "skill'li" if kol == "with" else "skill'siz"
            ort = denetle.sayi_yaz(sum(ortalamalar) / len(ortalamalar)) if ortalamalar else "-"
            print(f"| {vaka['name']} | {ad} | {', '.join(hata)} | {', '.join(uyari)} | {ort} |")
    for n in notlar:
        print(n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
