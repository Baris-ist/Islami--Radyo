# Yayın İlkeleri

Bu radyoda bir kaydın yayına girmesi için **aşağıdaki şartların hepsi** sağlanmalıdır.
Şartlar hem otomatik (script) hem insan (dinleyerek onay) kontrolüyle uygulanır.

## 1. Telif / Lisans (otomatik kontrol)

Yalnızca şu lisanslar kabul edilir:

| Kabul | Ret |
|---|---|
| Kamu malı (Public domain, PD-*) | Ticari olmayan (NC) |
| CC0 | Türetilemez (ND) |
| CC BY (her sürüm) | "Fair use", "izinle", "tüm hakları saklıdır" |
| CC BY-SA (her sürüm) | Lisansı belirsiz her şey |

- Wikimedia Commons kayıtlarının lisansı **her derlemede yeniden** Commons API'den okunur.
  Lisans değişirse veya silinirse kayıt otomatik olarak yayından düşer.
- CC BY / BY-SA kayıtlarda sanatçı ve lisans oynatıcıda **her zaman** gösterilir.
- Yerel (kendi kaydınız) dosyalar için hak sahibinin yazılı izni (`izin_belgesi`) zorunludur.

## 2. İçerik (insan onayı zorunlu)

Bir kayıt, ekipten biri **baştan sona dinleyip** `onay: true` yapmadan yayına girmez.
Onaylayan kişi şunları kontrol eder:

- **İlahiler:** Enstrüman yok. Sadece insan sesi; ritim olarak yalnızca **def** olabilir.
  (Ney, ud, bağlama, keman, klavye, synth, davul, efekt/arka plan müziği → **RET**)
- **Kur'an tilaveti:** Tecvide uygun, tanınmış/ehil bir kariden; arka planda müzik/efekt yok.
- **Sohbet / söyleşi:** Konuşmacı ve konu belli; âyet ve hadisler kaynağıyla anılıyor
  (sure:âyet; hadis için Buhârî, Müslim vb. kitap ve numara). Kaynağı belirsiz rivayet,
  mezhep/grup kışkırtması, siyasi propaganda → **RET**.
- Ses kalitesi yayına uygun.

Onaylayan kişi `onaylayan` alanına adını, `onay_tarihi` alanına tarihi yazar.
Şüphe varsa onaylamayın: **eksik yayın, hatalı yayından iyidir.**

## 3. Haber bülteni

- Yalnızca `kaynaklar/haber_kaynaklari.yaml`'daki haber kaynaklarına dayanır; her haberde kaynak adı söylenir.
- Yorum, fetva, siyasi görüş, mezhep/grup kötüleme yoktur; şiddet haberleri ayrıntıya girmeden verilir.
- Bülten yapay zekâ ile derlenir ve seslendirilir; bu, bülten başında dinleyiciye açıkça söylenir.
- Hatalı bir bülten bildirilirse kaynak listesi ve kurallar gözden geçirilir.

## 4. Geri bildirim

Dinleyici bir hata bildirirse ilgili kaydın `onay` değeri `false` yapılır,
kayıt bir sonraki derlemede yayından düşer, sonra yeniden incelenir.
