# 🧠 GLulu OCR — Intelligent Document Management System

![GLulu Banner](assets/banner.jpg)

![Version](https://img.shields.io/badge/version-v1.0.0-blue)
![Status](https://img.shields.io/badge/status-beta-orange)
![Python](https://img.shields.io/badge/python-3.13.5-green)
![License](https://img.shields.io/badge/license-MIT-purple)

---

## ⚡ ¿Qué es GLulu?

GLulu es un sistema OCR inteligente para la **clasificación automática de documentos** mediante:

- OCR (RapidOCR + ONNX Runtime)
- Plantillas visuales
- Reglas configurables

Diseñado para documentos reales, no perfectos.

---

## 🚀 Características

- 📄 OCR offline
- 🧠 Clasificación automática
- ⚙️ Motor de reglas
- 👁️ Watcher de carpetas
- 🖥️ Ejecutable único
- 🔒 Sin dependencias externas

---

## 🧩 Arquitectura

```mermaid
flowchart LR
    A[Documento] --> B[Preprocesamiento]
    B --> C[OCR]
    C --> D[Texto]
    D --> E[Reglas]
    E --> F[Clasificación]
```

---

## ⚙️ Instalación

```bash
git clone https://github.com/tu-usuario/DMS-OCR-inteligente.git
cd DMS-OCR-inteligente

python -m venv env
env\Scripts\activate

pip install -r requirements.txt
```

---

## ▶️ Ejecución

```bash
python main.py
```

---

## 📦 Compilación

```bash
rmdir /s /q build dist
pyinstaller --clean app.spec
```

---

## 🐱 ¿Por qué GLulu?

GLulu viene de **Gorda Lulu**, mi gata.

Desde que nació, estuvo ahí.

No ayudando.  
No entendiendo nada.  
Pero siempre presente.

---

## 😾 Amor / Odio

Este proyecto es como ella:

- Funciona → cuando quiere  
- Falla → sin explicación  
- Rompe cosas → sin culpa  

Y aun así… funciona.

---

## 🧠 Ironía

Un sistema diseñado para entender documentos…

inspirado en un ser que  
**no quiere ser entendido**.

---

## 🐾 Dedicado a

**Gorda Lulu**

---

## ☕ Apoya el proyecto

Si este proyecto te ayuda o te gusta, puedes apoyar su desarrollo:

💡 *“La Gorda Lulu dice: solo quiero un churito y aveces ver arder el mundo 🐱”*

Puedes donar para mantener y mejorar GLulu:

- 💰 Donaciones 
    https://img.shields.io/badge/Donar-PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white

- ⭐ Dar estrella al repositorio
- 🐛 Reportar bugs
- 💡 Proponer mejoras

---

## 📬 Contacto

- 💼 LinkedIn: https://www.linkedin.com/in/maykel-coloma/
- 📧 Email: 88672776m@gmail.com
- 🧠 GitHub / Nickname: **Maykxz**

---

## 🤝 Contribuir

Se aceptan Pull Requests e Issues.

---

## 📜 Licencia

MIT © 2026 – Maykxz

---

## 🔥 Nota final

Este proyecto no busca ser perfecto.

Busca funcionar…  
incluso cuando todo está mal.

Como los documentos reales.  
Como la vida.  
Como ella.