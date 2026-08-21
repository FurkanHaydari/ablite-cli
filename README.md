# AbliteCLI (veya ChatMLX) 🚀

AbliteCLI, Apple Silicon (M serisi) işlemciler üzerinde çalışan, **%100 yerel, çevrimdışı ve gizlilik odaklı** gelişmiş bir terminal sohbet uygulamasıdır. İstediğiniz "Abliterated" (sansürsüz) veya normal modeli indirip, verilerinizi hiçbir sunucuya göndermeden ChatGPT deneyimini doğrudan terminalinizden yaşayabilirsiniz.

## 🌟 Özellikler

- **%100 Yerel ve Gizli:** Hiçbir veri internete gönderilmez. Model doğrudan cihazınızda (Unified Memory) çalışır.
- **Etkileşimli TUI (Terminal UI):** Sohbet geçmişinizi yön tuşlarıyla gezebilir, eski sohbetleri seçip devam edebilir veya silebilirsiniz.
- **Uzun Dönem Hafıza (Local RAG):** Bağlam (context) limitini aşmamak için eski sohbetleriniz arka planda vektör veritabanında saklanır. Model, siz sormadan geçmiş konuşmalarınızı RAG teknolojisiyle hatırlayarak bağlama dahil eder.
- **Apple Silicon (MLX) Optimizasyonu:** Apple'ın MLX kütüphanesi sayesinde M serisi çiplerde inanılmaz hızlı çıkarım (inference) ve minimum bellek tüketimi.
- **Kişiselleştirilebilir Konfigürasyon:** RAM limiti, maksimum token sayısı ve model yolu gibi ayarları terminal üzerinden tek komutla değiştirebilirsiniz.

## 🛠 Kullanılan Teknolojiler

- **[MLX](https://github.com/ml-explore/mlx):** Yerel model çalıştırma motoru.
- **SQLite & ChromaDB (Opsiyonel):** Sohbet geçmişini saklama ve RAG entegrasyonu.
- **Typer & Questionary:** Etkileşimli ve şık komut satırı arayüzü.
- **Rich:** Terminalde Markdown desteği ve renkli streaming metin akışı.

## 🚀 Kurulum

### Seçenek 1: Homebrew ile (Önerilen)
Kendi formülümüz hazır olduğunda tek satırda kurabileceksiniz:
```bash
brew tap KULLANICI_ADINIZ/ablite-cli
brew install ablite-cli
```

### Seçenek 2: Kaynak Koddan (Geliştiriciler İçin)
1. Depoyu klonlayın:
```bash
git clone https://github.com/KULLANICI_ADINIZ/ablite-cli.git
cd ablite-cli
```

2. Sanal ortam oluşturup projeyi yükleyin:
```bash
python -m venv env
source env/bin/activate
pip install -e .
```

## 💻 Kullanım Örnekleri

- **Yeni bir sohbet başlatın:**
```bash
ablite chat
```

- **Geçmiş sohbetlerin listesini görün (Yön tuşlarıyla seçin):**
```bash
ablite history
```

- **Ayarları yapılandırın (Token limiti, model vb.):**
```bash
ablite config set max_tokens 4096
ablite config set memory_limit 19
```

## 🧠 Model Seçimi
Varsayılan olarak `PocketAiHub/Qwen3.8-27B-Abliterated-MLX` modelinin 4-bit versiyonunu kullanır. Ancak ayarlardan istediğiniz herhangi bir MLX destekli modeli ekleyebilirsiniz.

## 📜 Lisans
MIT License - Dilediğiniz gibi kullanabilir ve geliştirebilirsiniz.
