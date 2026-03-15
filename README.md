&lt;p align="center"&gt;
  &lt;h1 align="center"&gt;📚 PDF Book Structurer&lt;/h1&gt;
  &lt;p align="center"&gt;AI-powered tool that turns messy PDF books into clean, structured documents&lt;/p&gt;
&lt;/p&gt;

&lt;p align="center"&gt;
  &lt;img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python 3.10+"&gt;
  &lt;img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License"&gt;
  &lt;img src="https://img.shields.io/badge/status-alpha-orange.svg" alt="Alpha"&gt;
&lt;/p&gt;

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Auto TOC Detection** | Finds table of contents without manual input |
| 🤖 **AI Structure Extraction** | Uses Groq LLM to parse titles and hierarchy |
| 🎯 **Smart Title Matching** | Locates actual page positions in the book |
| 🧹 **Intelligent Cleaning** | Removes headers, footers, copyright, page numbers |
| 📄 **Professional Export** | Generates formatted Word documents |
| 🎨 **Configurable Styling** | Fonts, margins, spacing via JSON config |

---

## 🚀 Quick Start

### 1. Install

```bash
git clone https://github.com/YOUR_USERNAME/pdf-book-structurer.git
cd pdf-book-structurer

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt