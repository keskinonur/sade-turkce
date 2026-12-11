# Sade Türkçe (STE-TR)

[![ci](https://github.com/keskinonur/sade-turkce/actions/workflows/ci.yml/badge.svg)](https://github.com/keskinonur/sade-turkce/actions/workflows/ci.yml)

Türkçe metni sade, kısa ve herkesin anlayacağı biçimde yazan bir [Agent Skill](https://agentskills.io). Model ASD-STE100'dür (Simplified Technical English). Okur sahadaki teknisyen de olabilir, konusunda doktoralı mühendis de. İki okur da metni bir kez okuyup doğru anlamalı.

*English summary at the end.*

## Ne yapar

Skill üç işte kullanılır:

- **Yaz:** Yeni metni kurallara göre yazar.
- **Sadeleştir:** Var olan metni yeniden yazar. Değişiklikleri ve kontrol edilecek yerleri listeler.
- **Denetle:** Metni değiştirmez. Sorunları kural koduyla listeler.

Sade metin bilgi kaybetmez. Sayı, birim, tolerans, isim ve teknik terim aynen kalır. Değişen şey cümlenin kuruluşudur.

Önce:

> Makinenin bakım işlemlerinin gerçekleştirilmesine başlanmadan önce, enerji beslemesinin ana şalterin 0 konumuna getirilmesi vasıtasıyla kesilmiş olduğundan emin olunması ve kilitleme-etiketleme prosedürünün uygulanması gerekmektedir.

Sonra:

> UYARI: Bakıma başlamadan önce enerjiyi kesin.
> 1. Ana şalteri 0 konumuna getirin.
> 2. Kilitleme ve etiketleme prosedürünü uygulayın.
> 3. Enerjinin kesildiğini kontrol edin.

## Kurallar

Kurallar STE gibi kodludur. Her bulgu hangi kurala dayandığını söyler.

| Kod | Konu | Örnek |
|---|---|---|
| H | Harf ve yazım | Türk alfabesi eksiksiz, şapkalı harf yok, ondalık virgül |
| K | Kelime | Bir kavram için bir kelime, belirsiz nicelik yok |
| C | Cümle | Talimatta en fazla 15, açıklamada en fazla 20 kelime, etken çatı |
| T | Talimat | Emir kipi, bir adımda bir eylem, uyarı adımdan önce |
| U | Uyarı | TEHLİKE, UYARI, DİKKAT, ÖNEMLİ, NOT |
| P | Paragraf | Önce sonuç, en fazla 6 cümle |
| Y | Yapay zeka kalıpları | "X değil, Y" karşıtlığı, şişirme, özet kapanış |

Tam liste [`skills/sade-turkce/SKILL.md`](skills/sade-turkce/SKILL.md) dosyasındadır.

## Büyüklüğe göre çalışma

| Kademe | Ölçüt | Hazırlık |
|---|---|---|
| Küçük | Tek metin, 300 kelimeye kadar | Sözlük yok |
| Orta | Tek belge, 300 ile 3.000 kelime | Terim ve değer çıkarımı, kaynak ile sade metin karşılaştırması |
| Büyük | Birden çok belge, oturum ya da yazar | `terimler.md` proje sözlüğü, her bölümde denetim |

## Kurulum

### claude.ai ve Claude Desktop

1. [Releases](https://github.com/keskinonur/sade-turkce/releases) sayfasından son sürümün `sade-turkce.zip` dosyasını indirin.
2. Ayarlarda kod çalıştırma ve dosya oluşturma özelliğinin açık olduğunu kontrol edin. Skill'ler bu özellik olmadan çalışmaz.
3. "Customize" sayfasında "Skills" bölümünü açın.
4. "+" düğmesine basın, skill oluşturmayı seçin, sonra skill yüklemeyi seçin.
5. `sade-turkce.zip` dosyasını seçin.

Claude Desktop aynı hesabı kullanır. Skill'i bir kez yüklemeniz yeterli. Menü adları değişebilir. Güncel adımlar için [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) sayfasına bakın.

### Claude Code

Claude Code içinde iki komut çalıştırın:

```
/plugin marketplace add keskinonur/sade-turkce
/plugin install sade-turkce@sade-turkce
```

Güncellemek için:

```
claude plugin update sade-turkce@sade-turkce
```

Eklenti sistemi kullanmak istemezseniz `skills/sade-turkce` klasörünü `~/.claude/skills/` altına kopyalayın.

### Takım ve kurum hesapları

Team ve Enterprise planlarında kurum sahibi zip dosyasını kurum ayarlarından bir kez yükleyebilir. Skill böylece kurumdaki herkese açılır. Ayrıntılar: [Provision and manage skills for your organization](https://support.claude.com/en/articles/13119606-provision-and-manage-skills-for-your-organization).

### skills.sh ve başka ajanlar

Skill, [Agent Skills](https://agentskills.io/specification) açık standardına uyar. [skills.sh](https://skills.sh) CLI'yi kullanarak Codex, Cursor, Gemini CLI gibi araçlara kurabilirsiniz:

```
npx skills add keskinonur/sade-turkce
```

CLI desteklemeyen bir araçta `skills/sade-turkce` klasörünü aracın skill klasörüne kopyalayın.

## Betikleri tek başına kullanma

İki betik de yalnız Python 3 standart kütüphanesini kullanır.

```bash
# Metni denetle
python3 skills/sade-turkce/scripts/denetle.py metin.md

# Birden çok dosyayı denetle, UYARI bulunca da 1 ile çık (CI için)
python3 skills/sade-turkce/scripts/denetle.py bolum1.md bolum2.md --fail-on uyari

# Talimat metnini denetle: her cümle en fazla 15 kelime
python3 skills/sade-turkce/scripts/denetle.py talimat.md --tur talimat

# Proje sözlüğüyle denetle
python3 skills/sade-turkce/scripts/denetle.py metin.md --sozluk terimler.md

# Terimleri ve korunacak değerleri çıkar
python3 skills/sade-turkce/scripts/cikar.py kaynak.md

# Kaynak ile sade metni karşılaştır
python3 skills/sade-turkce/scripts/cikar.py kaynak.md --karsilastir sade.md
```

`denetle.py` bulguları üç seviyede verir:

| Seviye | Anlamı | Örnek |
|---|---|---|
| HATA | Kesin yazım hatası | ASCII Türkçe (H1), şapkalı harf (H2) |
| UYARI | Düzeltilmesi gereken yer; betik yanılabilir | Uzun cümle, bürokratik kip, yapay zeka kalıbı |
| BİLGİ | Gözden geçirilecek yer | Ondalık nokta, kıvrık tırnak |

| Seçenek | İşi |
|---|---|
| `--fail-on hata` ya da `--fail-on uyari` | Hangi seviyede 1 ile çıkacağını seçer. Varsayılan: `hata` |
| `--tur talimat`, `aciklama` ya da `yazisma` | Metin türünü seçer. Seçilmezse yalnız numaralı adımlar talimat sayılır |
| `--sapka-izin` | Şapkalı harfe izin verir |
| `--sozluk terimler.md` | Ek sözlük kullanır |
| `--json` | JSON çıktı verir |

Betik tablo hücrelerini de denetler. Başlığı "Kaçın" ya da "Eşanlamlı" ile başlayan sözlük tablolarını atlar. Başka dilde bir bölümü `<!-- denetle: kapat -->` ve `<!-- denetle: aç -->` satırları arasına alabilirsiniz.

`cikar.py --karsilastir` eksik değer, birim farkı, eksik uyarı ya da seviyesi düşmüş uyarı bulursa 1 ile çıkar. İki betik de dosyayı okuyamazsa 2 ile çıkar. Bu yüzden iki betik de CI içinde çalışabilir.

## Katkı

En kolay katkı sözlüğe kelime eklemektir. Kelime listeleri [`skills/sade-turkce/references/sozluk.md`](skills/sade-turkce/references/sozluk.md) içindeki tablolardadır. Tablo kuralları dosyanın başında yazar. Betikler bu tabloları doğrudan okur.

Yeni sürüm için `.claude-plugin/plugin.json` içindeki `version` değerini artırın. Değişiklik `main` dalına girince CI etiketi ve sürümü oluşturur, `sade-turkce.zip` dosyasını Releases sayfasına koyar.

Değişiklikten sonra testleri çalıştırın:

```bash
python3 -m unittest discover -s tests -v
```

Hata bildirimi ve öneri için GitHub Issues kullanın. Yanlış alarm veren bir kelime bulursanız, kelimeyi ve cümleyi yazın.

## Lisans

`Apache-2.0`. Ayrıntı: [LICENSE](LICENSE).

<!-- denetle: kapat -->
## English summary

Sade Türkçe (STE-TR) is an Agent Skill that brings the ideas of ASD-STE100 Simplified Technical English to Turkish. It writes, simplifies and audits Turkish text so that both a field technician and a PhD engineer can read it once and act on it correctly. It keeps every number, unit, tolerance and technical term, uses the full Turkish alphabet without circumflex letters, and removes long nested sentences, bureaucratic verb forms and common AI writing patterns. For larger documents it builds a project glossary and checks that no values or warnings were lost. Two dependency-free Python scripts audit text and compare source and simplified versions. Install it on claude.ai or Claude Desktop by uploading the release zip, or in Claude Code with `/plugin marketplace add keskinonur/sade-turkce`.
<!-- denetle: aç -->
