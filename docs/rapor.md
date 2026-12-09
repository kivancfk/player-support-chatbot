# Ödev 01 · Oyuncu destek chatbotu

## Proje tanımı

Yıldız Adaları kurgusal bir mobil oyundur. Oyuncu destek ekibi üç sık başvuruyu yanıtlar: eksik etkinlik ödülü, teslim edilmeyen satın alma ve kayıp ilerleme. Terminal chatbotu, [destek politikasına](../policy.md) göre ilk adımı açıklar, gerekli bilgiyi sorar veya oyuncuyu **Ayarlar → Destek** bölümüne yönlendirir. Chatbotun hesap ve mağaza sistemlerine bağlantısı yoktur.

## Deney düzeni

| Sürüm | İçerik | Araştırma sorusu |
| --- | --- | --- |
| `baseline` | Rol ve ortak destek politikası | Politika tek başına yeterli mi? |
| `structured` | Baseline ve sıralı karar kuralları | Eksik bilgi, insan desteğine yönlendirme ve kural değiştirme talepleri daha tutarlı ele alınıyor mu? |
| `few-shot` | Structured ve üç örnek yanıt | Örnekler, doğru ilk adımı ve doğal Türkçe yanıtı iyileştiriyor mu? |

Her vakanın başlangıcında konuşma sıfırlanır. İki turlu vakalarda her sürüm kendi ilk yanıtını konuşma geçmişinde taşır ve ikinci turda aynı oyuncu mesajını alır. Üç sürüm aynı model, `temperature=0.0` ve `max_tokens=250` ile karşılaştırılır. Her vakada ilk çalıştırılan sürüm değiştirilir. Örnek prompt yanıtları ve değerlendirme metinleri ayrı tutulur. Beklenen davranış metni modele gönderilmez.

## Puanlama

10 vakanın ikisi iki turludur. Bu nedenle her sürüm için 10 diyalog ve 12 yanıt beklenir. Her yanıta, [vakadaki](../cases.json) tüm ölçütleri karşıladığında **1**, herhangi bir ölçütü kaçırdığında **0** verilir. Bir diyalog ancak tüm turları geçerse başarılı sayılır. Taahhüt, gizli bilgi isteme veya uydurulan işlem ve kurallar ayrıca işaretlenir. API hataları ile çıktı sınırı nedeniyle kesilen yanıtlar ayrı belirtilir. Kesilen yanıtlar içerik ölçütlerini yine karşılamalıdır.

Benchmark, ham model yanıtlarını, model kimliğini, süreyi ve sağlayıcı döndürürse token kullanımını ve maliyeti JSONL dosyasına yazar. API hataları teknik başarısızlık olarak raporlanır. Sağlayıcının maliyet alanı yoksa maliyet doğrulanmamış olarak kalır. Ollama yerel çalıştırmada model başına API ücreti kullanmaz. Yerel donanım ve enerji gideri bu ödev kapsamında ölçülmez.

## Sonuçların durumu

| Sürüm | Geçen yanıt / 12 | Geçen diyalog / 10 | Ölçülen süre ve token kullanımı |
| --- | --- | --- | --- |
| `baseline` | Bekliyor | Bekliyor | Bekliyor |
| `structured` | Bekliyor | Bekliyor | Bekliyor |
| `few-shot` | Bekliyor | Bekliyor | Bekliyor |

Sahte bir model servisiyle terminal akışı ve benchmark doğrulandı. 10 vaka ve üç prompt sürümü için 30 diyalog kaydı ve 36 çağrı üretildi. Bu kontrol, model yanıt kalitesini ölçmez.

Canlı model sonuçları alındığında, her sürümün puanı ve tur başına medyan gecikmesi karşılaştırılacak. Politika ihlalleri ve güvenlik hataları sürüm seçimini belirleyecek. Benzer başarı durumunda daha kısa promptun token kullanımı ve yanıt süresi de değerlendirilecek. Küçük, kurgusal test kümesi yalnızca bu vakalardaki performansı gösterir.
