import os
import math
import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QSplitter, QTreeWidget, QTreeWidgetItem,
                             QListWidget, QListWidgetItem, QTabWidget, QPushButton,
                             QToolBar, QAction, QFileDialog, QMessageBox, QLabel,
                             QStatusBar, QDockWidget, QMenu, QMenuBar, QSlider,
                             QFrame, QColorDialog, QCheckBox, QGroupBox, QFormLayout,
                             QComboBox, QLineEdit)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QPalette, QColor
from vtk_viewer.stl_viewer import STLViewer3D
from PyQt5.QtGui import QDoubleValidator

from PyQt5.QtCore import QThread, pyqtSignal


class ControlPanel(QWidget):
    """控制面板"""
    
    background_color_changed = pyqtSignal(QColor)
    model_color_changed = pyqtSignal(QColor)
    wireframe_changed = pyqtSignal(bool)
    transparency_changed = pyqtSignal(int)

    def __init__(self, STLViewer3D, parent=None):
        super().__init__(parent)
        self.stl_viewer = STLViewer3D
        self.setup_ui()
    
    def rst_ui(self):
        """重置UI"""
        self.wireframe_check.setChecked(False)
        self.outline_check.setChecked(False)
        self.transparency_slider.setValue(100)
        self.bg_color_btn.setStyleSheet("background-color: #1a1a2e;")
        self.model_color_btn.setStyleSheet("background-color: #ccccff;")
        self.axes_check_corner.setChecked(True)
        self.axes_check_center.setChecked(True)

    def setup_ui(self):
        """设置UI"""

        layout = QVBoxLayout(self)
        
        # 显示控制组
        display_group = QGroupBox("显示控制")
        display_layout = QVBoxLayout(display_group)
        
        self.outer_layout = QHBoxLayout()
        # 线框模式
        self.wireframe_check = QCheckBox("线框模式")
        self.wireframe_check.toggled.connect(self.wireframe_changed)
        self.outline_check = QCheckBox("显示轮廓")
        self.outline_check.toggled.connect(lambda checked: self.stl_viewer.create_outline() if checked else self.stl_viewer.remove_outline())
        self.outline_check.setChecked(False)

        self.outer_layout.addWidget(self.wireframe_check)
        self.outer_layout.addWidget(self.outline_check)
        display_layout.addLayout(self.outer_layout)

        # 透明度控制
        transparency_layout = QHBoxLayout()
        transparency_layout.addWidget(QLabel("透明度:"))
        self.transparency_slider = QSlider(Qt.Horizontal)
        self.transparency_slider.setRange(0, 100)
        self.transparency_slider.setValue(100)
        self.transparency_slider.valueChanged.connect(self.transparency_changed)
        transparency_layout.addWidget(self.transparency_slider)
        display_layout.addLayout(transparency_layout)

        # 轴显示
        self.axes_check_layout = QHBoxLayout()
        self.axes_check_corner = QCheckBox("显示坐标轴")
        self.axes_check_center = QCheckBox("显示中心轴")
        self.axes_check_corner.setChecked(True)
        self.axes_check_center.setChecked(True)
        self.axes_check_layout.addWidget(self.axes_check_corner)
        self.axes_check_layout.addWidget(self.axes_check_center)
        self.axes_check_corner.toggled.connect(lambda checked:
                                                self.stl_viewer.show_axes_widget() if checked else
                                                self.stl_viewer.hide_axes_widget())
        self.axes_check_center.toggled.connect(lambda checked:
                                                self.stl_viewer.show_center_axes_widget() if checked else
                                                self.stl_viewer.hide_center_axes_widget())
        display_layout.addLayout(self.axes_check_layout)
        
        # XY YZ XZ视图按钮
        self.view_buttons_layout = QHBoxLayout()
        self.ios_view_btn = QPushButton("ISO 视图")
        self.xy_view_btn = QPushButton("XY 视图")
        self.yz_view_btn = QPushButton("YZ 视图")
        self.xz_view_btn = QPushButton("XZ 视图")
        self.view_buttons_layout.addWidget(self.ios_view_btn)
        self.view_buttons_layout.addWidget(self.xy_view_btn)
        self.view_buttons_layout.addWidget(self.yz_view_btn)
        self.view_buttons_layout.addWidget(self.xz_view_btn)
        display_layout.addLayout(self.view_buttons_layout)
        # 添加分隔线
        view_separator = QFrame()
        view_separator.setFrameShape(QFrame.HLine)  # 水平线
        view_separator.setFrameShadow(QFrame.Sunken)
        view_separator.setLineWidth(1)
        view_separator.setMidLineWidth(0)
        display_layout.addWidget(view_separator)

        self.ios_view_btn.clicked.connect(self.stl_viewer.set_view_isometric)
        self.xy_view_btn.clicked.connect(self.stl_viewer.set_view_xy)
        self.yz_view_btn.clicked.connect(self.stl_viewer.set_view_yz)
        self.xz_view_btn.clicked.connect(self.stl_viewer.set_view_xz)

        # 平滑模型按钮 简化模型按钮 填充孔洞按钮 清理模型按钮
        self.processing_layout = QHBoxLayout()

        self.smooth_btn = QPushButton("平滑模型")
        self.simplify_btn = QPushButton("简化模型")
        self.fill_holes_btn = QPushButton("填充孔洞")
        self.clean_btn = QPushButton("清理模型")

        self.processing_layout.addWidget(self.smooth_btn)
        self.processing_layout.addWidget(self.simplify_btn)
        self.processing_layout.addWidget(self.fill_holes_btn)
        self.processing_layout.addWidget(self.clean_btn)

        display_layout.addLayout(self.processing_layout)

        self.smooth_btn.clicked.connect(self.smooth_model)
        self.simplify_btn.clicked.connect(self.decimate_model)
        self.fill_holes_btn.clicked.connect(self.fill_holes)
        self.clean_btn.clicked.connect(self.clean_model)

        layout.addWidget(display_group)



        # 颜色控制组
        color_group = QGroupBox("颜色控制")
        color_layout = QVBoxLayout(color_group)
        
        # 背景颜色
        bg_color_layout = QHBoxLayout()
        bg_color_layout.addWidget(QLabel("背景颜色:"))
        self.bg_color_btn = QPushButton()
        self.bg_color_btn.setFixedSize(50, 25)
        self.bg_color_btn.setStyleSheet("background-color: #1a1a2e;")
        self.bg_color_btn.clicked.connect(self.change_background_color)
        bg_color_layout.addWidget(self.bg_color_btn)
        bg_color_layout.addStretch()
        color_layout.addLayout(bg_color_layout)
        
        # 模型颜色
        model_color_layout = QHBoxLayout()
        model_color_layout.addWidget(QLabel("模型颜色:"))
        self.model_color_btn = QPushButton()
        self.model_color_btn.setFixedSize(50, 25)
        self.model_color_btn.setStyleSheet("background-color: #ccccff;")
        self.model_color_btn.clicked.connect(self.change_model_color)
        model_color_layout.addWidget(self.model_color_btn)
        model_color_layout.addStretch()
        color_layout.addLayout(model_color_layout)
        
        layout.addWidget(color_group)
        
        # 信息显示组
        info_group = QGroupBox("模型信息")
        info_layout = QVBoxLayout(info_group)
        self.info_label = QLabel("未加载模型")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("background-color: #1e1e1e; padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.info_label)
        
        layout.addWidget(info_group)
        
        layout.addStretch()

    def smooth_model(self):
        """平滑模型"""
        self.stl_viewer.smooth_model()
        self.rst_ui()

    def decimate_model(self):
        """简化模型"""
        self.stl_viewer.decimate_model()
        self.rst_ui()

    def fill_holes(self):
        """填充孔洞"""
        self.stl_viewer.fill_holes()
        self.rst_ui()
    
    def clean_model(self):
        """清理模型"""
        self.stl_viewer.clean_model()
        self.rst_ui()
    
    def change_background_color(self):
        """改变背景颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            self.bg_color_btn.setStyleSheet(f"background-color: {color.name()};")
            self.background_color_changed.emit(color)
    
    def change_model_color(self):
        """改变模型颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            self.model_color_btn.setStyleSheet(f"background-color: {color.name()};")
            self.model_color_changed.emit(color)
    
    def update_model_info(self, info_text):
        """更新模型信息"""
        self.info_label.setText(info_text)