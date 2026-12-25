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
    """Widget kustom untuk menggambar penampang samping Weichai X6170ZC-5 (Inline-6) dengan Katup & Turbocharger"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(820, 440)
        self.crank_angle = 0.0  # dalam derajat (0 - 720)
        self.turbo_angle = 0.0  # sudut putar baling-baling turbo
        self.boost_pressure = 0.0  # Bar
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

        # Ukuran & Posisi Blok Mesin (diturunkan agar ada ruang untuk Cylinder Head & Turbo)
        block_x, block_y = 70, 125
        block_w, block_h = w - 160, 250

        # ---------------------------------------------------------
        # 1. MANIFOLD & TURBOCHARGER (Bagian Atas Blok)
        # ---------------------------------------------------------
        cyl_area_w = block_w - 80
        cyl_spacing = cyl_area_w / 6.0
        start_x = block_x + 40

        # Pipa Exhaust Manifold (Merah gelap/Tembaga)
        exhaust_y = block_y - 35
        painter.setPen(QPen(QColor("#9b2c2c"), 10, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(start_x + 25, exhaust_y), QPointF(block_x + block_w - 15, exhaust_y))

        # Pipa Intake Manifold (Biru udara)
        intake_y = block_y - 58
        intake_color = QColor("#2b6cb0") if self.boost_pressure < 0.5 else QColor("#4299e1")
        painter.setPen(QPen(intake_color, 10, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(start_x + 25, intake_y), QPointF(block_x + block_w - 15, intake_y))

        # Rumah Turbocharger di sisi kanan atas
        turbo_cx = block_x + block_w + 18
        turbo_cy = block_y - 46

        # Sisi Kompresor (Biru) - Atas
        painter.setPen(QPen(QColor("#63b3ed"), 2))
        painter.setBrush(QColor("#2c5282"))
        painter.drawEllipse(QPointF(turbo_cx, turbo_cy - 12), 20, 20)

        # Sisi Turbin Gas Buang (Merah Panas) - Bawah
        painter.setPen(QPen(QColor("#fc8181"), 2))
        painter.setBrush(QColor("#742a2a"))
        painter.drawEllipse(QPointF(turbo_cx, turbo_cy + 14), 22, 22)

        # Baling-baling Turbocharger (Berputar)
        self._draw_impeller(painter, turbo_cx, turbo_cy - 12, 14, self.turbo_angle, QColor("#bee3f8"))
        self._draw_impeller(painter, turbo_cx, turbo_cy + 14, 15, -self.turbo_angle, QColor("#fed7d7"))

        # Poros penghubung tengah turbo
        painter.setPen(QPen(QColor("#cbd5e0"), 3))
        painter.drawLine(QPointF(turbo_cx, turbo_cy - 12), QPointF(turbo_cx, turbo_cy + 14))

        # Label Turbocharger
        painter.setPen(QColor("#e2e8f0"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.drawText(QRectF(turbo_cx - 45, turbo_cy - 52, 90, 18), Qt.AlignCenter, "TURBOCHARGER")

        # ---------------------------------------------------------
        # 2. BLOK MESIN & CYLINDER HEAD
        # ---------------------------------------------------------
        painter.setPen(QPen(QColor("#4a5568"), 3))
        painter.setBrush(QColor("#2d3748"))
        painter.drawRoundedRect(block_x, block_y, block_w, block_h, 12, 12)

        # Cylinder Head Cover
        painter.setPen(QPen(QColor("#718096"), 2))
        painter.setBrush(QColor("#3a4659"))
        painter.drawRoundedRect(block_x + 10, block_y - 18, block_w - 20, 26, 5, 5)

        # Label Mesin
        painter.setPen(QColor("#a0aec0"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.drawText(block_x + 15, block_y + 24, "WEICHAI X6170ZC-5 | INLINE-6 MARINE DIESEL (VALVETRAIN & TURBO)")

        # Oil Pan (Karter Oli)
        pan_y = block_y + block_h - 42
        painter.setPen(QPen(QColor("#2c3e50"), 2))
        painter.setBrush(QColor("#1a202c"))
        painter.drawRoundedRect(block_x + 20, pan_y, block_w - 40, 38, 6, 6)

        oil_h = max(0, (self.oil_level / 100.0) * 30)
        if oil_h > 0:
            oil_color = QColor("#d69e2e") if self.oil_pressure > 1.0 else QColor("#b7791f")
            oil_color.setAlpha(200)
            painter.setBrush(oil_color)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(block_x + 22, pan_y + 36 - oil_h, block_w - 44, oil_h, 3, 3)

        # Electric Starter Motor
        starter_rect = QRectF(block_x - 45, pan_y - 35, 45, 32)
        painter.setPen(QPen(QColor("#718096"), 2))
        painter.setBrush(QColor("#e53e3e") if self.starter_active else QColor("#4a5568"))
        painter.drawRoundedRect(starter_rect, 5, 5)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 7, QFont.Bold))
        painter.drawText(starter_rect, Qt.AlignCenter, "START\nMTR")

        # ---------------------------------------------------------
        # 3. SILINDER, PISTON, DAN KATUP (INTAKE / EXHAUST)
        # ---------------------------------------------------------
        crank_center_y = pan_y - 25
        stroke_radius = 26.0
        rod_length = 68.0

        for i in range(6):
            cx = start_x + (i + 0.5) * cyl_spacing
            phase = (self.crank_angle + self.firing_order_phases[i] + (360 if i in [1, 2, 4] else 0)) % 720
            rad = math.radians(phase % 360)

            crank_pin_x = cx + math.sin(rad) * stroke_radius
            crank_pin_y = crank_center_y - math.cos(rad) * stroke_radius

            dx = crank_pin_x - cx
            dy_rod = math.sqrt(max(0, rod_length**2 - dx**2))
            piston_pin_y = crank_pin_y - dy_rod
            piston_top_y = piston_pin_y - 20

            liner_w = cyl_spacing * 0.65
            liner_x = cx - liner_w / 2
            liner_top_y = block_y + 38
            liner_h = crank_center_y - liner_top_y - 10

            # Dinding Liner
            painter.setPen(QPen(QColor("#718096"), 2))
            painter.setBrush(QColor("#1a202c"))
            painter.drawRect(QRectF(liner_x, liner_top_y, liner_w, liner_h))

            # Hitung bukaan katup (Lift dalam piksel)
            # Intake terbuka di 0 - 180 derajat
            intake_lift = 0.0
            if 0 <= phase <= 180:
                intake_lift = math.sin(math.radians(phase)) * 11.0

            # Exhaust terbuka di 540 - 720 derajat
            exhaust_lift = 0.0
            if 540 <= phase <= 720:
                exhaust_lift = math.sin(math.radians(phase - 540)) * 11.0

            # Efek Gas di Ruang Bakar
            chamber_h = max(2, piston_top_y - liner_top_y)
            if self.engine_running and self.fuel_flow > 0.1:
                if 350 <= phase <= 480:
                    # Pembakaran (Oranye terang)
                    intensity = max(0, 255 - int((phase - 350) * 1.8))
                    grad = QLinearGradient(cx, liner_top_y, cx, piston_top_y)
                    grad.setColorAt(0, QColor(255, 160, 0, intensity))
                    grad.setColorAt(1, QColor(255, 60, 0, int(intensity * 0.35)))
                    painter.setBrush(grad)
                    painter.setPen(Qt.NoPen)
                    painter.drawRect(QRectF(liner_x + 1, liner_top_y + 1, liner_w - 2, chamber_h))
                elif 180 <= phase < 350:
                    # Kompresi (Biru udara)
                    alpha = int(((phase - 180) / 170.0) * 140)
                    painter.setBrush(QColor(66, 153, 225, alpha))
                    painter.setPen(Qt.NoPen)
                    painter.drawRect(QRectF(liner_x + 1, liner_top_y + 1, liner_w - 2, chamber_h))
                elif 540 <= phase <= 720:
                    # Buang (Abu-abu panas)
                    painter.setBrush(QColor(160, 174, 192, 65))
                    painter.setPen(Qt.NoPen)
                    painter.drawRect(QRectF(liner_x + 1, liner_top_y + 1, liner_w - 2, chamber_h))

            # Gambar Katup Intake (Kiri) & Exhaust (Kanan)
            valve_y_base = liner_top_y
            in_vx = cx - liner_w * 0.24
            ex_vx = cx + liner_w * 0.24

            # Saluran (Port) menuju manifold
            painter.setPen(QPen(QColor("#2b6cb0"), 3))
            painter.drawLine(QPointF(in_vx, valve_y_base - 4), QPointF(in_vx, intake_y))
            painter.setPen(QPen(QColor("#9b2c2c"), 3))
            painter.drawLine(QPointF(ex_vx, valve_y_base - 4), QPointF(ex_vx, exhaust_y))

            # Batang & Payung Katup Intake
            painter.setPen(QPen(QColor("#63b3ed"), 3))
            painter.drawLine(QPointF(in_vx, valve_y_base - 24 + intake_lift), QPointF(in_vx, valve_y_base + intake_lift))
            painter.setPen(QPen(QColor("#90cdf4"), 3.5))
            painter.drawLine(QPointF(in_vx - 8, valve_y_base + intake_lift), QPointF(in_vx + 8, valve_y_base + intake_lift))

            # Batang & Payung Katup Exhaust
            painter.setPen(QPen(QColor("#fc8181"), 3))
            painter.drawLine(QPointF(ex_vx, valve_y_base - 24 + exhaust_lift), QPointF(ex_vx, valve_y_base + exhaust_lift))
            painter.setPen(QPen(QColor("#feb2b2"), 3.5))
            painter.drawLine(QPointF(ex_vx - 8, valve_y_base + exhaust_lift), QPointF(ex_vx + 8, valve_y_base + exhaust_lift))

            # Connecting Rod
            painter.setPen(QPen(QColor("#cbd5e0"), 6, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(cx, piston_pin_y), QPointF(crank_pin_x, crank_pin_y))

            # Piston
            piston_grad = QLinearGradient(liner_x, piston_top_y, liner_x + liner_w, piston_top_y)
            piston_grad.setColorAt(0, QColor("#718096"))
            piston_grad.setColorAt(0.5, QColor("#edf2f7"))
            piston_grad.setColorAt(1, QColor("#718096"))
            painter.setPen(QPen(QColor("#2d3748"), 1))
            painter.setBrush(piston_grad)
            painter.drawRoundedRect(QRectF(liner_x + 2, piston_top_y, liner_w - 4, 32), 3, 3)

            # Ring Piston
            painter.setPen(QPen(QColor("#1a202c"), 1.5))
            painter.drawLine(QPointF(liner_x + 3, piston_top_y + 6), QPointF(liner_x + liner_w - 3, piston_top_y + 6))
            painter.drawLine(QPointF(liner_x + 3, piston_top_y + 11), QPointF(liner_x + liner_w - 3, piston_top_y + 11))

            # Crankshaft Web & Pin
            painter.setBrush(QColor("#4a5568"))
            painter.setPen(QPen(QColor("#a0aec0"), 1.5))
            painter.drawEllipse(QPointF(cx, crank_center_y), 9, 9)
            painter.setBrush(QColor("#e2e8f0"))
            painter.drawEllipse(QPointF(crank_pin_x, crank_pin_y), 4.5, 4.5)

            # Nomor Silinder
            painter.setPen(QColor("#e2e8f0"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
            painter.drawText(QRectF(liner_x, block_y - 16, liner_w, 16), Qt.AlignCenter, f"C{i+1}")

        # Garis poros Crankshaft utama
        painter.setPen(QPen(QColor("#a0aec0"), 3, Qt.DashLine))
        painter.drawLine(QPointF(block_x + 10, crank_center_y), QPointF(block_x + block_w - 10, crank_center_y))

        # Status Peringatan
        if self.overheat_or_seize:
            painter.setPen(QColor("#fc8181"))
            painter.setFont(QFont("Segoe UI", 14, QFont.Bold))
            painter.drawText(QRectF(0, h - 35, w, 30), Qt.AlignCenter, "ALARM: ENGINE SEIZED / LOW LUBE OIL PRESSURE!")

    def _draw_impeller(self, painter, cx, cy, radius, angle_deg, color):
        """Menggambar baling-baling turbocharger yang berputar"""
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(angle_deg)
        painter.setPen(QPen(color, 2.5, Qt.SolidLine, Qt.RoundCap))
        for k in range(6):
            rad = math.radians(k * 60)
            painter.drawLine(QPointF(0, 0), QPointF(math.cos(rad) * radius, math.sin(rad) * radius))
        painter.restore()


class WeichaiSimulatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simulator Marine Diesel - Weichai X6170ZC-5")
        self.resize(900, 720)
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
        self.fuel_filter_health = 100
        self.oil_level = 100.0
        self.oil_pressure = 0.0
        self.boost_pressure = 0.0
        self.overheat_seize = False

        self.init_ui()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_simulation)
        self.timer.start(20)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        self.engine_view = EngineCrossSectionWidget()
        main_layout.addWidget(self.engine_view)

        controls_layout = QHBoxLayout()

        # -- Kontrol Utama --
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

        # -- Sistem Pendukung --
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

        # -- Instrumentasi --
        inst_group = QGroupBox("Instrumentasi")
        inst_grid = QGridLayout(inst_group)

        inst_grid.addWidget(QLabel("Putaran Mesin:"), 0, 0)
        self.lbl_rpm = QLabel("0 RPM")
        self.lbl_rpm.setStyleSheet("font-size: 17px; font-weight: bold; color: #63b3ed;")
        inst_grid.addWidget(self.lbl_rpm, 0, 1)

        self.bar_rpm = QProgressBar()
        self.bar_rpm.setRange(0, 1600)
        self.bar_rpm.setTextVisible(False)
        inst_grid.addWidget(self.bar_rpm, 1, 0, 1, 2)

        inst_grid.addWidget(QLabel("Tekanan Oli:"), 2, 0)
        self.lbl_oil_press = QLabel("0.0 Bar")
        self.lbl_oil_press.setStyleSheet("font-size: 15px; font-weight: bold; color: #ecc94b;")
        inst_grid.addWidget(self.lbl_oil_press, 2, 1)

        inst_grid.addWidget(QLabel("Turbo Boost:"), 3, 0)
        self.lbl_boost = QLabel("0.00 Bar")
        self.lbl_boost.setStyleSheet("font-size: 15px; font-weight: bold; color: #63b3ed;")
        inst_grid.addWidget(self.lbl_boost, 3, 1)

        inst_grid.addWidget(QLabel("Status Mesin:"), 4, 0)
        self.lbl_status = QLabel("STOPPED")
        self.lbl_status.setStyleSheet("font-weight: bold; color: #a0aec0;")
        inst_grid.addWidget(self.lbl_status, 4, 1)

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
            self.overheat_seize = False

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

        if self.overheat_seize:
            self.rpm = max(0.0, self.rpm - 120 * dt * 5)
            self.engine_running = False
        elif self.starter_pressed and not self.engine_running:
            self.rpm = min(220.0, self.rpm + 180.0 * dt * 3)
            if self.rpm >= 170.0 and self.fuel_filter_health > 15:
                self.engine_running = True
        elif self.engine_running:
            filter_factor = self.fuel_filter_health / 100.0
            gov_target = float(self.slider_gov.value())

            if self.fuel_filter_health < 15:
                self.engine_running = False
            elif self.fuel_filter_health < 45:
                hunting = random.uniform(-45, 45)
                self.target_rpm = max(400.0, gov_target * (0.4 + 0.6 * filter_factor) + hunting)
            else:
                self.target_rpm = gov_target

            diff = self.target_rpm - self.rpm
            self.rpm += diff * 2.5 * dt
        else:
            self.rpm = max(0.0, self.rpm - 350.0 * dt)

        # Tekanan Oli
        if self.rpm > 30 and self.oil_level > 15:
            oil_factor = min(1.0, self.oil_level / 60.0)
            target_press = min(5.8, (self.rpm / 1500.0) * 5.2 * oil_factor + 0.8)
            self.oil_pressure += (target_press - self.oil_pressure) * 4.0 * dt
        else:
            self.oil_pressure = max(0.0, self.oil_pressure - 2.0 * dt)

        # Tekanan Boost Turbocharger (naik signifikan di atas 600 RPM)
        if self.engine_running and self.rpm > 500:
            target_boost = max(0.0, ((self.rpm - 500) / 1000.0) ** 1.4 * 1.45)
            self.boost_pressure += (target_boost - self.boost_pressure) * 3.0 * dt
        else:
            self.boost_pressure = max(0.0, self.boost_pressure - 1.5 * dt)

        if self.engine_running and self.rpm > 450 and self.oil_pressure < 0.8:
            self.overheat_seize = True
            self.engine_running = False

        # Update Visualisasi
        visual_deg_per_sec = (self.rpm / 60.0) * 360.0 * 0.15
        self.engine_view.crank_angle = (self.engine_view.crank_angle + visual_deg_per_sec * dt) % 720.0
        # Kecepatan putar visual baling-baling turbo
        self.engine_view.turbo_angle = (self.engine_view.turbo_angle + (self.rpm * 0.8 + self.boost_pressure * 600) * dt) % 360.0
        self.engine_view.boost_pressure = self.boost_pressure
        self.engine_view.rpm = self.rpm
        self.engine_view.fuel_flow = (self.fuel_filter_health / 100.0) if self.engine_running else 0.0
        self.engine_view.oil_pressure = self.oil_pressure
        self.engine_view.oil_level = self.oil_level
        self.engine_view.starter_active = self.starter_pressed
        self.engine_view.engine_running = self.engine_running
        self.engine_view.overheat_or_seize = self.overheat_seize
        self.engine_view.update()

        # Update Label
        self.lbl_rpm.setText(f"{int(self.rpm)} RPM")
        self.bar_rpm.setValue(int(self.rpm))
        self.lbl_oil_press.setText(f"{self.oil_pressure:.1f} Bar")
        self.lbl_boost.setText(f"{self.boost_pressure:.2f} Bar")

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