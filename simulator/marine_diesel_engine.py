import sys
import math
import random
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel, QGroupBox, QGridLayout, QProgressBar
)
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QLinearGradient, QFont


class EngineCrossSectionWidget(QWidget):
    """Widget kustom untuk menggambar penampang samping Weichai X6170ZC-5 (Inline-6)"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(780, 380)
        self.crank_angle = 0.0  # dalam derajat
        self.rpm = 0.0
        self.firing_order_phases = [0, 240, 120, 120, 240, 0]  # Offset sudut 1-5-3-6-2-4
        self.fuel_flow = 0.0
        self.oil_pressure = 0.0
        self.oil_level = 100.0
        self.starter_active = False
        self.engine_running = False
        self.overheat_or_seize = False

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # Latar belakang ruang mesin
        painter.fillRect(0, 0, w, h, QColor("#181c20"))

        # Gambar Blok Mesin Utama (Engine Block)
        block_x, block_y = 70, 60
        block_w, block_h = w - 140, 260
        painter.setPen(QPen(QColor("#4a5568"), 3))
        painter.setBrush(QColor("#2d3748"))
        painter.drawRoundedRect(block_x, block_y, block_w, block_h, 12, 12)

        # Label Mesin
        painter.setPen(QColor("#a0aec0"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.drawText(block_x + 15, block_y + 22, "WEICHAI X6170ZC-5 | INLINE-6 MARINE DIESEL (SIDE SECTION)")

        # Gambar Oil Pan (Karter Oli) di bagian bawah
        pan_y = block_y + block_h - 45
        painter.setPen(QPen(QColor("#2c3e50"), 2))
        painter.setBrush(QColor("#1a202c"))
        painter.drawRoundedRect(block_x + 20, pan_y, block_w - 40, 40, 6, 6)

        # Level Oli di dalam Karter
        oil_h = max(0, (self.oil_level / 100.0) * 32)
        if oil_h > 0:
            oil_color = QColor("#d69e2e") if self.oil_pressure > 1.0 else QColor("#b7791f")
            oil_color.setAlpha(200)
            painter.setBrush(oil_color)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(block_x + 22, pan_y + 38 - oil_h, block_w - 44, oil_h, 3, 3)

        # Gambar Electric Starter Motor (Sisi Kiri Bawah / Flywheel)
        starter_rect = QRectF(block_x - 45, pan_y - 35, 45, 32)
        painter.setPen(QPen(QColor("#718096"), 2))
        painter.setBrush(QColor("#e53e3e") if self.starter_active else QColor("#4a5568"))
        painter.drawRoundedRect(starter_rect, 5, 5)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 7, QFont.Bold))
        painter.drawText(starter_rect, Qt.AlignCenter, "START\nMTR")

        # Gambar 6 Silinder (Inline 6)
        cyl_area_w = block_w - 100
        cyl_spacing = cyl_area_w / 6.0
        start_x = block_x + 50
        crank_center_y = pan_y - 25
        stroke_radius = 28.0
        rod_length = 72.0

        for i in range(6):
            cx = start_x + (i + 0.5) * cyl_spacing
            # Sudut total untuk siklus 4-tak (0 - 720 derajat)
            phase = (self.crank_angle + self.firing_order_phases[i] + (360 if i in [1, 2, 4] else 0)) % 720
            rad = math.radians(phase % 360)

            # Posisi crank pin
            crank_pin_x = cx + math.sin(rad) * stroke_radius
            crank_pin_y = crank_center_y - math.cos(rad) * stroke_radius

            # Posisi Piston (Y)
            dx = crank_pin_x - cx
            dy_rod = math.sqrt(max(0, rod_length**2 - dx**2))
            piston_pin_y = crank_pin_y - dy_rod
            piston_top_y = piston_pin_y - 22

            # Dinding Liner Silinder
            liner_w = cyl_spacing * 0.65
            liner_x = cx - liner_w / 2
            liner_top_y = block_y + 40
            liner_h = crank_center_y - liner_top_y - 10

            painter.setPen(QPen(QColor("#718096"), 2))
            painter.setBrush(QColor("#1a202c"))
            painter.drawRect(QRectF(liner_x, liner_top_y, liner_w, liner_h))

            # Efek Ruang Bakar (Langkah Usaha / Power Stroke di sekitar 360° - 450°)
            chamber_h = max(2, piston_top_y - liner_top_y)
            if self.engine_running and self.fuel_flow > 0.1:
                if 350 <= phase <= 460:
                    # Pembakaran (Oranye terang memudar)
                    intensity = max(0, 255 - int((phase - 350) * 2))
                    grad = QLinearGradient(cx, liner_top_y, cx, piston_top_y)
                    grad.setColorAt(0, QColor(255, 160, 0, intensity))
                    grad.setColorAt(1, QColor(255, 60, 0, int(intensity * 0.4)))
                    painter.setBrush(grad)
                    painter.setPen(Qt.NoPen)
                    painter.drawRect(QRectF(liner_x + 1, liner_top_y + 1, liner_w - 2, chamber_h))
                elif 180 <= phase < 350:
                    # Kompresi (Biru udara panas)
                    alpha = int(((phase - 180) / 170.0) * 140)
                    painter.setBrush(QColor(66, 153, 225, alpha))
                    painter.setPen(Qt.NoPen)
                    painter.drawRect(QRectF(liner_x + 1, liner_top_y + 1, liner_w - 2, chamber_h))

            # Connecting Rod (Stang Piston)
            painter.setPen(QPen(QColor("#cbd5e0"), 6, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(cx, piston_pin_y), QPointF(crank_pin_x, crank_pin_y))

            # Piston
            piston_grad = QLinearGradient(liner_x, piston_top_y, liner_x + liner_w, piston_top_y)
            piston_grad.setColorAt(0, QColor("#718096"))
            piston_grad.setColorAt(0.5, QColor("#edf2f7"))
            piston_grad.setColorAt(1, QColor("#718096"))
            painter.setPen(QPen(QColor("#2d3748"), 1))
            painter.setBrush(piston_grad)
            painter.drawRoundedRect(QRectF(liner_x + 2, piston_top_y, liner_w - 4, 34), 3, 3)

            # Ring Piston
            painter.setPen(QPen(QColor("#1a202c"), 1.5))
            painter.drawLine(QPointF(liner_x + 3, piston_top_y + 6), QPointF(liner_x + liner_w - 3, piston_top_y + 6))
            painter.drawLine(QPointF(liner_x + 3, piston_top_y + 11), QPointF(liner_x + liner_w - 3, piston_top_y + 11))

            # Crankshaft Web & Pin
            painter.setBrush(QColor("#4a5568"))
            painter.setPen(QPen(QColor("#a0aec0"), 1.5))
            painter.drawEllipse(QPointF(cx, crank_center_y), 10, 10)
            painter.setBrush(QColor("#e2e8f0"))
            painter.drawEllipse(QPointF(crank_pin_x, crank_pin_y), 5, 5)

            # Nomor Silinder
            painter.setPen(QColor("#a0aec0"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
            painter.drawText(QRectF(liner_x, liner_top_y - 18, liner_w, 16), Qt.AlignCenter, f"CYL {i+1}")

        # Garis poros Crankshaft utama
        painter.setPen(QPen(QColor("#a0aec0"), 3, Qt.DashLine))
        painter.drawLine(QPointF(block_x + 10, crank_center_y), QPointF(block_x + block_w - 10, crank_center_y))

        # Status Peringatan jika ada
        if self.overheat_or_seize:
            painter.setPen(QColor("#fc8181"))
            painter.setFont(QFont("Segoe UI", 14, QFont.Bold))
            painter.drawText(QRectF(0, h - 35, w, 30), Qt.AlignCenter, "ALARM: ENGINE SEIZED / LOW LUBE OIL PRESSURE!")


class WeichaiSimulatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simulator Marine Diesel - Weichai X6170ZC-5")
        self.resize(860, 680)
        self.setStyleSheet("""
            QMainWindow { background-color: #121518; color: #e2e8f0; }
            QGroupBox { border: 1px solid #2d3748; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #cbd5e0; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
            QLabel { color: #e2e8f0; font-size: 12px; }
            QPushButton { background-color: #2b6cb0; color: white; border-radius: 5px; padding: 10px; font-weight: bold; }
            QPushButton:hover { background-color: #3182ce; }
            QPushButton:pressed { background-color: #2c5282; }
        """)

        # State Mesin
        self.rpm = 0.0
        self.target_rpm = 0.0
        self.engine_running = False
        self.starter_pressed = False
        self.fuel_filter_health = 100  # % (100 = bersih, 0 = buntu)
        self.oil_level = 100.0          # %
        self.oil_pressure = 0.0         # Bar (0 - 6 bar)
        self.overheat_seize = False

        self.init_ui()

        # Timer Simulasi Fisika (50 Hz)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_simulation)
        self.timer.start(20)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # 1. Visualisasi Penampang Mesin
        self.engine_view = EngineCrossSectionWidget()
        main_layout.addWidget(self.engine_view)

        # 2. Panel Kontrol & Instrumentasi
        controls_layout = QHBoxLayout()

        # -- Grup Kontrol Utama (Starter & Governor) --
        ctrl_group = QGroupBox("Kontrol Operasi")
        ctrl_grid = QGridLayout(ctrl_group)

        self.btn_starter = QPushButton("ELECTRIC STARTER\n(Tahan untuk Start)")
        self.btn_starter.setStyleSheet("background-color: #c53030; font-size: 13px; padding: 14px;")
        self.btn_starter.pressed.connect(self.on_starter_pressed)
        self.btn_starter.released.connect(self.on_starter_released)
        ctrl_grid.addWidget(self.btn_starter, 0, 0, 1, 2)

        self.btn_stop = QPushButton("EMERGENCY / FUEL STOP")
        self.btn_stop.setStyleSheet("background-color: #4a5568; padding: 8px;")
        self.btn_stop.clicked.connect(self.stop_engine)
        ctrl_grid.addWidget(self.btn_stop, 1, 0, 1, 2)

        ctrl_grid.addWidget(QLabel("Governor (Throttle):"), 2, 0)
        self.lbl_gov = QLabel("Idle (600 RPM)")
        ctrl_grid.addWidget(self.lbl_gov, 2, 1)

        self.slider_gov = QSlider(Qt.Horizontal)
        self.slider_gov.setRange(600, 1500)
        self.slider_gov.setValue(600)
        self.slider_gov.valueChanged.connect(lambda v: self.lbl_gov.setText(f"{v} RPM"))
        ctrl_grid.addWidget(self.slider_gov, 3, 0, 1, 2)

        controls_layout.addWidget(ctrl_group)

        # -- Grup Sistem Pendukung (Fuel Filter & Lube Oil) --
        sys_group = QGroupBox("Sistem Bahan Bakar & Pelumasan")
        sys_grid = QGridLayout(sys_group)

        sys_grid.addWidget(QLabel("Kondisi Fuel Filter:"), 0, 0)
        self.lbl_filter = QLabel("100% (Bersih)")
        sys_grid.addWidget(self.lbl_filter, 0, 1)

        self.slider_filter = QSlider(Qt.Horizontal)
        self.slider_filter.setRange(0, 100)
        self.slider_filter.setValue(100)
        self.slider_filter.valueChanged.connect(self.on_filter_changed)
        sys_grid.addWidget(self.slider_filter, 1, 0, 1, 2)

        sys_grid.addWidget(QLabel("Level Lube Oil:"), 2, 0)
        self.lbl_oil_lvl = QLabel("100%")
        sys_grid.addWidget(self.lbl_oil_lvl, 2, 1)

        self.slider_oil = QSlider(Qt.Horizontal)
        self.slider_oil.setRange(0, 100)
        self.slider_oil.setValue(100)
        self.slider_oil.valueChanged.connect(self.on_oil_changed)
        sys_grid.addWidget(self.slider_oil, 3, 0, 1, 2)

        controls_layout.addWidget(sys_group)

        # -- Grup Instrumentasi (Readout) --
        inst_group = QGroupBox("Instrumentasi")
        inst_grid = QGridLayout(inst_group)

        inst_grid.addWidget(QLabel("Putaran Mesin (RPM):"), 0, 0)
        self.lbl_rpm = QLabel("0 RPM")
        self.lbl_rpm.setStyleSheet("font-size: 18px; font-weight: bold; color: #63b3ed;")
        inst_grid.addWidget(self.lbl_rpm, 0, 1)

        self.bar_rpm = QProgressBar()
        self.bar_rpm.setRange(0, 1600)
        self.bar_rpm.setTextVisible(False)
        inst_grid.addWidget(self.bar_rpm, 1, 0, 1, 2)

        inst_grid.addWidget(QLabel("Tekanan Oli (Bar):"), 2, 0)
        self.lbl_oil_press = QLabel("0.0 Bar")
        self.lbl_oil_press.setStyleSheet("font-size: 16px; font-weight: bold; color: #ecc94b;")
        inst_grid.addWidget(self.lbl_oil_press, 2, 1)

        inst_grid.addWidget(QLabel("Status Mesin:"), 3, 0)
        self.lbl_status = QLabel("STOPPED")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #a0aec0;")
        inst_grid.addWidget(self.lbl_status, 3, 1)

        controls_layout.addWidget(inst_group)
        main_layout.addLayout(controls_layout)

    def on_starter_pressed(self):
        if not self.overheat_seize:
            self.starter_pressed = True

    def on_starter_released(self):
        self.starter_pressed = False

    def stop_engine(self):
        self.engine_running = False
        self.starter_pressed = False
        if self.overheat_seize and self.oil_level > 30:
            self.overheat_seize = False  # Reset proteksi setelah oli diisi

    def on_filter_changed(self, val):
        self.fuel_filter_health = val
        if val > 60:
            self.lbl_filter.setText(f"{val}% (Bersih)")
        elif val > 25:
            self.lbl_filter.setText(f"{val}% (Kotor - Aliran Drop)")
        else:
            self.lbl_filter.setText(f"{val}% (Tersumbat!)")

    def on_oil_changed(self, val):
        self.oil_level = float(val)
        self.lbl_oil_lvl.setText(f"{val}%")

    def update_simulation(self):
        dt = 0.02

        # 1. Logika Starter & Pembakaran
        if self.overheat_seize:
            self.rpm = max(0.0, self.rpm - 120 * dt * 5)
            self.engine_running = False
        elif self.starter_pressed and not self.engine_running:
            # Motor starter memutar mesin ke ~220 RPM
            self.rpm = min(220.0, self.rpm + 180.0 * dt * 3)
            # Syarat hidup: RPM cukup dan filter tidak benar-benar buntu
            if self.rpm >= 170.0 and self.fuel_filter_health > 15:
                self.engine_running = True
        elif self.engine_running:
            # Hitung pengaruh Fuel Filter ke suplai bahan bakar
            filter_factor = self.fuel_filter_health / 100.0
            gov_target = float(self.slider_gov.value())

            if self.fuel_filter_health < 15:
                # Filter buntu -> mesin mati kelaparan bahan bakar
                self.engine_running = False
            elif self.fuel_filter_health < 45:
                # Filter kotor -> RPM drop & hunting (tidak stabil)
                hunting = random.uniform(-45, 45)
                self.target_rpm = max(400.0, gov_target * (0.4 + 0.6 * filter_factor) + hunting)
            else:
                self.target_rpm = gov_target

            # Respons Governor (akselerasi/deselerasi halus)
            diff = self.target_rpm - self.rpm
            self.rpm += diff * 2.5 * dt
        else:
            # Mesin mati, deselerasi karena gesekan/kompresi
            self.rpm = max(0.0, self.rpm - 350.0 * dt)

        # 2. Logika Tekanan Oli (Lube Oil Pressure)
        if self.rpm > 30 and self.oil_level > 15:
            oil_factor = min(1.0, self.oil_level / 60.0)
            target_press = min(5.8, (self.rpm / 1500.0) * 5.2 * oil_factor + 0.8)
            self.oil_pressure += (target_press - self.oil_pressure) * 4.0 * dt
        else:
            self.oil_pressure = max(0.0, self.oil_pressure - 2.0 * dt)

        # Proteksi Tekanan Oli Rendah
        if self.engine_running and self.rpm > 450 and self.oil_pressure < 0.8:
            self.overheat_seize = True
            self.engine_running = False

        # 3. Update Visualisasi & Crank Angle
        # Skalakan kecepatan visual agar piston tetap terlihat jelas di layar
        visual_deg_per_sec = (self.rpm / 60.0) * 360.0 * 0.15
        self.engine_view.crank_angle = (self.engine_view.crank_angle + visual_deg_per_sec * dt) % 720.0
        self.engine_view.rpm = self.rpm
        self.engine_view.fuel_flow = (self.fuel_filter_health / 100.0) if self.engine_running else 0.0
        self.engine_view.oil_pressure = self.oil_pressure
        self.engine_view.oil_level = self.oil_level
        self.engine_view.starter_active = self.starter_pressed
        self.engine_view.engine_running = self.engine_running
        self.engine_view.overheat_or_seize = self.overheat_seize
        self.engine_view.update()

        # 4. Update Label Instrumentasi
        self.lbl_rpm.setText(f"{int(self.rpm)} RPM")
        self.bar_rpm.setValue(int(self.rpm))
        self.lbl_oil_press.setText(f"{self.oil_pressure:.1f} Bar")

        if self.overheat_seize:
            self.lbl_status.setText("ALARM: SEIZED")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #fc8181;")
        elif self.engine_running:
            self.lbl_status.setText("RUNNING")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #68d391;")
        elif self.starter_pressed:
            self.lbl_status.setText("CRANKING...")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #f6e05e;")
        else:
            self.lbl_status.setText("STOPPED")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #a0aec0;")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = WeichaiSimulatorWindow()
    window.show()
    sys.exit(app.exec())