# Sade Türkçe (STE-TR)

[![ci](https://github.com/keskinonur/sade-turkce/actions/workflows/ci.yml/badge.svg)](https://github.com/keskinonur/sade-turkce/actions/workflows/ci.yml)

Türkçe metni sade, kısa ve herkesin anlayacağı biçimde yazan bir [Agent Skill](https://agentskills.io). Model ASD-STE100'dür (Simplified Technical English). Okur sahadaki teknisyen de olabilir, konusunda doktoralı mühendis de. İki okur da metni bir kez okuyup doğru anlamalı.

*English summary at the end.*

## Ne yapar

Skill üç işte kullanılır:

- **Yaz:** Yeni metni kurallara göre yazar.
- **Sadeleştir:** Var olan metni yeniden yazar. Değişiklikleri ve kontrol edilecek yerleri listeler.
- **Denetle:** Metni değiştirmez. Sorunları kural koduyla listeler.

Sade metin bilgi kaybetmez. Sayı, birim, tolerans, isim ve teknik terim aynen kalır. Olumsuzluk ve ihtiyat da korunur: "açmayın" kelimesi "açın" olmaz, "olabilir" kelimesi "olur" olmaz. Değişen şey cümlenin kuruluşudur.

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
| H | Harf ve yazım | Türk alfabesi eksiksiz, şapkalı harf yok, ondalık virgül, "ve" önünde virgül yok |
| K | Kelime | Bir kavram için bir kelime, belirsiz nicelik yok |
| C | Cümle | Talimatta en fazla 15, açıklamada en fazla 20 kelime, etken çatı |
| T | Talimat | Emir kipi, bir adımda bir eylem, uyarı adımdan önce |
| U | Uyarı | TEHLİKE, UYARI, DİKKAT, ÖNEMLİ, NOT |
| B | Bilgi koruma | Kesinlik derecesi, olumsuzluk, eksik bilgi için yer tutucu, bilgi biçimden önce gelir |
| P | Paragraf | Önce sonuç, en fazla 6 cümle |
| N | Ton | Doğrudan giriş, suçlamayan soru, nezaket kalır, vurgu artmaz |
| Y | Yapay zeka kalıpları | "X değil, Y" karşıtlığı, şişirme, özet kapanış |

Tam liste [`skills/sade-turkce/SKILL.md`](skills/sade-turkce/SKILL.md) dosyasındadır.

### Şapkalı harf neden yok

TDK bazı kelimelerde şapkalı harfi korur: `hâlâ`, `kâr`, `resmî`. Bu skill şapkalı harf kullanmaz: hala, kar, resmi. Okur bu harfleri gündelik hayatta yazmaz ve okurken onlara ihtiyaç duymaz. Bu bilinçli bir tercihtir. TDK'ye uyan araçlarla birlikte kullanıyorsanız şapka kuralını o araçta kapatın; yoksa iki araç birbirinin düzelttiğini bozar.

## Büyüklüğe göre çalışma

| Kademe | Ölçüt | Hazırlık |
|---|---|---|
| Küçük | Tek metin, 300 kelimeye kadar | Sözlük yok |
| Orta | Tek belge, 300 ile 3.000 kelime | Terim ve değer çıkarımı, kaynak ile sade metin karşılaştırması |
| Büyük | Birden çok belge, oturum ya da yazar | `terimler.md` proje sözlüğü, her bölümde denetim |

## Kurulum

### claude.ai ve Claude Desktop

Önce ayarlarda kod çalıştırma ve dosya oluşturma özelliğinin açık olduğunu kontrol edin. Skill'ler bu özellik olmadan çalışmaz.

Repoyu marketplace olarak ekleyin. Bu yolda yeni sürümler de gelir:

1. Kenar çubuğunda "Plugins" sayfasını açın. Eski arayüzde bu sayfanın adı "Customize" idi.
2. "Add" düğmesine basın, sonra "Add marketplace" seçin.
3. Depo adına `keskinonur/sade-turkce` yazın.
4. Listeden `sade-turkce` eklentisini ekleyin.

Zip dosyasıyla da kurabilirsiniz: [Releases](https://github.com/keskinonur/sade-turkce/releases) sayfasından `sade-turkce.zip` dosyasını indirin. "Plugins" sayfasında "Add", sonra "Upload plugin" seçin ve dosyayı yükleyin.

Claude Desktop aynı hesabı kullanır. Bir kez kurmanız yeterli. Menü adları değişebilir. Güncel adımlar: [Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude), [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

### Skill desteklemeyen sohbet araçları

ChatGPT özel GPT'leri, Claude Projects ya da Google AI Studio gibi yerlerde skill klasörü yüklenemez. Bu yerler için her sürümde tek dosyalık bir kopya var: Releases sayfasındaki `sade-turkce-tam.md`. Dosyayı projenin talimat ya da bilgi alanına ekleyin. Kurallar çalışır, betikler çalışmaz. Model bu durumda kontrol listesini elle uygular.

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

Team ve Enterprise planlarında kurum sahibi repoyu bir kez ekler. "Organization settings > Plugins & skills" sayfasında "Marketplaces" sekmesini açın. "Add plugins" ve ardından "Sync from GitHub" seçin. Depo adına `keskinonur/sade-turkce` yazın.

Eklenti kurumdaki herkese açılır. Kurum hesabıyla giriş yapanlarda Claude Code'a da gelir. Ayrıntılar: [Manage plugins for your organization](https://support.claude.com/en/articles/13837433-manage-plugins-for-your-organization).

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

Betik tablo hücrelerini de denetler. Başlığı "Kaçın" ya da "Eşanlamlı" ile başlayan sözlük tablolarını atlar. İngilizce cümleleri kendisi ayırıp atlar.

Yanlış alarmı bir yorum satırıyla susturabilirsiniz. Susturulan bulgu sayısı raporda görünür:

```markdown
<!-- denetle: sonraki-satır C3 -->
Rapor kalite bölümü tarafından onaylanır.

<!-- denetle: kapat C6 C7 -->
... bu bölümde C6 ve C7 bulguları gösterilmez ...
<!-- denetle: aç C6 C7 -->

<!-- denetle: kapat -->
... bu bölüm hiç denetlenmez ...
<!-- denetle: aç -->
```

`cikar.py --karsilastir` olumsuzluk, zorunluluk, olasılık ve birinci çoğul şahıs kelimelerini de sayar. Olumsuzluk azalırsa HATA verir, çünkü "açmayın" kelimesinin "açın" olması en tehlikeli sadeleştirme hatasıdır. Kesinlik ya da zorunluluk değişirse UYARI verir. Sade metinde yeni bir birinci çoğul şahıs ("-acağız", "-ıyoruz", "ekibimiz") varsa da UYARI verir. Bu, uydurma bir öznenin işareti olabilir. Sade metindeki `[EKSİK: ...]` yer tutucularını ayrıca listeler.

Olumsuzluk yalnız soru cümlelerinde azaldıysa HATA yerine UYARI verir: "Neden kullanılmadı?" sorusu "Kullanmayı zorlaştıran bir şey var mı?" olabilir (N2). Düşen bir yasak bu indirimden yararlanmaz. Belge ya da parça kodu ("ÖRN-07-02", "Loctite-243") düşerse ya da değişirse UYARI verir.

Eksik değer, birim farkı, eksik uyarı, seviyesi düşmüş uyarı ya da azalan olumsuzluk bulursa 1 ile çıkar. İki betik de dosyayı okuyamazsa 2 ile çıkar. Bu yüzden iki betik de CI içinde çalışabilir.

## Katkı

En kolay katkı sözlüğe kelime eklemektir. Kelime listeleri [`skills/sade-turkce/references/sozluk.md`](skills/sade-turkce/references/sozluk.md) içindeki tablolardadır. Tablo kuralları dosyanın başında yazar. Betikler bu tabloları doğrudan okur.

Yeni sürüm için `.claude-plugin/plugin.json` içindeki `version` değerini artırın. Değişiklik `main` dalına girince CI etiketi ve sürümü oluşturur, `sade-turkce.zip` dosyasını Releases sayfasına koyar.

Değişiklikten sonra testleri çalıştırın:

```bash
python3 -m unittest discover -s tests -v
```

Betik testleri yalnız betikleri sınar. Skill'in davranışını sınayan senaryolar `evals/` altındadır. Örneğin bir senaryo, modelin eksik bir tork değerini uydurmadığını denetler. Claude Code ile çalıştırmak için repo klasöründe `claude plugin eval . --allow-tools Write,Edit,Bash` komutunu kullanın. Bu komut gerçek model çağrısı yapar ve ücretlidir.

`evals-yargic/` klasörü yargıcın kendisini sınar: kararı bilinen çıktılarla ölçütlerin doğru karar verdiğini denetler. Çalıştırmak için `--eval-dir evals-yargic --ablation none` ekleyin.

Değişiklik geçmişi [CHANGELOG.md](CHANGELOG.md) dosyasındadır.

Hata bildirimi ve öneri için GitHub Issues kullanın. Yanlış alarm veren bir kelime bulursanız, kelimeyi ve cümleyi yazın.

## Benzer projeler

Türkçe için başka iki açık kaynak skill var. Amaçları farklıdır, birbirini tamamlarlar:

| Proje | Amaç | Ne zaman |
|---|---|---|
| [yontu](https://github.com/senrecep/yontu) | Genel Türkçe metinde yapay zeka kalıpları, TDK yazım ve noktalama denetimi, 28 türe göre üslup | Blog, akademik metin, haber, arayüz metni |
| [turkish-anti-ai-skill](https://github.com/yucezerey/turkish-anti-ai-skill) | Yapay zeka Türkçesini doğal, ritimli düzyazıya çevirme | Blog, deneme, kurumsal yazı |
| sade-turkce | Kontrollü teknik dil: talimat, uyarı, terim tutarlılığı, bilgi koruma | Saha, bakım, güvenlik ve teknik belgeler |

İki proje de TDK'ye uyar ve şapkalı harf kullanır. Bu skill kullanmaz. Aynı hesapta birlikte kuruluysa bir istekte ikisi birden yüklenebilir. O durumda hangi skill'in kullanılacağını isteğinizde belirtin.

Sürüm 1.2.0 bu iki projeden fikir aldı. Kod alınmadı. Alınan fikirler:

- olumsuzluk ve kesinlik denetimi
- metin içi yer tutucu
- kural koduyla susturma
- İngilizce cümle ayırma
- tekdüzelik ölçüsü
- tek dosyalık sürüm

İki projeye de teşekkürler.

## Lisans

`Apache-2.0`. Ayrıntı: [LICENSE](LICENSE).

<!-- denetle: kapat -->
## English summary

Sade Türkçe (STE-TR) is an Agent Skill that brings the ideas of ASD-STE100 Simplified Technical English to Turkish. It writes, simplifies and audits Turkish text so that both a field technician and a PhD engineer can read it once and act on it correctly. It keeps every number, unit, tolerance and technical term, keeps negation and hedging intact, uses the full Turkish alphabet without circumflex letters, and removes long nested sentences, bureaucratic verb forms and common AI writing patterns. For larger documents it builds a project glossary and checks that no values, warnings or negations were lost. Two dependency-free Python scripts audit text and compare source and simplified versions. Install it on claude.ai or Claude Desktop by adding `keskinonur/sade-turkce` as a plugin marketplace, or in Claude Code with `/plugin marketplace add keskinonur/sade-turkce`. A single-file version for tools without skill support ships with every release.
<!-- denetle: aç -->
