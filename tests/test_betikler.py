"""Sade Türkçe skill testleri. Yalnız standart kütüphane kullanır.

Çalıştırma: python3 -m unittest discover -s tests -v
"""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SKILL = KOK / "skills" / "sade-turkce"
BETIK = SKILL / "scripts"
ORNEK = KOK / "tests" / "ornekler"


def calistir(betik, *argumanlar):
    return subprocess.run(
        [sys.executable, str(BETIK / betik), *map(str, argumanlar)],
        capture_output=True, text=True, encoding="utf-8",
    )


class OnBilgiTesti(unittest.TestCase):
    def setUp(self):
        metin = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.on_bilgi = metin.split("---")[1]

    def alan(self, ad):
        m = re.search(rf"^{ad}: (.*)$", self.on_bilgi, re.M)
        self.assertIsNotNone(m, f"{ad} alanı yok")
        return m.group(1).strip()

    def test_ad_kurallara_uyar(self):
        ad = self.alan("name")
        self.assertRegex(ad, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(ad), 64)
        self.assertEqual(ad, SKILL.name)

    def test_aciklama_claude_ai_sinirinda(self):
        # claude.ai yükleme sayfası 200 karakter sınırı yazıyor; açık standart 1024.
        self.assertLessEqual(len(self.alan("description")), 200)

    def test_on_bilgi_alanlari_standartta(self):
        # Agent Skills standardının izin verdiği üst düzey alanlar
        izinli = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
        alanlar = set(re.findall(r"^([A-Za-z][\w-]*):", self.on_bilgi, re.M))
        self.assertTrue(alanlar <= izinli, f"standart dışı alan: {alanlar - izinli}")
        self.assertTrue(self.alan("description"))
        self.assertNotIn("--", self.alan("name"))

    def test_skill_govdesi_kisa(self):
        # Standart, SKILL.md gövdesini 500 satırın altında tutmayı önerir.
        satir = len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines())
        self.assertLess(satir, 500)

    def test_eklenti_dosyalari_tutarli(self):
        eklenti = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        pazar = json.loads((KOK / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertRegex(eklenti["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(eklenti["name"], self.alan("name"))
        self.assertEqual(eklenti["license"], self.alan("license"))
        self.assertIn(eklenti["name"], [p["name"] for p in pazar["plugins"]])

    def test_sapkali_harf_yok(self):
        for dosya in list(SKILL.rglob("*.md")) + [KOK / "README.md"]:
            metin = dosya.read_text(encoding="utf-8")
            temiz = re.sub(r"`[^`]*`", "", metin)
            self.assertNotRegex(temiz, "[âîûÂÎÛ]", f"{dosya.name} şapkalı harf içeriyor")


class DenetimTesti(unittest.TestCase):
    def test_skill_dosyalari_temiz(self):
        for dosya in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md")), KOK / "README.md"]:
            sonuc = calistir("denetle.py", dosya)
            self.assertEqual(sonuc.returncode, 0, sonuc.stdout)
            self.assertIn("HATA: 0", sonuc.stdout)

    def test_kotu_metin_yakalanir(self):
        sonuc = calistir("denetle.py", ORNEK / "kotu.md")
        self.assertEqual(sonuc.returncode, 1)
        for kod in ("H2", "C4", "C3", "C6", "C7", "Y1", "K3", "K5"):
            self.assertIn(f"] {kod} ", sonuc.stdout, f"{kod} bulunamadı")

    def test_temiz_ornek_bulgu_vermez(self):
        sonuc = calistir("denetle.py", ORNEK / "sade.md")
        self.assertIn("HATA: 0  UYARI: 0", sonuc.stdout)

    def test_standart_girdi(self):
        sonuc = subprocess.run(
            [sys.executable, str(BETIK / "denetle.py"), "-"],
            input="Sistem veri toplamaktadır.", capture_output=True, text=True, encoding="utf-8",
        )
        self.assertIn("toplamaktadır", sonuc.stdout)


class KarsilastirmaTesti(unittest.TestCase):
    def test_degisen_ve_eksik_degerler(self):
        sonuc = calistir("cikar.py", ORNEK / "kaynak.md", "--karsilastir", ORNEK / "sade.md")
        self.assertEqual(sonuc.returncode, 1)
        self.assertIn("0,2 mm", sonuc.stdout)
        self.assertIn("12 dakika", sonuc.stdout)
        self.assertIn("0,5 mm", sonuc.stdout)

    def test_ayni_metin_temiz(self):
        sonuc = calistir("cikar.py", ORNEK / "kaynak.md", "--karsilastir", ORNEK / "kaynak.md")
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)

    def test_esanlamli_supesi(self):
        sonuc = calistir("cikar.py", ORNEK / "kaynak.md")
        self.assertIn("makine", sonuc.stdout)
        self.assertIn("ünite", sonuc.stdout)


if __name__ == "__main__":
    unittest.main()
