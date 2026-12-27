import sys
import os
import numpy as np
import cv2
from PyQt5.QtWidgets import QMainWindow, QApplication, QFileDialog
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt, QCoreApplication

from ui_mainwindow import Ui_MainWindow

MAX_SIZE = 400  # tope de resolución para el cálculo


class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # Rangos y valores por defecto
        self.spinBox.setRange(20, 500);         self.spinBox.setValue(180)     # Nails
        self.spinBox_2.setRange(100, 20000);    self.spinBox_2.setValue(4000)  # Lines
        self.spinBox_3.setRange(1, 5);          self.spinBox_3.setValue(1)     # Line Width
        self.doubleSpinBox.setDecimals(2);      self.doubleSpinBox.setSingleStep(0.01)
        self.doubleSpinBox.setRange(0.01, 1.0); self.doubleSpinBox.setValue(0.08)  # Alpha
        self.doubleSpinBox_2.setDecimals(2);    self.doubleSpinBox_2.setSingleStep(0.1)
        self.doubleSpinBox_2.setRange(0.0, 5.0); self.doubleSpinBox_2.setValue(0.5)  # Penalty

        self.pushButton.clicked.connect(self.load_image)
        self.pushButton_2.clicked.connect(self.on_generate)

        self.image_path = None

    # ---------- carga de imagen ----------
    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Cargar imagen", "",
            "Imágenes (*.png *.jpg *.jpeg *.bmp)"
        )
        if not path:
            return
        self.image_path = path
        pix = QPixmap(path)
        self.show_pixmap(pix, self.label)
        self.plainTextEdit.setPlainText("")   # <-- limpia la secuencia anterior
        self.label_2.clear()  
        self.statusBar.showMessage(f"Cargada: {os.path.basename(path)}")

    def show_pixmap(self, pix, label):
        scaled = pix.scaled(label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        label.setPixmap(scaled)
        label.setAlignment(Qt.AlignCenter)

    def show_array(self, arr, label):
        if arr.dtype != np.uint8:
            arr = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
        arr = np.ascontiguousarray(arr)
        h, w = arr.shape
        qimg = QImage(arr.data, w, h, w, QImage.Format_Grayscale8).copy()
        self.show_pixmap(QPixmap.fromImage(qimg), label)

    # ---------- preprocesado ----------
    def preprocess(self):
        img = cv2.imread(self.image_path, cv2.IMREAD_GRAYSCALE)
        h, w = img.shape
        s = min(h, w)
        img = img[(h - s)//2:(h - s)//2 + s, (w - s)//2:(w - s)//2 + s]
        if s > MAX_SIZE:
            img = cv2.resize(img, (MAX_SIZE, MAX_SIZE))
            s = MAX_SIZE
        
        img = img.astype(np.float32) / 255.0

        # --- realce de contraste ---
        lo, hi = np.percentile(img, (2, 98))
        img = np.clip((img - lo) / (hi - lo + 1e-6), 0, 1)

        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        img = clahe.apply((img * 255).astype(np.uint8)).astype(np.float32) / 255.0
        # ---------------------------

        if self.checkBox.isChecked():
            img = 1.0 - img
        
        yy, xx = np.mgrid[0:s, 0:s]
        mask = (xx - s/2)**2 + (yy - s/2)**2 <= (s/2 - 2)**2
        return (img * mask).astype(np.float32), s

    # ---------- clavos ----------
    def compute_nails(self, s, n):
        R = s/2 - 4
        cx, cy = s/2, s/2
        angles = np.linspace(0, 2*np.pi, n, endpoint=False)
        return np.stack([cx + R*np.cos(angles),
                         cy + R*np.sin(angles)], axis=1)

    # ---------- precalcular píxeles por línea (sparse) ----------
    def precompute_lines(self, nails, shape, width):
        n = len(nails)
        h, w = shape
        pixels, counts = {}, {}
        for i in range(n):
            x1, y1 = int(round(nails[i, 0])), int(round(nails[i, 1]))
            for j in range(i + 1, n):
                x2, y2 = int(round(nails[j, 0])), int(round(nails[j, 1]))
                m = np.zeros((h, w), dtype=np.uint8)
                cv2.line(m, (x1, y1), (x2, y2), 1, width)
                idx = np.flatnonzero(m)
                pixels[(i, j)] = idx
                counts[(i, j)] = len(idx)
        return pixels, counts

    # ---------- generación ----------
    def on_generate(self):
        if self.image_path is None:
            self.statusBar.showMessage("Primero carga una imagen")
            return

        self.statusBar.showMessage("Preprocesando...")
        QCoreApplication.processEvents()
        target, s = self.preprocess()

        n_nails   = self.spinBox.value()
        n_lines   = self.spinBox_2.value()
        line_w    = self.spinBox_3.value()
        alpha     = self.doubleSpinBox.value()
        penalty   = self.doubleSpinBox_2.value()

        nails = self.compute_nails(s, n_nails)

        self.statusBar.showMessage("Precalculando líneas...")
        QCoreApplication.processEvents()
        line_pixels, line_counts = self.precompute_lines(nails, target.shape, line_w)

        canvas = np.zeros_like(target)
        used = {}
        current, prev = 0, -1
        seq = []
        alpha2 = alpha * alpha
        mask_buf = np.zeros_like(target)

        self.statusBar.showMessage("Generando...")
        QCoreApplication.processEvents()

        for step in range(n_lines):
            D = (target - canvas).ravel()
            best_gain, best_j = -np.inf, None

            for j in range(n_nails):
                if j == current or j == prev:
                    continue
                key = (current, j) if current < j else (j, current)
                px  = line_pixels[key]
                cnt = line_counts[key]
                gain = 2.0 * alpha * D[px].sum() - alpha2 * cnt
                if penalty > 0:
                    gain -= penalty * used.get(key, 0) * alpha2 * cnt
                if gain > best_gain:
                    best_gain, best_j = gain, j

            if best_j is None or best_gain <= 0:
                break

            key = (current, best_j) if current < best_j else (best_j, current)
            used[key] = used.get(key, 0) + 1

            mask_buf.fill(0)
            cv2.line(mask_buf,
                     (int(round(nails[current, 0])), int(round(nails[current, 1]))),
                     (int(round(nails[best_j, 0])),  int(round(nails[best_j, 1]))),
                     1.0, line_w)
            canvas = np.clip(canvas + alpha * mask_buf, 0, 1)

            seq.append((current, best_j))
            prev, current = current, best_j

            if step % 200 == 0:
                self.statusBar.showMessage(f"Paso {step}/{n_lines}")
                
                # --- Rellenar plainTextEdit con la secuencia de clavos ---
                if seq:
                    nail_path = [seq[0][0]] + [b for _, b in seq]
                    self.plainTextEdit.setPlainText(",".join(map(str, nail_path)))
                    # Opcional: sin salto de línea automático
                    # self.plainTextEdit.setLineWrapMode(self.plainTextEdit.NoWrap)
                else:
                    self.plainTextEdit.setPlainText("")
                
                QCoreApplication.processEvents()

        self.show_array(canvas, self.label_2)

        if seq:
            with open("secuencia.csv", "w") as f:
                f.write("paso,from,to\n")
                for i, (a, b) in enumerate(seq, 1):
                    f.write(f"{i},{a},{b}\n")

        self.statusBar.showMessage(f"Listo: {len(seq)} líneas → secuencia.csv")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())