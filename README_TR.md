# Ablite Web (Secure AI)

Ablite Web, yerel (local) ortamda HuggingFace üzerindeki modellerle (hem **MLX** hem de **GGUF** formatlarında) güvenle ve hızlıca sohbet etmenizi sağlayan **Şifreli** bir Yapay Zeka (AI) asistanıdır. Özellikle Sansürsüz / Abliterated modellerle **hassas ve gizli sohbetler** gerçekleştirmek için özel olarak tasarlanmıştır.

MacBook kullanıcıları için Apple Silicon (M çipler) gücünü MLX ile sonuna kadar kullanırken, Windows ve Linux kullanıcıları için de GGUF formatıyla (llama.cpp) tam uyumlu olarak çapraz platform desteği sunar!

> 💡 **Performans Notu:** Bu sistem 24 GB RAM'e sahip M4 işlemcili bir MacBook üzerinde test edilmiş olup, `Qwen3.8-27B-4BIT` gibi oldukça büyük parametreli modellerle kusursuz ve sorunsuz bir performansla çalışmaktadır. Ancak Qwen 3.8 27B modelinde RAG yaparken geçmiş 3 mesajı da bağlama (context) eklemek 24 GB RAM'in sınırlarını zorlamaktadır. Daha büyük belleğe sahip cihazlarda herhangi bir sorun yaşanmayacaktır.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-00a393.svg)](https://fastapi.tiangolo.com)
[![MLX](https://img.shields.io/badge/MLX-Apple_Silicon-black.svg)](https://github.com/ml-explore/mlx)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## ⚡ Hafif CLI Modu (Web/RAG Yok)

Eğer RAG sistemi ve web istemcisi sistem kaynaklarınızı veya RAM'inizi fazla yoruyorsa (özellikle 24 GB veya daha az RAM'e sahip cihazlarda Qwen 3.8 27B gibi devasa modelleri çalıştırırken), modeli doğrudan terminalinizden çalıştırmak için bu bağımsız scripti kullanabilirsiniz.

```bash
# Varsayılan model ile sohbet et
python run_without_rag_and_web.py -m "Sorunuzu buraya yazın"

# Düşünme (thinking) modunu aç (eğer model destekliyorsa)
python run_without_rag_and_web.py -m "Sorunuzu buraya yazın" -t

# Farklı bir model reposu kullan
python run_without_rag_and_web.py -m "Sorunuzu buraya yazın" -r "mlx-community/Llama-3.2-3B-Instruct-4bit"
```

## 🔥 Temel Özellikler

*   **🔒 Maksimum Gizlilik (Cihaz Güvenliği):** Veritabanına (SQLite) kaydedilen tüm sohbet geçmişiniz AES-GCM şifreleme standardı kullanılarak saklanır. Cihazınız kapandığında, çalındığında veya fiziksel olarak istenmeyen kişilerin eline geçtiğinde (cihaz ele geçirilse bile), **parolanız olmadan mesajlarınızın içeriğine ulaşılması matematiksel olarak imkansızdır.**
    *   *Veritabanına (chats.db) sızan birinin göreceği tek şey şudur:*
    ```text
    9e9c3e9a-7c9c-469b-980b-dfb01e38a2e5|user|nONzL7w1h3R1t6O...|2026-08-22
    9e9c3e9a-7c9c-469b-980b-dfb01e38a2e5|assistant|Q2-iaKhsI8nxteckbgTr7h...|2026-08-22
    ```
*   **🧠 Akıllı Şifre-Çözümlü RAG (Retrieval-Augmented Generation):** Uzun süreli sohbetlerde yapay zekanın "hafızasını" kaybetmemesi için tüm geçmiş mesajlarınız arka planda anlık olarak vektörlere (embedding) dönüştürülür. Bu vektörler dahi **şifrelenerek** veritabanına yazılır. Siz yeni bir soru sorduğunuzda, sistem şifreleri sadece RAM üzerinde anlık olarak çözer, ilgili bağlamı (context) bulur, yapay zekaya aktarır ve hemen ardından bellekten siler.
*   **💻 Çapraz Platform (Mac, Windows, Linux):** GGUF formatı (llama.cpp) sayesinde sistem sadece Mac'lerde değil, Windows ve Linux bilgisayarlarda da çalışabilir. M-serisi Mac'lerde **MLX** ile Apple Silicon mimarisi sonuna kadar kullanılıp saniyede onlarca kelime (token) üretilirken, diğer cihazlarda GGUF üzerinden CPU veya ekran kartı (CUDA/Vulkan) gücü kullanılır.
*   **🌐 Modern Web Arayüzü:** Hantal terminal ekranları yerine şeffaf (Glassmorphism), pürüzsüz animasyonlu, karanlık temalı bir sohbet arayüzü sunar. Vanilla JS & CSS ile tasarlanmıştır; Node.js vs. gerektirmez!
*   **📦 Dahili Model Yöneticisi:** Web arayüzü üzerinden HuggingFace'deki inmiş modellerinizi seçebilir, arayüzden yeni HuggingFace Repo ID'si girip dilediğiniz (MLX ve GGUF formatlı) modeli indirebilir, indirme yüzdelerini (Progress Bar) anlık olarak görebilirsiniz.
*   **🚀 Tek Tıkla Kurulum:** Sanal ortam (`venv`) kurma ve paket indirme derdi yok! `install.sh` betiği her şeyi otomatik halleder.

---

## 🛠️ Kurulum

Proje tamamen otomatik kurulacak şekilde ayarlanmıştır. Aşağıdaki komutları terminalinize yapıştırmanız yeterlidir:

```bash
# Repoyu indirin
git clone https://github.com/furkanhaydari/abliterated.git
cd abliterated

# Otomatik kurulum sihirbazını başlatın (Sanal ortamı ve paketleri kurar)
./install.sh
```

### 🖥️ Windows & Linux GPU Kurulumu (CUDA)

MacBook (Apple Silicon) kullanıcılarında GPU (Metal) desteği otomatik aktif olur, ekstra ayar gerekmez. Ancak Windows veya Linux üzerinde **Nvidia GPU (CUDA)** hızlandırmasını kullanmak istiyorsanız, standart kurulumdan sonra GGUF motorunu CUDA desteğiyle kurmalısınız:

**Windows (PowerShell) için:**
```powershell
# Ortamı aktif edin
.\env\Scripts\activate
# CUDA desteğiyle kurun
$env:CMAKE_ARGS="-DGGML_CUDA=on"
pip install --force-reinstall --no-cache-dir llama-cpp-python
```

**Linux için:**
```bash
# Ortamı aktif edin
source env/bin/activate
# CUDA desteğiyle kurun
CMAKE_ARGS="-DGGML_CUDA=on" pip install --force-reinstall --no-cache-dir llama-cpp-python
```

---

## 🚀 Başlatma (Kullanım)

Kurulum tamamlandıktan sonra sunucuyu başlatmak çok basittir:

```bash
# Eğer sanal ortam (env) aktif değilse aktif edin:
source env/bin/activate

# Sunucuyu Başlatın:
ablite
```
Veya dilerseniz `install.sh` kullanmadan manuel `pip install -e .` yaptıktan sonra `ablite` komutunu her yerden çağırabilirsiniz.

Sunucu başladığında tarayıcınızdan **[http://localhost:8000](http://localhost:8000)** adresine gidin.
1. Ana ekranda bir şifre (password) belirleyip kilit ekranını açın.
2. Sağ üstteki model yöneticisi ikonuna basarak inmiş olan modellerinizi yönetin veya yeni bir model indirin.
3. Abliterated modeller ile gizli AI deneyiminin keyfini çıkarın!

---

## 💡 Güvenlik Notu (Önemli!)
Kilit ekranında girdiğiniz şifre (password), arka planda **PBKDF2** algoritmalarıyla sadece o oturum için kullanılacak ultra-güvenli bir şifreleme anahtarına dönüştürülür. Bu anahtar **ASLA** diske yazılmaz, sadece RAM'de tutulur. Tarayıcınızı veya sunucuyu kapattığınızda şifreniz RAM'den uçar. 

> ⚠️ **UYARI:** Şifrenizi unutursanız veya kaybederseniz, veritabanındaki her şey kriptografik olarak kilitli kalır. **Şifremi unuttum gibi bir kurtarma mekanizması yoktur, şifre unutulduğunda eski sohbetlerinize dair her şey kalıcı olarak uçar ve sıfırdan başlamak zorunda kalırsınız!**

> ⚠️ **TARAYICI KULLANIM UYARISI:** Bu uygulamayı bir web tarayıcısı üzerinden kullanıyorsanız, **TÜM eklentilerin kapalı olduğu Yeni bir Gizli Sekme (Incognito)** kullanmanız şiddetle tavsiye edilir. Ayrıca, maksimum gizliliği korumak ve eklentilerin şifresi çözülmüş hassas sohbet verilerinizi sızdırmasını önlemek için tarayıcının yerleşik veri toplama veya çeviri özelliklerinin kapalı olduğundan emin olun.

## 📝 Lisans
MIT Lisansı ile açık kaynaklı olarak sunulmuştur. Dilediğiniz gibi kullanabilir, değiştirebilir ve dağıtabilirsiniz.
