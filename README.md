# Yıldız Adaları oyuncu destek asistanı

Prompt Engineering Ödev 01 için hazırlanan Türkçe terminal chatbotu. Asistan, kurgusal bir mobil oyunda eksik etkinlik ödülleri, teslim edilmeyen satın alımlar ve kayıp ilerleme hakkında yardım verir. Gerektiğinde oyuncuyu oyun içi destek kanalına yönlendirir.

## Terminalde çalıştırma

Python 3.9 veya üzeri gerekir. Python paketi kurmak gerekmez. Oyuncu mesajlarında kurgusal bilgiler kullanın.

**Ollama ile** [Ollama'yı](https://ollama.com/download) başlatın, ardından depo klasöründe şu komutları çalıştırın.

```bash
ollama pull qwen2.5:1.5b-instruct
python3 chatbot.py --model qwen2.5:1.5b-instruct
```

**OpenRouter ile** `OPENROUTER_API_KEY` ortam değişkenini kendi terminalinizde ayarlayın. Model kimliğini [OpenRouter model kataloğundan](https://openrouter.ai/models) seçin.

```bash
python3 chatbot.py --provider openrouter --model '<model-kimliği>'
```

Varsayılan prompt `structured` sürümüdür. Diğer sürümler için `--variant baseline` veya `--variant few-shot` kullanın. Çıkmak için `/quit` yazın.

## Prompt karşılaştırmasını çalıştırma

```bash
python3 benchmark.py --model qwen2.5:1.5b-instruct --output results/ollama-run.jsonl
```

Bu komut 10 vakayı üç prompt sürümüyle dener. İlk denemede yalnızca bir vakayı çalıştırmak için `--case reward-clarify` ekleyin. Her çalıştırmada yeni bir çıktı adı seçin.

OpenRouter üzerinden model indirmeden aynı karşılaştırmayı çalıştırabilirsiniz. `--request-interval 3.2` istek başlangıçları arasında en az 3,2 saniye bırakır. Benchmark, bu beklemeyi yanıt gecikmesine eklemez.

```bash
python3 benchmark.py --provider openrouter --model google/gemma-4-26b-a4b-it:free \
  --request-interval 3.2 --output results/openrouter-run.jsonl
```

- [Destek politikası](policy.md) ve [prompt sürümleri](prompts.py)
- [Benchmark vakaları ve beklenen davranışlar](cases.json)
- [Deney yöntemi ve karşılaştırma sonuçları](docs/rapor.md)
- [Gerçek model yanıtlarından örnek diyaloglar](docs/ornek-diyaloglar.md)
- [Ham Ollama benchmark çıktısı](docs/ollama-run.jsonl)
