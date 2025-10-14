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

class ToolManager(QWidget):
    """工具管理面板"""
    start_toolpath_generation = pyqtSignal(dict, dict)
    start_nc_generation = pyqtSignal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)

        # 标题
        label = QLabel("工具管理面板")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        
        # 创建刀具参数组
        tool_group = QGroupBox("刀具参数")
        tool_layout = QFormLayout(tool_group)
        
        # 刀具类型下拉选择
        self.tool_type_combo = QComboBox()
        self.tool_type_combo.addItems([
            "CylCutter 平底刀", 
            "BallCutter 球头刀", 
            "BullCutter 圆鼻刀", 
            "ConeCutter 锥度刀", 
        ])
        tool_layout.addRow("刀具类型:", self.tool_type_combo)
        
        # 刀具半径输入
        self.tool_radius_edit = QLineEdit()
        self.tool_radius_edit.setPlaceholderText("单位: mm")
        self.tool_radius_edit.setValidator(QDoubleValidator(0.1, 100.0, 2))
        tool_layout.addRow("刀具半径:", self.tool_radius_edit)
        
        # 刀具长度输入
        self.tool_length_edit = QLineEdit()
        self.tool_length_edit.setPlaceholderText("单位: mm")
        self.tool_length_edit.setValidator(QDoubleValidator(1.0, 500.0, 2))
        tool_layout.addRow("刀具长度:", self.tool_length_edit)
        
        layout.addWidget(tool_group)
        
        # 添加确认按钮
        from PyQt5.QtWidgets import QPushButton
        self.confirm_btn = QPushButton("确认刀具参数")
        layout.addWidget(self.confirm_btn)

        label_tool_path = QPushButton("刀路参数")
        layout.addWidget(label_tool_path)

        drop_cutter_layout = QHBoxLayout(self)
        self.drop_cutter_minx_edit = QLineEdit(self)
        self.drop_cutter_minx_edit.setPlaceholderText("minx (mm)")
        self.drop_cutter_minx_edit.setValidator(QDoubleValidator(-10000.0, 10000.0, 2))
        self.drop_cutter_miny_edit = QLineEdit(self)
        self.drop_cutter_miny_edit.setPlaceholderText("miny (mm)")
        self.drop_cutter_miny_edit.setValidator(QDoubleValidator(-10000.0, 10000.0, 2))
        self.drop_cutter_maxx_edit = QLineEdit(self)
        self.drop_cutter_maxx_edit.setPlaceholderText("maxx (mm)")
        self.drop_cutter_maxx_edit.setValidator(QDoubleValidator(-10000.0, 10000.0, 2))
        self.drop_cutter_maxy_edit = QLineEdit(self)
        self.drop_cutter_maxy_edit.setPlaceholderText("maxy (mm)")
        self.drop_cutter_maxy_edit.setValidator(QDoubleValidator(-10000.0, 10000.0, 2))
        self.drop_cutter_z_edit = QLineEdit(self)
        self.drop_cutter_z_edit.setPlaceholderText("z (mm)")
        self.drop_cutter_z_edit.setValidator(QDoubleValidator(-10000.0, 10000.0, 2))
        drop_cutter_layout.addWidget(self.drop_cutter_minx_edit)
        drop_cutter_layout.addWidget(self.drop_cutter_miny_edit)
        drop_cutter_layout.addWidget(self.drop_cutter_maxx_edit)
        drop_cutter_layout.addWidget(self.drop_cutter_maxy_edit)
        drop_cutter_layout.addWidget(self.drop_cutter_z_edit)
        layout.addLayout(drop_cutter_layout)

        self.generate_path_btn = QPushButton("生成刀路")
        layout.addWidget(self.generate_path_btn)
        self.generate_path_btn.clicked.connect(self.on_generate_toolpath)

        self.generate_nc_btn = QPushButton("生成NC代码")
        layout.addWidget(self.generate_nc_btn)
        self.generate_nc_btn.clicked.connect(self.on_generate_nc)

        layout.addStretch()
        
        # 连接信号
        self.connect_signals()
    
    def connect_signals(self):
        """连接信号槽"""
        self.confirm_btn.clicked.connect(self.on_confirm_parameters)
        self.tool_type_combo.currentTextChanged.connect(self.on_tool_type_changed)
    
    def on_confirm_parameters(self):
        """确认刀具参数"""
        tool_type = self.tool_type_combo.currentText()
        tool_radius = self.tool_radius_edit.text()
        tool_length = self.tool_length_edit.text()
        
        # 验证输入
        if not tool_radius or not tool_length:
            self.show_message("错误", "请填写完整的刀具参数")
            return
        
        try:
            radius = float(tool_radius)
            length = float(tool_length)
            
            # 显示确认信息
            message = f"刀具类型: {tool_type}\n刀具半径: {radius}mm\n刀具长度: {length}mm"
            self.show_message("刀具参数已确认", message)
            
        except ValueError:
            self.show_message("错误", "请输入有效的数值")
    
    def on_tool_type_changed(self, tool_type):
        """刀具类型改变时的处理"""
        print(f"选择的刀具类型: {tool_type}")
        # 可以根据不同的刀具类型设置不同的默认值或验证规则
        if tool_type == "球头刀":
            self.tool_radius_edit.setPlaceholderText("球头半径 (mm)")
        elif tool_type == "钻头":
            self.tool_radius_edit.setPlaceholderText("钻头直径 (mm)")
        else:
            self.tool_radius_edit.setPlaceholderText("刀具半径 (mm)")
    
    def show_message(self, title, message):
        """显示消息对话框"""
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(self, title, message)
    
    def get_tool_parameters(self):
        """获取刀具参数"""
        return {
            'type': self.tool_type_combo.currentText(),
            'radius': float(self.tool_radius_edit.text()) if self.tool_radius_edit.text() else 0.0,
            'length': float(self.tool_length_edit.text()) if self.tool_length_edit.text() else 0.0
        }
    
    def set_tool_parameters(self, tool_type=None, radius=None, length=None):
        """设置刀具参数"""
        if tool_type:
            index = self.tool_type_combo.findText(tool_type)
            if index >= 0:
                self.tool_type_combo.setCurrentIndex(index)
        
        if radius is not None:
            self.tool_radius_edit.setText(str(radius))
        
        if length is not None:
            self.tool_length_edit.setText(str(length))
    
    def on_generate_toolpath(self):
        """生成刀路"""
        tool_params = self.get_tool_parameters()
        
        try:
            drop_cutter_params = {
                'minx': float(self.drop_cutter_minx_edit.text()),
                'miny': float(self.drop_cutter_miny_edit.text()),
                'maxx': float(self.drop_cutter_maxx_edit.text()),
                'maxy': float(self.drop_cutter_maxy_edit.text()),
                'z': float(self.drop_cutter_z_edit.text())
            }
        except ValueError:
            self.show_message("错误", "请填写完整且有效的刀路参数")
            return
        
        # 发出信号，传递参数
        self.start_toolpath_generation.emit(tool_params, drop_cutter_params)
        self.show_message("信息", "已开始生成刀路，请稍候...")
    
    def on_generate_nc(self):
        """生成NC代码"""
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(self, "保存NC代码", "", "NC Files (*.nc);;All Files (*)", options=options)
        if file_path:
            self.start_nc_generation.emit(file_path)
            self.show_message("信息", f"已开始生成NC代码，保存到: {file_path}")