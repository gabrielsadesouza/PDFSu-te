# PDFSuíte

O **PDFSuíte** é um aplicativo desktop desenvolvido em **Python + PyQt** para trabalhar com arquivos PDF de forma **local**, sem depender de sites ou conexão com a internet.

Ele foi criado com três objetivos principais:

1. Praticar e aprofundar conhecimentos em Python e desenvolvimento de aplicações desktop;
2. Evitar o envio de documentos sensíveis para sites de terceiros;
3. Atender ambientes corporativos onde páginas de conversão/junção de PDF costumam ser bloqueadas.

---

## ✨ Funcionalidades

### 🔗 Juntar PDFs
- Seleção de múltiplos arquivos (PDF, Word, Excel, imagens JPG/PNG, etc.);
- Organização por **arrastar e soltar (drag & drop)**;
- Botões para **remover** e **girar** arquivos antes de juntar;
- Geração de um único PDF final.

### ✂️ Separar / editar páginas de PDFs
- Carrega um ou mais PDFs;
- Exibe **miniaturas de cada página**;
- Permite **remover, reordenar e girar** páginas individualmente;
- Salva um novo PDF apenas com as páginas desejadas.

### 📄 Converter arquivos em PDF
- Converte arquivos **Word, Excel, PowerPoint e imagens (JPG/PNG)** em PDF;
- Mantém a melhor qualidade possível;
- Permite escolher o nome do arquivo de saída para cada conversão.

---

## 🛠 Tecnologias utilizadas

- **Python**
- **PyQt5** – interface gráfica (GUI)
- **PyPDF2** – manipulação de PDFs
- **Pillow (PIL)** – tratamento de imagens
- **PyMuPDF (fitz)** – geração de miniaturas das páginas

> Para conversão de arquivos Office (Word, Excel, PowerPoint) em PDF, o aplicativo utiliza o **LibreOffice** em modo headless.  
> É necessário ter o LibreOffice instalado e acessível no PATH da máquina.

---

## 🚀 Como executar o projeto localmente

1. Clone este repositório:

   ```bash
   git clone https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
   cd SEU_REPOSITORIO
