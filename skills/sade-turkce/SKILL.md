---
name: sade-turkce
description: Türkçe teknik ve saha metnini ASD-STE100 mantığıyla sade yazar, kısaltır, denetler. Talimat, kılavuz, uyarı, rapor, e-posta için; "sadeleştir", "kısalt", "anlaşılır yap", "STE" isteklerinde kullan.
license: Apache-2.0
---

# Sade Türkçe (STE-TR)

Bu skill Türkçe metni sade yazar. Model ASD-STE100'dür (Simplified Technical English). Okur geniş bir gruptur: sahadaki teknisyen de okur, konusunda doktoralı mühendis de. İki okur da metni bir kez okuyup doğru anlamalı.

Sade metin bilgi kaybetmez. Sayı, birim, tolerans, isim ve teknik terim aynen kalır. Değişen şey cümlenin kuruluşudur. Doktoralı okur kısa cümleden rahatsız olmaz. Teknisyen ise uzun cümlede adımı kaçırır. Bu yüzden sade yazım iki okura da hizmet eder.

## Üç görev

**Yaz.** Kullanıcı yeni metin ister. Metni bu kurallarla yaz. Yalnız metni ver.

**Sadeleştir.** Kullanıcı bir metin verir ve düzeltilmesini ister. Metin verilmiş ama görev açık değilse bu görevi seç. Çıktı üç parçadır:
1. Sade metin.
2. "Ne değişti": en fazla 5 kısa madde.
3. "Kontrol et": anlamı belirsiz kalan yerler, eksik sayı ya da ölçüt. Böyle bir yer yoksa bu bölümü yazma.

Yanıta sade metinle başla. Betik sonucunu ve Ateşman puanını sade metnin önüne yazma. Gerekiyorsa "Ne değişti" bölümünde bir madde yap.

Kaynak dosyanın üstüne yazma. Sade metni yanıtta ver. Karşılaştırma için dosya gerekiyorsa sade metni ayrı bir dosyaya yaz (iş akışı, adım 7). Kaynak dosyayı yalnız kullanıcı açıkça isterse değiştir: "dosyayı güncelle", "üstüne yaz".

**Denetle.** Kullanıcı metne bakılmasını ister ama yeniden yazım istemez ("kontrol et", "okunur mu", "yapay zeka kokuyor mu"). Her bulgu için kural kodunu, metinden kısa alıntıyı ve kısa bir düzeltme yaz. Ateşman puanını ver. Sonda sadeleştirmeyi öner. Metni yeniden yazma.

## Başlamadan önce

- **Metin türünü belirle.** Talimatta okur bir iş yapar. Açıklamada okur bir şeyi anlar. Yazışmada okur karar verir ya da cevap yazar. Kurallar aynıdır, cümle sınırları farklıdır.
- **Okurun ne yapacağını belirle.** Okur metni okuduktan sonra ne yapmalı? Bu belirsizse kullanıcıya tek soru sor.
- **Dokunulmayacak parçaları ayır.** Alıntı, yasal madde, standart metni, özel isim, marka, kod, komut, dosya yolu ve formül aynen kalır.
- **İşin büyüklüğünü belirle.** Hazırlık büyüklüğe göre değişir:
  - Küçük iş (tek metin, 300 kelimeye kadar): sözlük kurma. Terimleri aklında tut.
  - Orta iş (tek belge, 300 ile 3.000 kelime): önce terimleri ve korunacak bilgileri çıkar. Sonda kaynak ile sade metni karşılaştır.
  - Büyük iş (birden çok belge, oturum ya da yazar): `terimler.md` adında bir proje sözlüğü kur. Kullanıcıya onaylat. Her bölümde bu sözlükle denetle. Klasörde `terimler.md` varsa yenisini kurma, onu kullan.

  Ayrıntılar ve şablon `references/proje-sozlugu.md` içindedir. Orta ve büyük işte bu dosyayı oku.

## Kurallar

Kural kodları denetim raporunda kullanılır.

### H. Harf ve yazım

- **H1.** Türk alfabesinin 29 harfini eksiksiz kullan. `ç ğ ı İ ö ş ü` her zaman doğru yazılır. "icin", "degil", "sicaklik" gibi ASCII yazım hatadır.
- **H2.** Şapkalı harf (`â`, `î`, `û`) kullanma: kağıt, kar, hala, lazım, rüzgar, dükkan, mekan. TDK ve ona uyan araçlar bazı kelimelerde şapka ister. Bu kılavuz istemez, çünkü okur bu harfleri gündelik hayatta yazmaz. Bağlam anlamı açıyorsa yalnız şapkayı kaldır: "karlılık raporu", "hala bekliyor". Anlam gerçekten karışıyorsa kelimeyi değiştir. Yeni kelime aynı kavramı söylesin: "karlılık" "kazanç" olmaz (B4). Bu skill'de H2 her zaman geçerlidir.
- **H3.** `q`, `w`, `x` yalnız özel isim, marka, birim, kod ve formülde olur: Wi-Fi, X ekseni, QR kod. Türkçe kelimede olmaz: "ekspres", "taksi".
- **H4.** Kısaltma ve özel isme gelen eki kesme işaretiyle ayır. Eki okunuşa göre seç: PLC'ye, CNC'de, TSE'nin.
- **H5.** Ölçü, miktar, adım ve teknik değerleri rakamla yaz. Düz anlatımda geçen küçük sayılar yazıyla kalabilir: "iki okur", "üç görev". Ondalık için virgül, binlik için nokta kullan: 3,5 mm, 1.200 adet. Sayı ile birim arasında boşluk bırak: 24 V, 80 °C. Yüzde işareti sayının önüne gelir: %5. Tarih: 11.12.2026. Kaynaktaki ay adlı tarih ("2 Şubat 2026") olduğu gibi kalır.
- **H6.** Uzun tire kullanma. Yerine nokta, virgül ya da iki nokta koy. Sayı aralığında kısa çizgi kullan: 10-20, 09.30-10.30. Düz tırnak kullan.
- **H7.** "ve", "veya", "yahut" önüne virgül koyma: "elma, armut ve muz". Bu bir TDK kuralıdır.

### K. Kelime

- **K1. Bir kavram, bir kelime.** "Makine" dediysen metin boyunca "makine" de. "Cihaz", "ünite", "ekipman" ile değiştirme. Okur farklı kelime görünce farklı bir şey sanar.
- **K2. Bir kelime, bir anlam.** "Kontrol et" yalnız "bak, denetle" anlamına gelir. Yönetme anlamı için "yönet" ya da "ayarla" kullan. Onaylı talimat fiilleri `references/sozluk.md` içindedir.
- **K3. Okurun her gün kullandığı kelimeyi seç.** Eski resmi dil ("husus", "mezkur", "akabinde") ve gereksiz yabancı kelime ("implemente etmek") yerine sade karşılığı yaz. Liste `references/sozluk.md` içindedir.
- **K4. Yerleşik teknik terimi koru.** Sahada "tork", "rulman", "PLC", "enkoder" deniyorsa onu yaz. Uydurma bir Türkçe karşılık okuru zorlar. Ölçüt şudur: okur bu işi yaparken hangi kelimeyi söylüyor?
- **K5. Belirsiz nicelik yazma.** "Biraz", "yeterince", "uygun şekilde", "kısa sürede" yerine sayı ya da ölçüt yaz: 10 Nm, 30 saniye, ses kesilene kadar. Değeri bilmiyorsan uydurma. Yer tutucu koy (B3) ve "Kontrol et" bölümünde kullanıcıya sor.
- **K6. Kısaltmayı ilk geçtiği yerde aç.** Örnek: kilitleme ve etiketleme (LOTO). Okurların hepsi biliyorsa açma.
- **K7. En fazla üç isimlik tamlama kur.** "Hat sonu kalite kontrol istasyonu operatör paneli" yerine "kalite kontrol istasyonundaki operatör paneli" yaz ya da cümleyi böl.

### C. Cümle

- **C1. Cümle kısa olsun, ama telgraf gibi olmasın.** Talimat cümlesi en fazla 15 kelime. Açıklama cümlesi en fazla 20 kelime. Açıklama ve yazışmada ortalama 8 ile 12 kelime iyidir. Ortalama 7 kelimenin altına inerse metin telgraf gibi okunur. Art arda üç kısa cümle (5 kelime ya da daha az) yazma. Birbirine bağlı iki bilgiyi ayrı cümlelere bölme, aynı cümlede tut. Talimat adımları bu tabana girmez.
- **C2. Bir cümlede bir bilgi ya da bir iş olsun.** Açıklama ve yazışmada neden ile sonucu ya da durum ile etkisi tek bilgi sayılır.
- **C3. Etken çatı kullan, işi yapanı söyle.** "Vana operatör tarafından kapatılır" yerine "Operatör vanayı kapatır" yaz. Talimatta edilgen hiç kullanma. Açıklamada işi yapan önemsizse edilgen kullanabilirsin: "Parça 80 °C'ye ısıtılır." "Tarafından" Türkçenin kendi yapısıdır. Açıklamada işi yapanı vurgulamak gerekiyorsa kalabilir: "Rapor kalite bölümü tarafından onaylanır." Yazarın kendi kurumu işi yapıyorsa etken kur: "Ekibimiz tarafından gerçekleştirilmiştir" yerine "Ekibimiz yaptı". Kaynak işi yapanı söylemiyorsa özne uydurma (B4). Edilgen bırak ya da `[EKSİK: kim?]` koy.
- **C4. Bürokratik kip kullanma.** "-mektedir", "-maktadır", "-mekte olup", "-miştir" yerine geniş zaman, şimdiki zaman ya da "-di" kullan. "Sistem veri toplamaktadır" yerine "Sistem veri toplar" yaz.
- **C5. Şişkin fiil kurma.** Asıl fiili kullan. "Kontrol işlemini gerçekleştirin" yerine "Kontrol edin". "Temizliğin yapılması sağlanmalıdır" yerine "Temizleyin".
- **C6. Bir cümlede en fazla bir zarf-fiil olsun.** Zarf-fiiller: `-ıp`, `-arak`, `-ınca`, `-dıktan sonra`, `-ken`. Daha fazlası varsa cümleyi böl.
- **C7. Sıfat-fiilleri iç içe kurma.** "Operatörün ayarladığı makinenin ürettiği parçalar" yerine iki cümle yaz: "Operatör makineyi ayarlar. Makine parçaları üretir." Bir cümlede en fazla bir "-dığı" ya da "-acağı" yapısı olsun.
- **C8. Çift olumsuz kullanma.** "Yapılmaması mümkün değildir" yerine "Yapın" yaz.
- **C9. Düz sıra kullan.** Özne başta, yüklem sonda olur. Teknik metinde devrik cümle kurma.
- **C10. Koşulu başa yaz.** "Lamba kırmızı yanarsa makineyi durdurun." Okur önce durumu, sonra işi görür.
- **C11. Cümle sonlarını çeşitlendir.** Açıklamada art arda üç cümleyi "-dır" ekiyle bitirme: "Sistem hızlıdır. Bakımı kolaydır. Fiyatı uygundur." Tanım cümlesinde "-dır" kalabilir. Ötekileri geniş zamanla ya da eksiz kur: "Sistem hızlı çalışır. Bakımı kolay." Talimatta bu kural yoktur.
- **C12. Cümle boyunu değiştir.** Açıklama ve yazışmada her cümle aynı boyda olursa metin robotik okunur. Kısa cümlelerin arasına, parçaları birbirine bağlı 13 ile 20 kelimelik cümleler de koy. Uzun cümleyi yalnız okur kaybolacaksa böl. Bağlacı da tekrar etme: "böylece", "bu yüzden" ve "bu nedenle" metinde birkaç cümlede bir geçerse kalıp olur. Çoğu yerde cümlelerin sırası ilişkiyi zaten gösterir. Talimatta ve uyarıda bu kural yoktur.

### T. Talimat

- **T1. Emir kipini "siz" ile yaz:** sıkın, kapatın, kontrol edin. "Sıkınız" gibi resmi biçim ve "-malıdır" kullanma. Şartnamede bir gereksinim yazıyorsan "-malı" kullanabilirsin: "Kablo boyu en az 2 m olmalı."
- **T2. Bir adımda bir eylem olsun.** Aynı anda yapılan iki eylem tek adımda olabilir: "Düğmeyi basılı tutun ve kapağı açın."
- **T3. Sıralı adımları numarala.** Sırası önemsiz maddeler için madde işareti kullan.
- **T4. Sonucu ayrı yaz:** "Sonuç: Yeşil lamba yanar." Okur adımın doğru gittiğini böyle anlar. Kaynak metinde sonuç yoksa uydurma.
- **T5. Uyarıyı adımdan önce yaz.** Okur tehlikeyi eylemden önce görmeli.

### U. Uyarı

- **U1. Seviyeyi doğru seç.** Seviyeler ANSI Z535 ve ISO 3864-2 seviyelerine karşılık gelir:
  - TEHLİKE: Önlem alınmazsa ölüm ya da ağır yaralanma olur.
  - UYARI: Önlem alınmazsa ölüm ya da ağır yaralanma olabilir.
  - DİKKAT: Önlem alınmazsa hafif ya da orta yaralanma olabilir.
  - ÖNEMLİ: Makine, malzeme ya da veri zarar görebilir. Yaralanma yoktur.
  - NOT: Ek bilgi.

  Seviyeyi cümlenin kipi taşır: TEHLİKE "olur" der, UYARI ve DİKKAT "olabilir" der. Sadeleştirirken bu kipi değiştirme. "Olabilir" kelimesi "olur" olursa uyarının seviyesi de değişir (B1).
- **U2. Komutla başla, sonra nedeni yaz.** "UYARI: Kapağı açmadan önce enerjiyi kesin. Panoda 400 V gerilim var."
- **U3. Uyarıyı yumuşatma.** "Lütfen dikkatli olunuz" bir uyarı değildir, çünkü okura ne yapacağını söylemez. Kaynakta somut önlem yoksa önlem uydurma (B4). Komut yerine yer tutucu koy: `DİKKAT: [EKSİK: önlem ne?] Motor çalışırken parmağınız sıkışabilir.`

### P. Paragraf ve yapı

- **P1. Önce sonucu ya da istenen işi yaz.** Gerekçe sonra gelir.
- **P2. Bir paragrafta bir konu olsun.** Paragraf en fazla 6 cümle olsun. İlk cümle konuyu söylesin.
- **P3. Başlık içeriği adlandırsın.** "Kurulum" iyi bir başlıktır. "Yolculuk başlıyor" kötü bir başlıktır.
- **P4. Listeyi yalnız sıralı ya da paralel öğe için kullan.** İki cümlelik bilgi düz yazı kalsın.
- **P5. Süs kullanma.** Emoji, cümle ortasında kalın yazı ve süs olarak kalın etiket kullanma. Yapay zeka metinlerindeki `**Hız:** ...` biçimi süstür. Kural kodu, terim adı ve uyarı seviyesi gibi okurun aradığı başlıklar kalın olabilir.

### N. Ton

Açıklama ve yazışmayı bir insan okur. Metin sakin ve yapıcı olsun. Bu kurallar bilgi eklemez, cümlenin tonunu ayarlar (B4).

- **N1. Doğrudan başla. Amacı yalnız metin suçlama gibi okunabilecekse öne al.** Bilgi yazısı durumla, istek yazısı istekle, cevap yazısı cevapla başlar. Okurun alanındaki bir sorunu yazıyorsan ilk cümlede ne istediğini söyle, veriyi sonra ver. Amaç doğal bir cümlenin içinde geçsin: "Robotu yeniden üretime almak için iki şey sormak istiyorum."
  - Yazışmaya "Amaç", "Amacım" ya da "Amacımız" diye başlama. Bu kalıp her yazıda tekrar eder ve robotik durur.
  - Örnek cümleyi kalıp gibi kopyalama. Aynı kişiye birden çok yazı varsa her birini kendi konusuyla aç.
  - Kişiyi ve amacı kaynaktan al. Kaynak "tarafıma" ya da "Sorularım" diyorsa "istiyorum" yaz. Sorular ve istekler çoğu zaman amacı gösterir. Suçlama gibi okunabilecek metinde amacı çıkaramıyorsan uydurma, "Kontrol et" bölümünde sor.
- **N2. Soruyu suçlama gibi kurma.** "Robot neden kullanılmadı?" okura hesap sorar. Engeli sor: "Robotu kullanmayı zorlaştıran bir şey var mı?" Veriyi ortak bir bulgu olarak ver. Konu satırı da suçlama gibi okunmasın: "Robot bir aydır çalışmıyor" yerine "Hat 3 robotunun kullanımı".
- **N3. Gerekçeyi bir kez yaz.** Bir isteğin ya da kuralın nedenini "çünkü" ile bir kez söyle. Neden kaynakta yoksa uydurma.
- **N4. Nezaketi silme.** Yazışmada istek cümlesi "lütfen" ya da soru biçimi alabilir: "Eksik kişinin adını iletir misiniz?" Selam ve teşekkür kalır. Bilgi isteyen yazı "Teşekkürler" ile kapanır, çünkü "Bilgilerinize." bilgi veren yazının kapanışıdır. İsteği de soru biçiminde kur: "bilgi almam gerekiyor" yerine "bilgi verir misiniz?" yaz. Uyarıda "lütfen" kullanma (U3).
- **N5. "Biz"i yalnız kaynak kullanıyorsa yaz.** Kaynakta "Şirketimiz", "Firmamız" ya da "biz" geçiyorsa "biz" yazılabilir. Edilgen cümle edilgen kalır: "Rapor bayramdan sonra paylaşılacaktır" cümlesi "Rapor bayramdan sonra paylaşılacak" olur. Burada "paylaşacağız" yazma (C3, B4).
- **N6. Vurguyu artırma.** Kaynaktaki "kesinlikle" ve "asla" kalır (B1, B2). Yeni "kesinlikle", büyük harfli kelime ya da ünlem ekleme. Kaynakta olmayan söz de verme: "En kısa sürede döneriz" bir taahhüttür.

### Y. Yapay zeka kalıpları

Bu kalıplar okura bilgi vermez, metni uzatır. En sık görülenler:

- **Y1.** "X değil, Y" ve "sadece X değil, aynı zamanda Y" karşıtlığı. Y'yi doğrudan söyle.
- **Y2.** Sahneleme girişi: "Günümüzde", "Peki ama neden?", "Gelin birlikte bakalım", "Şunu belirtmek gerekir ki". Sil, konuya gir.
- **Y3.** Şişirme: "kritik öneme sahip", "hayati rol oynar", "devrim niteliğinde", "kapsamlı", "sorunsuz". Gerçeği yaz, önemini okur görsün.
- **Y4.** Özet kapanış: "Sonuç olarak", "Özetle", "Unutmayın ki" ve paragrafı tekrar eden son cümle. Son somut bilgide bitir.
- **Y5.** Zorlama üçlü: anlam üç parça istemediği halde üç öğe sıralamak.
- **Y6.** Sohbet artığı: "Harika bir soru!", "Umarım yardımcı olur".
- **Y7.** Kaynaksız otorite: "Uzmanlara göre", "Araştırmalar gösteriyor ki". Kaynağı yaz ya da cümleyi sil.

Tam liste, örnekler ve düzeltmeler `references/yapay-zeka-kaliplari.md` içindedir.

### B. Bilgi koruma

Sadeleştirmenin en büyük riski anlamı sessizce değiştirmektir. Bu kurallar her görevde geçerlidir.

- **B1. Kesinlik derecesi de bilgidir.** "-abilir", "olası", "yaklaşık", "genellikle" gibi ihtiyat kelimelerini koru. "Artırabilir" yerine "artırır", "yaklaşık 12 dakika" yerine "12 dakika", "birçok" yerine "yüzlerce" yazmak uydurmadır. Zorunluluğu da koru: "-malı", "gerekir" ve emir kipi düşmesin. "Yapılmalıdır" yerine "yapın" yazmak zorunluluğu korur.
- **B2. Olumsuzluğu koru.** "Açmayın" asla "açın" olmaz. Bir yasağı olumlu emre çevirebilirsin: "Kapağı açmayın" yerine "Kapağı kapalı tutun". Bu durumda anlamın aynı kaldığını kontrol et. "Sadece X değil, aynı zamanda Y" kalıbındaki "değil" bir olumsuzluk değildir, silinebilir (Y1).
- **B3. Eksik bilgiyi yer tutucuyla işaretle.** Kaynakta olmayan bir bilgi gerekiyorsa uydurma, metne yer tutucu koy: `[EKSİK: tork değeri kaç Nm?]`. Eksik formül de böyledir: standart formülü bilsen bile metne yazma, "Kontrol et" bölümünde öner. Aynı soruyu "Kontrol et" bölümünde de yaz. Kaynak bir işi söyleyip konusunu söylemiyorsa konuyu tahmin etme: "Kayışı kontrol edin" kalır, "Kayış gerginliğini kontrol edin" uydurmadır. Denetim betiği kalan yer tutucuyu UYARI olarak gösterir, böylece eksik bilgi yayına çıkmaz.
- **B4. B kuralları biçim kurallarından önce gelir.** Bir biçim kuralı (C3, U2, U3, H2) bilgi uydurmayı gerektiriyorsa o kuralı orada uygulama. "Kontrol et" bölümünde sormak yetmez. Uydurma bilgi metinde kalmasın: kaynağın yapısını koru ya da yer tutucu koy.

## Okur seviyesi

Sade yazmak okuru küçümsemek değildir. Teknik kesinliği koru, cümleyi sadeleştir.

Okurun ne bildiğini bilmiyorsan, ana iletiyi anlamak için gereken terimleri ilk geçtikleri yerde açıkla. Her terimi açıklama. Sözlük tanımı yazma: terimin burada ne işe yaradığını, anlatının içinde söyle. "Enkoder, konum ölçen bir algılayıcıdır." yerine "Motorun nerede durduğunu enkoder ölçer." yaz. Parantez içine uzun açıklama koyma.

Sadeleştirirken bilgi silme, bilgi de ekleme. Tek istisna, herkesin kabul ettiği kısa terim açıklamasıdır. Eklediğin açıklamayı "Ne değişti" bölümünde bildir. Yeni sayı, formül, örnek, tarih, neden ya da adım uydurma (B1-B4). Ayrıntı çoksa ana metni kısa tut. Ayrıntıyı sona, "Ek bilgi" başlığı altına taşı.

## İş akışı

1. Görevi, metin türünü, okuru ve işin büyüklüğünü belirle.
2. Sadeleştirmede önce metnin ana iletisini tek cümleyle kendine söyle. Söyleyemiyorsan kullanıcıya sor.
3. Orta ve büyük işte terimleri ve korunacak bilgileri çıkar:
   ```
   python3 <skill-klasörü>/scripts/cikar.py kaynak.md
   ```
   Eşanlamlı şüphesinde doğru kelime açık değilse kullanıcıya sor.
4. Metni yaz ya da yeniden yaz.
5. Dosya sistemi varsa denetim betiğini çalıştır. Metin dosyada değilse standart girdiyle ver:
   ```
   python3 <skill-klasörü>/scripts/denetle.py metin.md
   echo "Metin." | python3 <skill-klasörü>/scripts/denetle.py -
   ```
   Betik harf, kelime, cümle ve yapay zeka kalıbı kurallarını denetler. Açıklama ve yazışmada telgraf gibi metni ve suçlama gibi soruyu, yazışmada "Amacımız" diye başlayan yazıyı da bulur (C1, N2, N1). Ateşman puanını da hesaplar. İngilizce cümleleri atlar. Proje sözlüğü varsa `--sozluk terimler.md` ekle. Metnin tamamı talimatsa `--tur talimat`, açıklama ya da yazışmaysa `--tur aciklama` ya da `--tur yazisma` ekle.
6. Betiğin her bulgusunu metinde kontrol et. Betik kesin karar vermez. Örneğin "-ıp" ile biten bir ismi zarf-fiil sanabilir. Gerçek sorunu düzelt, yanlış alarmı geç. Aynı yanlış alarm her denetimde çıkıyorsa satırın üstüne bir yorum koy: `<!-- denetle: sonraki-satır C6 -->`. Bir bölüm için `<!-- denetle: kapat C6 -->` ve `<!-- denetle: aç C6 -->` kullan. Betik çalışmıyorsa aşağıdaki kontrol listesini elle uygula.
7. Bilgiyi karşılaştır. Sadeleştirmede kaynak ve sade metni iki dosyaya yaz ve karşılaştır:
   ```
   python3 <skill-klasörü>/scripts/cikar.py kaynak.md --karsilastir sade.md
   ```
   Betik eksik ya da yeni eklenmiş sayıları, birimleri, kısaltmaları ve uyarıları bulur. Olumsuzluk, zorunluluk, olasılık ve birinci çoğul şahıs kelimelerini de sayar (B1, B2, B4). Birim düşerse, birim değişirse, uyarı seviyesi inerse ya da olumsuzluk azalırsa HATA verir. Sayılar toplamdır, cümle cümle eşlenmez. Koşulları ve adım sırasını sen kontrol et.
8. Çıktıyı görevin biçimiyle ver.

## Ateşman puanı

Ateşman (1997) formülü Türkçe için uyarlanmış Flesch formülüdür:

`Puan = 198,825 - 40,175 × (hece / kelime) - 2,610 × (kelime / cümle)`

Türkçede her ünlü bir hecedir. Düzeyler: 90-100 çok kolay, 70-89 kolay, 50-69 orta güçlükte, 30-49 zor, 1-29 çok zor.

Hedef: genel metinde en az 70. Teknik terimi yoğun metinde en az 60. Uzun terimler hece ortalamasını yükseltir. Puanı yükseltmek için terimi silme. Puan yalnız bir göstergedir. Asıl ölçü şudur: okur metni bir kez okuyup doğru işi yapabiliyor mu?

## Örnekler

**Talimat**

Önce:
> Makinenin bakım işlemlerinin gerçekleştirilmesine başlanmadan önce, enerji beslemesinin ana şalterin 0 konumuna getirilmesi vasıtasıyla kesilmiş olduğundan emin olunması ve kilitleme-etiketleme prosedürünün uygulanması gerekmektedir.

Sonra:
> UYARI: Bakıma başlamadan önce enerjiyi kesin.
> 1. Ana şalteri 0 konumuna getirin.
> 2. Kilitleme ve etiketleme prosedürünü uygulayın.
> 3. Enerjinin kesildiğini kontrol edin.

**Rapor cümlesi**

Önce:
> Gerçekleştirilen analizler neticesinde, hat 3'te meydana gelen duruşların büyük bir kısmının servo sürücülerin aşırı ısınmasından kaynaklandığı tespit edilmiş olup, bu durumun pano içi soğutmanın yetersiz kalmasıyla ilişkili olduğu değerlendirilmektedir.

Sonra:
> Hat 3'teki duruşların çoğu servo sürücülerin aşırı ısınmasından oluyor. Nedeni büyük olasılıkla pano soğutmasının yetersiz olması.
>
> Kontrol et: "Büyük bir kısmı" kaç duruş? Sayı varsa ekleyin.

Kaynaktaki "değerlendirilmektedir" bir ihtiyattır, kesin bir bulgu değildir. Sade metinde "büyük olasılıkla" olarak kaldı (B1).

**Yapay zeka kokan duyuru**

Önce:
> Günümüzün hızla değişen dünyasında dijital dönüşüm sadece bir tercih değil, aynı zamanda bir zorunluluktur. Bu bağlamda yeni MES sistemimiz üretim süreçlerimizi kökten dönüştürecek ve verimliliğimize kritik katkılar sağlayacaktır.

Sonra:
> Yeni MES sistemini kuruyoruz. Sistem üretimi daha verimli yapacak.
>
> Kontrol et: Sistem neyi değiştirecek, ne zaman devreye girecek? Metinde somut bilgi yok.

Son örnekte sade metin kısadır, çünkü kaynakta somut bilgi yoktur. Boşluğu süslü cümleyle ya da uydurma bilgiyle doldurma. Eksik bilgiyi kullanıcıdan iste.

Metin türüne göre başka örnekler (uyarı etiketi, e-posta, şartname, tutanak) `references/ornekler.md` içindedir.

## Kontrol listesi

Betik yoksa ya da son okumada bu soruları sor:

1. Şapkalı harf, ASCII Türkçe, uzun tire ya da "ve" önünde virgül var mı? (H1, H2, H6, H7)
2. Talimat cümleleri 15, açıklama cümleleri 20 kelimeyi geçiyor mu? (C1)
3. Her cümlede tek bilgi ya da tek iş mi var? (C2, T2)
4. "-mektedir", "tarafından", "gerçekleştirmek", "sağlanmalıdır" kaldı mı? (C3, C4, C5)
5. Bir cümlede birden çok zarf-fiil ya da iç içe sıfat-fiil var mı? (C6, C7)
6. Aynı kavram için farklı kelimeler kullanılmış mı? (K1)
7. "Biraz", "uygun şekilde" gibi belirsiz nicelik kaldı mı? (K5)
8. Uyarılar adımdan önce mi ve komutla mı başlıyor? (T5, U2)
9. Yapay zeka kalıbı kaldı mı? (Y1-Y7)
10. Kaynaktaki her sayı, isim, koşul ve uyarı yerinde mi? Uydurma bilgi var mı? (B4)
11. Olumsuzluk ve ihtiyat korundu mu? "Açmayın" "açın", "olabilir" "olur" olmadı mı? (B1, B2)
12. Yer tutucu kaldı mı? Kaldıysa kullanıcıya soruldu mu? (B3)
13. Açıklama ve yazışma telgraf gibi mi okunuyor? Cümleler hep aynı boyda mı, aynı bağlaç tekrar ediyor mu? Soru suçlama gibi mi? Yazı "Amacımız" diye mi başlıyor? Gerekçe ve nezaket yerinde mi? (C1, C12, N1-N6)

## Ek dosyalar

- `references/sozluk.md`: kaçınılacak kelimeler ve yerine kullanılacaklar, şişkin fiiller, belirsiz nicelikler, onaylı talimat fiilleri ve kurum terimleri. Kelime seçmek ve denetlemek için oku.
- `references/yapay-zeka-kaliplari.md`: Türkçe yapay zeka kalıpları, örnek ve düzeltmeleriyle. Sadeleştirme ve denetleme görevinde oku.
- `references/ornekler.md`: metin türüne göre önce ve sonra örnekleri. Yeni bir türde yazarken oku.
- `references/proje-sozlugu.md`: büyüklük kademeleri, proje sözlüğü şablonu ve karşılaştırma raporunun okunuşu. Orta ve büyük işte oku.
- `scripts/denetle.py`: denetim betiği (adım 5 ve 6). Birden çok dosya alır. `--json` makine okur çıktı verir. HATA bulursa 1 ile çıkar, `--fail-on uyari` ile UYARI için de. `--sapka-izin` H2'yi kapatır; yalnız şapkalı alıntı içeren metinde kullan. HATA kuralları: H1 ve H2.
- `scripts/cikar.py`: terim ve değer çıkarır (adım 3), kaynak ile sade metni karşılaştırır (adım 7). Eksik değer, birim farkı, eksik uyarı ya da azalan olumsuzluk bulursa 1 ile çıkar.
- `scripts/ortak.py`: iki betiğin ortak parçaları. Tek başına çalıştırılmaz.

Ekip kendi terimlerini `references/sozluk.md` içindeki "Kurum terimleri" tablosuna ekleyebilir. Betik, başlığı "Kaçın" ile başlayan tüm tabloları okur.
