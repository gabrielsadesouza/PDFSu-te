import os
import shutil
import subprocess
import tempfile
from typing import List

import PyPDF2
from PIL import Image
import fitz  # PyMuPDF

from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QMessageBox,
    QAbstractItemView,
    QStackedWidget,
)
from PyQt5.QtGui import QPixmap, QFont, QImage, QTransform
from PyQt5.QtCore import Qt, QSize


# ============================
# CONFIG GLOBAL (EDITA AQUI)
# ============================
APP_TITLE = "PDFSuíte"
LOGO_FILE = "logo.png"
LOGO_WIDTH = 250

TITLE_FONT_FAMILY = "Segoe UI"
TITLE_FONT_SIZE = 24
SUBTITLE_FONT_SIZE = 18

HOME_SUBTITLE = "Escolha o que deseja fazer com seus arquivos PDF"
MERGE_SUBTITLE = "Junte seus arquivos em um único PDF"
SPLIT_SUBTITLE = "Edite as páginas (remova, reordene, gire) e salve um novo PDF"
CONVERT_SUBTITLE = "Converta seus arquivos (Word, Excel, imagens, etc...)"


# ----------------------------
# EXTENSÕES SUPORTADAS
# ----------------------------
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
OFFICE_EXTS = {".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"}


# ============================
# HELPERS VISUAIS (LOGO / TÍTULO / HOME)
# ============================
def get_logo_pixmap() -> QPixmap:
    """Carrega e redimensiona a logo global."""
    logo_path = os.path.join(os.path.dirname(__file__), LOGO_FILE)
    if os.path.exists(logo_path):
        pix = QPixmap(logo_path)
        if not pix.isNull():
            return pix.scaledToWidth(LOGO_WIDTH, Qt.SmoothTransformation)
    return QPixmap()


def create_title_label(text: str = APP_TITLE) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("titleLabel")
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setFont(QFont(TITLE_FONT_FAMILY, TITLE_FONT_SIZE, QFont.Bold))
    return lbl


def create_subtitle_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setWordWrap(True)
    lbl.setFont(QFont(TITLE_FONT_FAMILY, SUBTITLE_FONT_SIZE))
    return lbl


def create_home_header(main_window) -> QHBoxLayout:
    """Cria a barra com botão INICIO (reutilizado em todas as páginas internas)."""
    header_row = QHBoxLayout()
    home_btn = QPushButton("INICIO")
    home_btn.setObjectName("homeButton")
    home_btn.setFixedWidth(100)
    home_btn.clicked.connect(main_window.go_home)
    header_row.addWidget(home_btn)
    header_row.addStretch()
    return header_row


# ============================
# FUNÇÕES DE CONVERSÃO / MERGE
# ============================
def converter_imagem_para_pdf(caminho: str, pasta_tmp: str) -> str:
    nome_base = os.path.splitext(os.path.basename(caminho))[0]
    saida = os.path.join(pasta_tmp, f"{nome_base}_img.pdf")

    img = Image.open(caminho)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    img.save(saida, "PDF", resolution=300.0)
    return saida


def converter_office_para_pdf(caminho: str, pasta_tmp: str) -> str:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError(
            "LibreOffice não encontrado no PATH. "
            "Instale e garanta que 'soffice' ou 'libreoffice' esteja disponível."
        )

    cmd = [
        soffice,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        pasta_tmp,
        caminho,
    ]
    subprocess.run(cmd, check=True)

    nome_pdf = os.path.splitext(os.path.basename(caminho))[0] + ".pdf"
    caminho_pdf = os.path.join(pasta_tmp, nome_pdf)

    if not os.path.exists(caminho_pdf):
        raise RuntimeError(f"Falha ao converter arquivo Office: {caminho}")

    return caminho_pdf


def garantir_pdf(caminho: str, pasta_tmp: str) -> str:
    ext = os.path.splitext(caminho)[1].lower()

    if ext == ".pdf":
        return caminho
    elif ext in IMAGE_EXTS:
        return converter_imagem_para_pdf(caminho, pasta_tmp)
    elif ext in OFFICE_EXTS:
        return converter_office_para_pdf(caminho, pasta_tmp)
    else:
        raise RuntimeError(f"Extensão não suportada: {ext}")


def juntar_pdfs(lista_pdfs: List[str], rotacoes: List[int], caminho_saida: str) -> str:
    """Junta PDFs sem recomprimir conteúdo; aplica rotação por arquivo."""
    writer = PyPDF2.PdfWriter()

    for caminho_pdf, rot in zip(lista_pdfs, rotacoes):
        reader = PyPDF2.PdfReader(caminho_pdf)
        for pagina in reader.pages:
            if rot:
                try:
                    pagina.rotate(rot)  # PyPDF2 >= 3
                except Exception:
                    pagina.rotate_clockwise(rot)
            writer.add_page(pagina)

    with open(caminho_saida, "wb") as f:
        writer.write(f)
    return caminho_saida


# ----------------------------
# THUMBNAILS
# ----------------------------
def gerar_thumbnail_base(path: str, width: int = 90, height: int = 120) -> QPixmap:
    """Gera miniatura base (sem rotação) para PDF (1ª página) ou imagem."""
    ext = os.path.splitext(path)[1].lower()

    # PDF -> primeira página
    if ext == ".pdf" and os.path.exists(path):
        try:
            doc = fitz.open(path)
            if doc.page_count == 0:
                doc.close()
                return QPixmap()
            page = doc[0]
            zoom = 1.5
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            doc.close()
            img_bytes = pix.tobytes("png")
            image = QImage.fromData(img_bytes)
            qpix = QPixmap.fromImage(image)
            return qpix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        except Exception:
            return QPixmap()

    # Imagem normal
    if ext in IMAGE_EXTS and os.path.exists(path):
        pix = QPixmap(path)
        if not pix.isNull():
            return pix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    return QPixmap()


def aplicar_rotacao_thumb(pix: QPixmap, rotation: int) -> QPixmap:
    """Aplica rotação na thumbnail em memória (rápido)."""
    if pix.isNull() or rotation == 0:
        return pix
    t = QTransform()
    t.rotate(rotation)
    return pix.transformed(t, Qt.SmoothTransformation)


def truncar_nome(nome: str, max_chars: int = 18) -> str:
    """Trunca o nome exibido com '...'."""
    if len(nome) <= max_chars:
        return nome
    return nome[: max_chars - 3] + "..."


# ----------------------------
# CARD (THUMB + BOTÕES)
# ----------------------------
class FileCard(QWidget):
    def __init__(self, pixmap: QPixmap, display_name: str, tooltip: str, parent=None):
        super().__init__(parent)

        main = QVBoxLayout(self)
        main.setContentsMargins(4, 4, 4, 4)
        main.setSpacing(2)

        top = QHBoxLayout()
        top.addStretch()

        self.rotate_btn = QPushButton("⟳")
        self.rotate_btn.setObjectName("rotateButton")
        self.rotate_btn.setFixedSize(22, 22)

        self.remove_btn = QPushButton("✕")
        self.remove_btn.setObjectName("removeButton")
        self.remove_btn.setFixedSize(22, 22)

        top.addWidget(self.rotate_btn)
        top.addWidget(self.remove_btn)

        self.img_label = QLabel()
        self.img_label.setAlignment(Qt.AlignCenter)
        self.set_pixmap(pixmap)

        self.name_label = QLabel(display_name)
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setToolTip(tooltip)

        main.addLayout(top)
        main.addWidget(self.img_label)
        main.addWidget(self.name_label)

    def set_pixmap(self, pixmap: QPixmap):
        if pixmap and not pixmap.isNull():
            self.img_label.setPixmap(pixmap)
        else:
            self.img_label.setText("Sem prévia")


# ----------------------------
# LISTA COM REORDENAÇÃO (CHAMA OWNER)
# ----------------------------
class ReorderListWidget(QListWidget):
    """Lista que só informa origem/destino ao owner; o owner atualiza a grade."""

    def __init__(self, owner_window, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner_window
        self._drag_row = None

        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)  # só visual
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.SingleSelection)

    def startDrag(self, supportedActions):
        self._drag_row = self.currentRow()
        super().startDrag(supportedActions)

    def dropEvent(self, event):
        if self._drag_row is None:
            return

        idx = self.indexAt(event.pos())
        if idx.isValid():
            target_row = idx.row()
        else:
            target_row = self.count() - 1

        self.owner.reordenar_arquivos(self._drag_row, target_row)

        self._drag_row = None
        event.acceptProposedAction()
        # não chama super().dropEvent()


# ----------------------------
# PÁGINA BASE PARA GRID (JUNTAR / CONVERTER)
# ----------------------------
class BaseFileGridPage(QWidget):
    """Página base que mantem self.files e um grid com drag, X e girar."""

    def __init__(self, main_window, subtitulo: str):
        super().__init__()
        self.main_window = main_window
        self.files = []  # lista de dict: {"path":..., "rotation":..., "thumb": QPixmap}
        self._init_common_ui(subtitulo)

    def _init_common_ui(self, subtitulo: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(15)

        # header com INICIO
        layout.addLayout(create_home_header(self.main_window))

        # logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        pix = get_logo_pixmap()
        if not pix.isNull():
            logo_label.setPixmap(pix)
        layout.addWidget(logo_label)

        # título
        layout.addWidget(create_title_label())

        # subtítulo
        layout.addWidget(create_subtitle_label(subtitulo))

        # botão carregar
        self.btn_load = QPushButton("CARREGAR ARQUIVOS")
        self.btn_load.setObjectName("primaryButton")
        self.btn_load.setFixedHeight(40)
        layout.addWidget(self.btn_load)

        # lista / grid
        self.list_widget = ReorderListWidget(self)
        self.list_widget.setViewMode(QListWidget.IconMode)
        self.list_widget.setFlow(QListWidget.LeftToRight)
        self.list_widget.setWrapping(True)
        self.list_widget.setResizeMode(QListWidget.Adjust)
        self.list_widget.setSpacing(16)
        layout.addWidget(self.list_widget, stretch=1)

        # status
        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        # botão de ação principal
        self.btn_action = QPushButton("")
        self.btn_action.setObjectName("secondaryButton")
        self.btn_action.setFixedHeight(40)
        layout.addWidget(self.btn_action)

    # --- helpers comuns ---

    def _find_row_by_card(self, card: FileCard) -> int:
        for row in range(self.list_widget.count()):
            item = self.list_widget.item(row)
            if self.list_widget.itemWidget(item) is card:
                return row
        return -1

    def _make_remove_handler(self, card: FileCard):
        def handler():
            row = self._find_row_by_card(card)
            if 0 <= row < len(self.files):
                self.files.pop(row)
                self.rebuild_grid()
        return handler

    def _make_rotate_handler(self, card: FileCard):
        def handler():
            row = self._find_row_by_card(card)
            if 0 <= row < len(self.files):
                rot = self.files[row].get("rotation", 0)
                rot = (rot + 90) % 360
                self.files[row]["rotation"] = rot
                self.rebuild_grid()
        return handler

    def rebuild_grid(self):
        """Reconstroi cards com base em self.files."""
        self.list_widget.clear()
        for info in self.files:
            path = info["path"]
            rot = info.get("rotation", 0)
            base_thumb = info.get("thumb", QPixmap())
            thumb = aplicar_rotacao_thumb(base_thumb, rot)

            base_name = os.path.basename(path)
            display_name = truncar_nome(base_name, max_chars=18)

            item = QListWidgetItem()
            item.setSizeHint(QSize(130, 200))
            card = FileCard(thumb, display_name, tooltip=base_name)

            card.remove_btn.clicked.connect(self._make_remove_handler(card))
            card.rotate_btn.clicked.connect(self._make_rotate_handler(card))

            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, card)

    def adicionar_arquivo(self, path: str):
        thumb = gerar_thumbnail_base(path)
        self.files.append({"path": path, "rotation": 0, "thumb": thumb})

    def reordenar_arquivos(self, origem: int, destino: int):
        if origem < 0 or destino < 0 or origem >= len(self.files) or destino >= len(self.files):
            return
        if origem == destino:
            return
        item = self.files.pop(origem)
        self.files.insert(destino, item)
        self.rebuild_grid()


# ----------------------------
# PÁGINA: JUNTAR PDF
# ----------------------------
class MergePage(BaseFileGridPage):
    def __init__(self, main_window):
        super().__init__(main_window, subtitulo=MERGE_SUBTITLE)
        self.btn_load.clicked.connect(self.load_files)
        self.btn_action.setText("JUNTAR")
        self.btn_action.clicked.connect(self.merge_pdfs)

    def load_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecione arquivos",
            "",
            "Arquivos suportados (*.pdf *.doc *.docx *.xls *.xlsx *.ppt *.pptx *.jpg *.jpeg *.png);;Todos (*.*)",
        )
        for path in paths:
            if path:
                self.adicionar_arquivo(path)
        self.rebuild_grid()

    def merge_pdfs(self):
        if not self.files:
            QMessageBox.warning(self, "PDFSuíte", "Nenhum arquivo carregado.")
            return

        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar PDF final",
            "PDFSuite_saida.pdf",
            "PDF (*.pdf)",
        )
        if not output_path:
            return

        self.status_label.setText("Processando...")
        QApplication.processEvents()

        tmp_dir = tempfile.mkdtemp(prefix="pdfsuite_merge_")

        try:
            lista_pdfs = []
            rotacoes = []

            for info in self.files:
                path = info["path"]
                rot = info.get("rotation", 0)

                try:
                    pdf_equiv = garantir_pdf(path, tmp_dir)
                except RuntimeError as e:
                    QMessageBox.warning(
                        self,
                        "PDFSuíte",
                        f"Não foi possível converter o arquivo:\n{path}\n\n{e}\n\n"
                        "Converta manualmente para PDF e carregue novamente."
                    )
                    continue

                lista_pdfs.append(pdf_equiv)
                rotacoes.append(rot)

            if not lista_pdfs:
                QMessageBox.warning(
                    self,
                    "PDFSuíte",
                    "Nenhum dos arquivos pôde ser convertido para PDF."
                )
                return

            juntar_pdfs(lista_pdfs, rotacoes, output_path)

            QMessageBox.information(self, "PDFSuíte", f"PDF final salvo em:\n{output_path}")

            self.files.clear()
            self.rebuild_grid()
            self.status_label.setText("")

        except Exception as e:
            self.status_label.setText("Erro ao gerar PDF")
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro:\n{e}")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


# ----------------------------
# PÁGINA: SEPARAR / EDITAR PÁGINAS DO PDF
# ----------------------------
class SplitPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.pages = []  # lista de dict: {pdf_path, page_index, rotation, thumb}
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(15)

        # INICIO (reutiliza helper)
        layout.addLayout(create_home_header(self.main_window))

        # logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        pix = get_logo_pixmap()
        if not pix.isNull():
            logo_label.setPixmap(pix)
        layout.addWidget(logo_label)

        # título + subtítulo
        layout.addWidget(create_title_label())
        layout.addWidget(create_subtitle_label(SPLIT_SUBTITLE))

        # botão carregar PDF
        self.btn_load = QPushButton("CARREGAR PDF")
        self.btn_load.setObjectName("primaryButton")
        self.btn_load.setFixedHeight(40)
        self.btn_load.clicked.connect(self.load_pdfs)
        layout.addWidget(self.btn_load)

        # grid de páginas
        self.list_widget = ReorderListWidget(self)
        self.list_widget.setViewMode(QListWidget.IconMode)
        self.list_widget.setFlow(QListWidget.LeftToRight)
        self.list_widget.setWrapping(True)
        self.list_widget.setResizeMode(QListWidget.Adjust)
        self.list_widget.setSpacing(16)
        layout.addWidget(self.list_widget, stretch=1)

        # status
        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        # botão salvar
        self.btn_save = QPushButton("SEPARAR PDF")
        self.btn_save.setObjectName("secondaryButton")
        self.btn_save.setFixedHeight(40)
        self.btn_save.clicked.connect(self.save_pdf)
        layout.addWidget(self.btn_save)

    # --- helpers internos ---

    def _find_row_by_card(self, card: FileCard) -> int:
        for row in range(self.list_widget.count()):
            item = self.list_widget.item(row)
            if self.list_widget.itemWidget(item) is card:
                return row
        return -1

    def _make_remove_handler(self, card: FileCard):
        def handler():
            row = self._find_row_by_card(card)
            if 0 <= row < len(self.pages):
                self.pages.pop(row)
                self.rebuild_grid()
        return handler

    def _make_rotate_handler(self, card: FileCard):
        def handler():
            row = self._find_row_by_card(card)
            if 0 <= row < len(self.pages):
                rot = self.pages[row].get("rotation", 0)
                rot = (rot + 90) % 360
                self.pages[row]["rotation"] = rot
                self.rebuild_grid()
        return handler

    def rebuild_grid(self):
        self.list_widget.clear()
        for info in self.pages:
            pdf_path = info["pdf_path"]
            page_idx = info["page_index"]
            rot = info.get("rotation", 0)
            base_thumb = info.get("thumb", QPixmap())
            thumb = aplicar_rotacao_thumb(base_thumb, rot)

            base_name = os.path.basename(pdf_path)
            display_name = f"Pág. {page_idx + 1}"
            tooltip = f"{base_name} - página {page_idx + 1}"

            item = QListWidgetItem()
            item.setSizeHint(QSize(130, 200))
            card = FileCard(thumb, display_name, tooltip=tooltip)

            card.remove_btn.clicked.connect(self._make_remove_handler(card))
            card.rotate_btn.clicked.connect(self._make_rotate_handler(card))

            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, card)

    def reordenar_arquivos(self, origem: int, destino: int):
        if origem < 0 or destino < 0 or origem >= len(self.pages) or destino >= len(self.pages):
            return
        if origem == destino:
            return
        item = self.pages.pop(origem)
        self.pages.insert(destino, item)
        self.rebuild_grid()

    # --- ações ---

    def load_pdfs(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecione PDF(s)",
            "",
            "PDF (*.pdf)",
        )
        for path in paths:
            if not path:
                continue
            try:
                doc = fitz.open(path)
            except Exception as e:
                QMessageBox.warning(self, "PDFSuíte", f"Não foi possível abrir o PDF:\n{path}\n\n{e}")
                continue

            base_name = os.path.basename(path)
            for i in range(doc.page_count):
                page = doc[i]
                zoom = 1.5
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                img_bytes = pix.tobytes("png")
                image = QImage.fromData(img_bytes)
                qpix = QPixmap.fromImage(image)
                qpix = qpix.scaled(90, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)

                self.pages.append(
                    {
                        "pdf_path": path,
                        "page_index": i,
                        "rotation": 0,
                        "thumb": qpix,
                        "name": base_name,
                    }
                )
            doc.close()

        self.rebuild_grid()

    def save_pdf(self):
        if not self.pages:
            QMessageBox.warning(self, "PDFSuíte", "Nenhuma página carregada.")
            return

        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar PDF editado",
            "PDFSuite_separado.pdf",
            "PDF (*.pdf)",
        )
        if not output_path:
            return

        self.status_label.setText("Processando...")
        QApplication.processEvents()

        try:
            writer = PyPDF2.PdfWriter()
            readers = {}  # cache por arquivo

            for info in self.pages:
                pdf_path = info["pdf_path"]
                page_idx = info["page_index"]
                rot = info.get("rotation", 0)

                if pdf_path not in readers:
                    readers[pdf_path] = PyPDF2.PdfReader(pdf_path)
                reader = readers[pdf_path]

                if page_idx < 0 or page_idx >= len(reader.pages):
                    continue

                page = reader.pages[page_idx]
                if rot:
                    try:
                        page.rotate(rot)
                    except Exception:
                        page.rotate_clockwise(rot)
                writer.add_page(page)

            if len(writer.pages) == 0:
                QMessageBox.warning(self, "PDFSuíte", "Nenhuma página válida para salvar.")
                return

            with open(output_path, "wb") as f:
                writer.write(f)

            QMessageBox.information(self, "PDFSuíte", f"PDF editado salvo em:\n{output_path}")

            self.pages.clear()
            self.rebuild_grid()
            self.status_label.setText("")

        except Exception as e:
            self.status_label.setText("Erro ao gerar PDF")
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro:\n{e}")


# ----------------------------
# PÁGINA: CONVERTER EM PDF
# ----------------------------
class ConvertPage(BaseFileGridPage):
    def __init__(self, main_window):
        super().__init__(main_window, subtitulo=CONVERT_SUBTITLE)
        self.btn_load.clicked.connect(self.load_files)
        self.btn_action.setText("CONVERTER")
        self.btn_action.clicked.connect(self.convert_files)

    def load_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecione arquivos para converter",
            "",
            "Arquivos suportados (*.pdf *.doc *.docx *.xls *.xlsx *.ppt *.pptx *.jpg *.jpeg *.png);;Todos (*.*)",
        )
        for path in paths:
            if path:
                self.adicionar_arquivo(path)
        self.rebuild_grid()

    def convert_files(self):
        if not self.files:
            QMessageBox.warning(self, "PDFSuíte", "Nenhum arquivo carregado.")
            return

        self.status_label.setText("Convertendo...")
        QApplication.processEvents()

        tmp_dir = tempfile.mkdtemp(prefix="pdfsuite_conv_")

        try:
            convertidos = 0

            for info in self.files:
                path = info["path"]
                rot = info.get("rotation", 0)
                base_name = os.path.splitext(os.path.basename(path))[0]

                # deixa o usuário renomear a saída
                sugestao_nome = f"{base_name}.pdf"
                dest_path, _ = QFileDialog.getSaveFileName(
                    self,
                    "Salvar PDF convertido",
                    sugestao_nome,
                    "PDF (*.pdf)",
                )
                if not dest_path:
                    continue

                try:
                    pdf_temp = garantir_pdf(path, tmp_dir)
                except RuntimeError as e:
                    QMessageBox.warning(
                        self,
                        "PDFSuíte",
                        f"Não foi possível converter o arquivo:\n{path}\n\n{e}"
                    )
                    continue

                # se não tiver rotação, copia direto (mantém qualidade)
                if rot == 0:
                    shutil.copy2(pdf_temp, dest_path)
                else:
                    # se tiver rotação, aplica sem recomprimir conteúdo
                    reader = PyPDF2.PdfReader(pdf_temp)
                    writer = PyPDF2.PdfWriter()
                    for pagina in reader.pages:
                        try:
                            pagina.rotate(rot)
                        except Exception:
                            pagina.rotate_clockwise(rot)
                        writer.add_page(pagina)
                    with open(dest_path, "wb") as f:
                        writer.write(f)

                convertidos += 1

            if convertidos == 0:
                QMessageBox.warning(
                    self,
                    "PDFSuíte",
                    "Nenhum arquivo pôde ser convertido."
                )
            else:
                QMessageBox.information(
                    self,
                    "PDFSuíte",
                    "Conversão concluída."
                )

            self.files.clear()
            self.rebuild_grid()
            self.status_label.setText("")

        except Exception as e:
            self.status_label.setText("Erro na conversão")
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro:\n{e}")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


# ----------------------------
# PÁGINA INICIAL (HOME)
# ----------------------------
class HomePage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        # logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        pix = get_logo_pixmap()
        if not pix.isNull():
            logo_label.setPixmap(pix)
        layout.addWidget(logo_label)

        # título + subtítulo
        layout.addWidget(create_title_label())
        layout.addWidget(create_subtitle_label(HOME_SUBTITLE))

        # botões
        btn_box = QVBoxLayout()
        btn_box.setSpacing(12)

        btn_merge = QPushButton("JUNTAR")
        btn_merge.setObjectName("primaryButton")
        btn_merge.setFixedHeight(40)
        btn_merge.clicked.connect(self.main_window.go_merge)
        btn_box.addWidget(btn_merge)

        btn_split = QPushButton("SEPARAR")
        btn_split.setObjectName("secondaryButton")
        btn_split.setFixedHeight(40)
        btn_split.clicked.connect(self.main_window.go_split)
        btn_box.addWidget(btn_split)

        btn_convert = QPushButton("CONVERTER")
        btn_convert.setObjectName("secondaryButton")
        btn_convert.setFixedHeight(40)
        btn_convert.clicked.connect(self.main_window.go_convert)
        btn_box.addWidget(btn_convert)

        layout.addLayout(btn_box)
        layout.addStretch()


# ----------------------------
# JANELA PRINCIPAL (STACK)
# ----------------------------
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(800, 900)

        layout = QVBoxLayout(self)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.home_page = HomePage(self)
        self.merge_page = MergePage(self)
        self.split_page = SplitPage(self)
        self.convert_page = ConvertPage(self)

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.merge_page)
        self.stack.addWidget(self.split_page)
        self.stack.addWidget(self.convert_page)

        self.stack.setCurrentWidget(self.home_page)

    def go_home(self):
        self.stack.setCurrentWidget(self.home_page)

    def go_merge(self):
        self.stack.setCurrentWidget(self.merge_page)

    def go_split(self):
        self.stack.setCurrentWidget(self.split_page)

    def go_convert(self):
        self.stack.setCurrentWidget(self.convert_page)


# ----------------------------
# MAIN
# ----------------------------
def main():
    import sys

    app = QApplication(sys.argv)

    style_path = os.path.join(os.path.dirname(__file__), "stylesuite.qss")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            qss = f.read()
            app.setStyleSheet(qss)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
