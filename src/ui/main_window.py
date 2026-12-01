import time
import cv2
from datetime import datetime

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QMessageBox, QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView
)

from src.camera.webcam import Webcam
from src.vision.face_detector import FaceDetector
from src.vision.eye_tracker import EyeTracker
from src.vision.object_detector import PhoneDetector
from src.activity.activity_tracker import ActivityTracker
from src.database.db import FocusDatabase


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FocusAI | Activity Monitor")
        self.resize(1240, 830)

        self.webcam = None
        self.detector = None
        self.phone_detector = None
        self.activity = ActivityTracker(away_grace_seconds=3)
        self.database = FocusDatabase()
        self.last_phone_check = 0.0
        self.phone_detected = False
        self.phone_boxes = []
        self.session_started_at = None
        self._build_ui()
        self._refresh_daily_summary()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(15)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("FocusAI")
        title.setObjectName("title")
        subtitle = QLabel("AI-assisted visual attention & activity monitor")
        subtitle.setObjectName("muted")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()
        self.camera_status = QLabel("● Camera stopped")
        self.camera_status.setObjectName("status")
        header.addWidget(self.camera_status)
        root.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("mainTabs")
        root.addWidget(self.tabs, 1)

        dashboard = QWidget()
        dashboard_layout = QVBoxLayout(dashboard)
        dashboard_layout.setContentsMargins(8, 12, 8, 8)
        dashboard_layout.setSpacing(14)

        body = QHBoxLayout()
        body.setSpacing(16)
        self.preview = QLabel("Start FocusAI to begin")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(640, 390)
        self.preview.setObjectName("preview")
        body.addWidget(self.preview, 3)

        side = QVBoxLayout()
        side.setSpacing(9)
        self.current_card, self.current_value = self._metric_card("CURRENT ACTIVITY", "Unknown")
        self.gaze_card, self.gaze_value = self._metric_card("GAZE ESTIMATE", "Not tracked")
        self.phone_card, self.phone_value = self._metric_card("PHONE DETECTION", "Unavailable")
        self.session_card, self.session_value = self._metric_card("CURRENT SESSION", "00:00:00")
        self.daily_card, self.daily_value = self._metric_card("ESTIMATED WORK TODAY", "00:00:00")
        self.count_card, self.count_value = self._metric_card("SESSIONS TODAY", "0")
        for card in (self.current_card, self.gaze_card, self.phone_card,
                     self.session_card, self.daily_card, self.count_card):
            side.addWidget(card)
        side.addStretch()
        body.addLayout(side, 1)
        dashboard_layout.addLayout(body, 1)

        activity_title = QLabel("Current session activity totals")
        activity_title.setObjectName("sectionTitle")
        dashboard_layout.addWidget(activity_title)
        self.activity_rows = {}
        timeline = QHBoxLayout()
        timeline.setSpacing(8)
        for key, label in [
            ("Screen-facing estimate", "Screen-facing"),
            ("Looking away estimate", "Looking away"),
            ("Phone visible", "Phone visible"),
            ("Away from desk", "Away from desk"),
            ("Unknown", "Unknown"),
        ]:
            card, value = self._metric_card(label.upper(), "00:00:00")
            self.activity_rows[key] = value
            timeline.addWidget(card)
        dashboard_layout.addLayout(timeline)

        footer = QHBoxLayout()
        self.start_all_btn = QPushButton("Start FocusAI")
        self.start_all_btn.clicked.connect(self.start_all)
        self.stop_all_btn = QPushButton("Stop FocusAI & save session")
        self.stop_all_btn.setObjectName("secondary")
        self.stop_all_btn.clicked.connect(self.stop_all)
        footer.addWidget(self.start_all_btn)
        footer.addStretch()
        footer.addWidget(self.stop_all_btn)
        dashboard_layout.addLayout(footer)

        note = QLabel(
            "Work time is an estimate based on screen-facing detection, not proof of productivity. "
            "Daily totals are saved locally on this PC. Webcam frames are not saved or uploaded."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        dashboard_layout.addWidget(note)
        self.tabs.addTab(dashboard, "Dashboard")

        history_page = QWidget()
        history_layout = QVBoxLayout(history_page)
        history_layout.setContentsMargins(8, 12, 8, 8)
        history_header = QHBoxLayout()
        history_heading = QLabel("Work history")
        history_heading.setObjectName("sectionTitle")
        history_header.addWidget(history_heading)
        history_header.addStretch()
        self.refresh_history_btn = QPushButton("Refresh")
        self.refresh_history_btn.setObjectName("secondary")
        self.refresh_history_btn.clicked.connect(self.refresh_history)
        history_header.addWidget(self.refresh_history_btn)
        history_layout.addLayout(history_header)

        history_description = QLabel("Saved daily estimated work time")
        history_description.setObjectName("muted")
        history_layout.addWidget(history_description)

        self.history_table = QTableWidget(0, 3)
        self.history_table.setHorizontalHeaderLabels(["Date", "Worked", "Sessions"])
        self.history_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.history_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.history_table.setAlternatingRowColors(True)
        history_layout.addWidget(self.history_table, 1)
        self.history_empty_label = QLabel(
            "No saved sessions yet. Start FocusAI and save a session to see it here."
        )
        self.history_empty_label.setObjectName("muted")
        history_layout.addWidget(self.history_empty_label)
        self.tabs.addTab(history_page, "History")

        self.setStyleSheet("""
            QWidget#central { background: #10141d; color: #eef2f8; }
            QLabel { color: #eef2f8; font-size: 13px; }
            QLabel#title { font-size: 28px; font-weight: 700; }
            QLabel#sectionTitle { font-size: 16px; font-weight: 700; }
            QLabel#muted { color: #98a4b8; font-size: 11px; }
            QLabel#status { color: #8bd5a8; font-weight: 600; }
            QLabel#preview { background: #080b11; border: 1px solid #293346;
                             border-radius: 14px; color: #9aa8bd; }
            QFrame#metric { background: #1a2230; border: 1px solid #293346;
                            border-radius: 12px; }
            QLabel#metricLabel { color: #9aa8bd; font-size: 9px; font-weight: 700; }
            QLabel#metricValue { color: #ffffff; font-size: 18px; font-weight: 700; }
            QPushButton { background: #3978e8; color: white; border: 0;
                          border-radius: 8px; padding: 11px 16px; font-weight: 600; }
            QPushButton:hover { background: #4a88f5; }
            QPushButton#secondary { background: #273246; }
            QPushButton#secondary:hover { background: #34425a; }
            QTabWidget::pane { border: 1px solid #293346; border-radius: 10px; }
            QTabBar::tab { background: #1a2230; color: #aebbd0; padding: 10px 22px;
                           border-top-left-radius: 7px; border-top-right-radius: 7px; }
            QTabBar::tab:selected { background: #3978e8; color: white; }
            QTableWidget { background: #151d29; alternate-background-color: #1a2230;
                           color: #eef2f8; gridline-color: #293346;
                           border: 1px solid #293346; border-radius: 8px; }
            QHeaderView::section { background: #202b3b; color: #eef2f8;
                                   padding: 9px; border: 0; font-weight: 700; }
        """)
        self.refresh_history()

    def _metric_card(self, label, value):
        card = QFrame()
        card.setObjectName("metric")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 9, 12, 9)
        label_widget = QLabel(label)
        label_widget.setObjectName("metricLabel")
        value_widget = QLabel(value)
        value_widget.setObjectName("metricValue")
        value_widget.setWordWrap(True)
        layout.addWidget(label_widget)
        layout.addWidget(value_widget)
        return card, value_widget

    @staticmethod
    def _format_time(seconds):
        seconds = max(0, int(seconds))
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def _refresh_daily_summary(self):
        summary = self.database.get_daily_summary()
        self.daily_value.setText(self._format_time(summary["work_seconds"]))
        self.count_value.setText(str(summary["sessions"]))
    def refresh_history(self):
        rows = self.database.get_history()
        self.history_table.setRowCount(len(rows))
        for row_index, record in enumerate(rows):
            try:
                display_date = datetime.strptime(record["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
            except ValueError:
                display_date = record["date"]
            values = [
                display_date,
                self._format_time(record["work_seconds"]),
                str(record["sessions"]),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column > 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.history_table.setItem(row_index, column, item)
        self.history_empty_label.setVisible(not rows)
        self.history_table.setVisible(bool(rows))

    def start_all(self):
        """Start the webcam and activity timer with one button."""
        if self.webcam is None:
            self.start_camera()
        if self.webcam is not None and not self.activity.running:
            self.start_session()

    def stop_all(self):
        """Save the current session, reset its timer, and release the webcam."""
        self.stop_session()
        self._release_camera()
        self.preview.setPixmap(QPixmap())
        self.preview.setText("FocusAI stopped")
        self.camera_status.setText("● Camera stopped")
        self.gaze_value.setText("Not tracked")
        self.phone_value.setText("Unavailable")
        if not self.activity.running:
            self.current_value.setText("Stopped")

    def start_camera(self):
        if self.webcam is not None:
            return
        try:
            self.webcam = Webcam()
            self.detector = FaceDetector()
            self.phone_detector = PhoneDetector(enabled=True)
            self.camera_status.setText("● Camera active")
            self.preview.setText("")
            self.phone_value.setText(
                "Ready (YOLO)" if self.phone_detector.available else "Optional YOLO not installed"
            )
        except Exception as exc:
            self._release_camera()
            QMessageBox.critical(self, "Camera / model error", str(exc))

    def stop_camera(self):
        self.stop_session()
        self._release_camera()
        self.preview.setPixmap(QPixmap())
        self.preview.setText("Camera stopped")
        self.camera_status.setText("● Camera stopped")
        self.current_value.setText("Unknown")
        self.gaze_value.setText("Not tracked")
        self.phone_value.setText("Unavailable")

    def _release_camera(self):
        if self.detector:
            self.detector.close()
            self.detector = None
        if self.phone_detector:
            self.phone_detector.close()
            self.phone_detector = None
        if self.webcam:
            self.webcam.release()
            self.webcam = None

    def start_session(self):
        if self.webcam is None:
            QMessageBox.information(
                self, "Start camera first",
                "Start the camera before starting activity tracking."
            )
            return
        if self.activity.running:
            return
        self.activity.start()
        self.session_started_at = datetime.now().astimezone()
        self.session_value.setText("00:00:00")
        for value_widget in self.activity_rows.values():
            value_widget.setText("00:00:00")
        self.current_value.setText("Tracking...")

    def stop_session(self):
        # Save once, then reset the current-session timer to zero.
        if not self.activity.running:
            return
        snapshot = self.activity.snapshot()
        work_seconds = snapshot["totals"].get("Screen-facing estimate", 0.0)
        ended_at = datetime.now().astimezone()
        self.database.save_session(
            work_seconds, snapshot["totals"],
            started_at=self.session_started_at, ended_at=ended_at
        )
        self.session_started_at = None
        self.activity.stop()

        self.session_value.setText("00:00:00")
        self.current_value.setText("Session saved")
        for value_widget in self.activity_rows.values():
            value_widget.setText("00:00:00")
        self._refresh_daily_summary()
        self.refresh_history()

    def update_frame(self):
        if self.webcam is None or self.detector is None:
            return
        frame = self.webcam.read()
        if frame is None:
            return

        timestamp = time.monotonic_ns() // 1_000_000
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        try:
            results = self.detector.detect(rgb, timestamp)
            annotated, info = EyeTracker.analyze_and_draw(frame, results)

            if self.phone_detector and self.phone_detector.available:
                now = time.monotonic()
                if now - self.last_phone_check >= 0.7:
                    self.phone_detected, self.phone_boxes = self.phone_detector.detect(frame)
                    self.last_phone_check = now

            for x1, y1, x2, y2, score in self.phone_boxes:
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (30, 165, 255), 2)
                cv2.putText(annotated, f"Phone {score:.0%}", (x1, max(20, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 165, 255), 2)

            self.gaze_value.setText(info["direction"])
            snapshot = self.activity.update(
                face_present=info["face"],
                gaze_direction=info["direction"],
                phone_detected=self.phone_detected,
            )

            if self.activity.running:
                self.current_value.setText(snapshot["current"])
                self.session_value.setText(
                    self._format_time(snapshot["total_seconds"])
                )
                for key, value_widget in self.activity_rows.items():
                    value_widget.setText(
                        self._format_time(snapshot["totals"].get(key, 0))
                    )

            h, w, channels = annotated.shape
            qimage = QImage(annotated.data, w, h, channels * w, QImage.Format_BGR888)
            pixmap = QPixmap.fromImage(qimage).scaled(
                self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.preview.setPixmap(pixmap)
        except Exception as exc:
            self.camera_status.setText("● Tracking error")
            self.preview.setText(str(exc))

    def closeEvent(self, event):
        self.timer.stop()
        self.stop_all()
        event.accept()
