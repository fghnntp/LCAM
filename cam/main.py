# %%
import sys
import os

import math
import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QSplitter, QTreeWidget, QTreeWidgetItem,
                             QListWidget, QListWidgetItem, QTabWidget, QPushButton,
                             QToolBar, QAction, QFileDialog, QMessageBox, QLabel,
                             QStatusBar, QDockWidget, QMenu, QMenuBar, QSlider,
                             QFrame, QColorDialog, QCheckBox, QGroupBox)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QPalette, QColor
from stl_viewer import STLViewer3D

import platform

def get_platform_info():
    """获取详细的平台信息"""
    system = platform.system().lower()
    release = platform.release()
    version = platform.version()
    machine = platform.machine()
    
    print(f"操作系统: {system}")
    print(f"版本: {release}")
    print(f"详细版本: {version}")
    print(f"架构: {machine}")
    
    return system

def check_platform():
    """检查当前平台"""
    system = platform.system().lower()
    
    if system == "windows":
        print("运行在 Windows 系统上")
        return "windows"
    elif system == "darwin":
        print("运行在 macOS 系统上")
        return "macos"
    elif system == "linux":
        print("运行在 Linux 系统上")
        return "linux"
    else:
        print(f"运行在其他系统上: {system}")
        return system



# 功能函数
def format_file_size_advanced(size_bytes, precision=2, use_si_units=False):
    """
    高级文件大小格式化
    
    Args:
        size_bytes: 文件大小（字节）
        precision: 小数位数
        use_si_units: 是否使用SI单位（1000进制）
    """
    if size_bytes == 0:
        return f"0 {'B' if use_si_units else 'B'}"
    
    # 选择单位制
    base = 1000 if use_si_units else 1024
    units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB']
    
    # 计算单位索引
    if use_si_units:
        # SI 单位 (1000进制)
        index = min(int(math.log(size_bytes, base)), len(units) - 1)
    else:
        # 二进制单位 (1024进制)
        index = min(int(math.log(size_bytes) / math.log(base)), len(units) - 1)
    
    # 计算大小
    size = size_bytes / (base ** index)
    
    # 格式化输出
    if index == 0:  # 字节，不需要小数
        return f"{int(size)} {units[index]}"
    else:
        return f"{size:.{precision}f} {units[index]}"

def get_file_size_detailed(file_path, precision=2, use_si_units=False):
    """获取文件大小并格式化"""
    if not os.path.exists(file_path):
        return "文件不存在"
    
    try:
        size_bytes = os.path.getsize(file_path)
        return format_file_size_advanced(size_bytes, precision, use_si_units)
    except OSError as e:
        return f"获取文件大小失败: {e}"

def format_file_time(file_path):
    """格式化文件时间"""
    if not os.path.exists(file_path):
        return "文件不存在"
    
    try:
        # 获取文件创建时间戳
        timestamp = os.path.getctime(file_path)
        
        # 将时间戳转换为datetime对象
        dt_object = datetime.datetime.fromtimestamp(timestamp)
        
        # 格式化为字符串
        formatted_time = dt_object.strftime("%Y-%m-%d %H:%M:%S")
        return formatted_time
        
    except OSError as e:
        return f"获取文件时间失败: {e}"
# 功能函数

# UI组件
class FileTreeWidget(QTreeWidget):
    """文件树组件"""
    
    file_selected = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        self.setHeaderLabels(["STL 文件管理器"])
        self.setColumnCount(1)
        
        # 设置样式
        self.setStyleSheet("""
            QTreeWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #555555;
            }
            QTreeWidget::item:hover {
                background-color: #3a3a3a;
            }
            QTreeWidget::item:selected {
                background-color: #0078d4;
            }
        """)
        
        self.itemClicked.connect(self.on_item_clicked)
    
    def add_stl_files(self, file_paths):
        """添加STL文件到树形视图"""
        self.clear()
        
        # 按目录分组
        files_by_dir = {}
        for file_path in file_paths:
            dir_path = os.path.dirname(file_path)
            file_name = os.path.basename(file_path)
            
            if dir_path not in files_by_dir:
                files_by_dir[dir_path] = []
            files_by_dir[dir_path].append(file_name)
        
        # 创建树形结构
        for dir_path, files in files_by_dir.items():
            dir_item = QTreeWidgetItem(self)
            dir_item.setText(0, os.path.basename(dir_path) if dir_path else "根目录")
            dir_item.setData(0, Qt.UserRole, dir_path)
            
            for file_name in sorted(files):
                file_item = QTreeWidgetItem(dir_item)
                file_item.setText(0, file_name)
                file_item.setData(0, Qt.UserRole, os.path.join(dir_path, file_name))
                file_item.setIcon(0, QIcon("📄"))  # 可以使用实际图标
            
            dir_item.setExpanded(True)
    
    def on_item_clicked(self, item, column):
        """处理项目点击"""
        file_path = item.data(0, Qt.UserRole)
        if file_path and os.path.isfile(file_path) and file_path.lower().endswith('.stl'):
            self.file_selected.emit(file_path)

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

class RecentFilesList(QListWidget):
    """最近文件列表"""
    
    file_selected = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        self.setStyleSheet("""
            QListWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #555555;
            }
            QListWidget::item:hover {
                background-color: #3a3a3a;
            }
            QListWidget::item:selected {
                background-color: #0078d4;
            }
        """)
        
        self.itemClicked.connect(self.on_item_clicked)
    
    def add_recent_file(self, file_path):
        """添加最近文件"""
        # 移除重复项
        for i in range(self.count()):
            if self.item(i).data(Qt.UserRole) == file_path:
                self.takeItem(i)
                break
        
        # 添加到顶部
        item = QListWidgetItem(os.path.basename(file_path))
        item.setData(Qt.UserRole, file_path)
        item.setToolTip(file_path)
        self.insertItem(0, item)
        
        # 限制数量
        if self.count() > 10:
            self.takeItem(10)
    
    def on_item_clicked(self, item):
        """处理项目点击"""
        file_path = item.data(Qt.UserRole)
        if os.path.exists(file_path):
            self.file_selected.emit(file_path)
        else:
            QMessageBox.warning(self, "错误", "文件不存在")
            self.takeItem(self.row(item))

class STLManagerMainWindow(QMainWindow):
    """STL 文件管理器主窗口"""
    
    def __init__(self):
        super().__init__()
        self.recent_files = []
        self.current_file = None
        
        self.setup_ui()
        self.setup_menu()
        self.setup_toolbar()
        self.setup_statusbar()
        self.load_settings()
    
    def setup_ui(self):
        """设置主界面"""
        self.setWindowTitle("STL 文件管理器")
        
        # 设置深色主题
        self.set_dark_theme()
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧面板 - 文件管理
        left_panel = self.create_left_panel()
        splitter.addWidget(left_panel)
        
        # 中间面板 - 3D 查看器
        self.viewer_3d = STLViewer3D()
        splitter.addWidget(self.viewer_3d)
        
        # 右侧面板 - 控制面板
        self.control_panel = ControlPanel(self.viewer_3d)
        splitter.addWidget(self.control_panel)
        
        # 设置分割器比例
        splitter.setSizes([300, 800, 300])
        
        main_layout.addWidget(splitter)
        
        # 连接信号
        self.connect_signals()
    
    def create_left_panel(self):
        """创建左侧面板"""
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 创建标签页
        tab_widget = QTabWidget()
        
        # 文件树标签页
        self.file_tree = FileTreeWidget()
        tab_widget.addTab(self.file_tree, "文件树")
        
        # 最近文件标签页
        self.recent_files_list = RecentFilesList()
        tab_widget.addTab(self.recent_files_list, "最近文件")
        
        left_layout.addWidget(tab_widget)
        
        return left_widget
    
    def setup_menu(self):
        """设置菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        open_action = QAction("打开STL文件", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_stl_file)
        file_menu.addAction(open_action)
        
        open_folder_action = QAction("打开文件夹", self)
        open_folder_action.setShortcut("Ctrl+Shift+O")
        open_folder_action.triggered.connect(self.open_folder)
        file_menu.addAction(open_folder_action)
        
        file_menu.addSeparator()
        
        clear_action = QAction("清除场景", self)
        clear_action.triggered.connect(self.clear_scene)
        file_menu.addAction(clear_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        reset_camera_action = QAction("重置视角", self)
        reset_camera_action.setShortcut("R")
        reset_camera_action.triggered.connect(self.reset_camera)
        view_menu.addAction(reset_camera_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def setup_toolbar(self):
        """设置工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setIconSize(QSize(24, 24))
        self.addToolBar(toolbar)
        
        # 打开文件按钮
        open_btn = QPushButton("打开文件")
        open_btn.clicked.connect(self.open_stl_file)
        toolbar.addWidget(open_btn)
        
        # 打开文件夹按钮
        open_folder_btn = QPushButton("打开文件夹")
        open_folder_btn.clicked.connect(self.open_folder)
        toolbar.addWidget(open_folder_btn)
        
        toolbar.addSeparator()
        
        # 清除场景按钮
        clear_btn = QPushButton("清除场景")
        clear_btn.clicked.connect(self.clear_scene)
        toolbar.addWidget(clear_btn)
        
        # 重置视角按钮
        reset_btn = QPushButton("重置视角")
        reset_btn.clicked.connect(self.reset_camera)
        toolbar.addWidget(reset_btn)
    
    def setup_statusbar(self):
        """设置状态栏"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
    
    def connect_signals(self):
        """连接信号"""
        # 文件选择信号
        self.file_tree.file_selected.connect(self.load_file)
        self.recent_files_list.file_selected.connect(self.load_file)
        
        # 控制面板信号
        self.control_panel.background_color_changed.connect(self.viewer_3d.set_background_color)
        self.control_panel.model_color_changed.connect(self.viewer_3d.set_model_color)
        self.control_panel.wireframe_changed.connect(self.viewer_3d.set_wireframe_mode)
        self.control_panel.transparency_changed.connect(self.viewer_3d.set_transparency)
    
    def set_dark_theme(self):
        """设置深色主题"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QMenuBar {
                background-color: #3c3c3c;
                color: #ffffff;
            }
            QMenuBar::item:selected {
                background-color: #0078d4;
            }
            QMenu {
                background-color: #3c3c3c;
                color: #ffffff;
            }
            QMenu::item:selected {
                background-color: #0078d4;
            }
            QToolBar {
                background-color: #3c3c3c;
                border: none;
                spacing: 3px;
            }
            QPushButton {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #555555;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #505050;
            }
            QPushButton:pressed {
                background-color: #0078d4;
            }
            QGroupBox {
                color: #ffffff;
                border: 1px solid #555555;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QSlider::groove:horizontal {
                border: 1px solid #555555;
                height: 4px;
                background: #404040;
                margin: 2px 0;
            }
            QSlider::handle:horizontal {
                background: #0078d4;
                border: 1px solid #0078d4;
                width: 12px;
                margin: -6px 0;
                border-radius: 6px;
            }
            QCheckBox {
                color: #ffffff;
            }
            QCheckBox::indicator {
                width: 15px;
                height: 15px;
            }
            QCheckBox::indicator:unchecked {
                border: 1px solid #555555;
                background: #404040;
            }
            QCheckBox::indicator:checked {
                border: 1px solid #0078d4;
                background: #0078d4;
            }
            QTabWidget::pane {
                border: 1px solid #555555;
                background-color: #2b2b2b;
            }
            QTabBar::tab {
                background-color: #404040;
                color: #ffffff;
                padding: 8px 16px;
                border: 1px solid #555555;
            }
            QTabBar::tab:selected {
                background-color: #0078d4;
            }
        """)
    
    def open_stl_file(self):
        """打开STL文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "选择STL文件", 
            "", 
            "STL Files (*.stl);;All Files (*)"
        )
        
        if file_path:
            self.load_file(file_path)
    
    def open_folder(self):
        """打开文件夹并扫描STL文件"""
        folder_path = QFileDialog.getExistingDirectory(
            self, 
            "选择包含STL文件的文件夹"
        )
        
        if folder_path:
            self.scan_folder_for_stl(folder_path)
    
    def scan_folder_for_stl(self, folder_path):
        """扫描文件夹中的STL文件"""
        stl_files = []
        
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith('.stl'):
                    stl_files.append(os.path.join(root, file))
        
        if stl_files:
            self.file_tree.add_stl_files(stl_files)
            self.status_bar.showMessage(f"找到 {len(stl_files)} 个STL文件")
        else:
            QMessageBox.information(self, "信息", "在选定文件夹中未找到STL文件")
    
    def load_file(self, file_path):
        """加载STL文件"""
        if self.viewer_3d.load_stl_file(file_path):
            if self.control_panel.axes_check_corner.isChecked():
                self.viewer_3d.show_axes_widget()
            else:
                self.viewer_3d.hide_axes_widget()
            if self.control_panel.axes_check_center.isChecked():
                self.viewer_3d.show_center_axes_widget()
            else:
                self.viewer_3d.hide_center_axes_widget()

            self.control_panel.wireframe_check.setChecked(False)
            self.control_panel.transparency_slider.setValue(100)
            
            self.current_file = file_path
            self.add_to_recent_files(file_path)
            self.update_file_info(file_path)
            self.status_bar.showMessage(f"已加载: {os.path.basename(file_path)}")
    
    def add_to_recent_files(self, file_path):
        """添加到最近文件列表"""
        self.recent_files_list.add_recent_file(file_path)
    
    def update_file_info(self, file_path):
        """更新文件信息"""
        try:
            info_text = f"""文件: {os.path.basename(file_path)}
路径: {file_path}
大小: {get_file_size_detailed(file_path, precision=2)}
修改时间: {format_file_time(file_path)}\n"""
            info_text += self.viewer_3d.get_model_statistics()
            
            self.control_panel.update_model_info(info_text)
            
        except Exception as e:
            self.control_panel.update_model_info(f"无法获取文件信息: {str(e)}")
    
    def clear_scene(self):
        """清除场景"""
        self.viewer_3d.clear_scene()
        self.current_file = None
        self.control_panel.update_model_info("未加载模型")
        self.status_bar.showMessage("场景已清除")
    
    def reset_camera(self):
        """重置相机视角"""
        self.viewer_3d.renderer.ResetCamera()
        self.viewer_3d.render_window.Render()
        self.status_bar.showMessage("视角已重置")
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于 STL 管理器", 
                         "STL 文件管理器\n\n"
                         "基于 PyQt5 和 VTK 开发的 STL 文件查看和管理工具\n\n"
                         "功能特性:\n"
                         "• 3D STL 文件查看\n"
                         "• 文件树管理\n"
                         "• 最近文件列表\n"
                         "• 可视化控制\n"
                         "• 深色主题界面\n\n"
                         "作者: liuly\n"
                         "版本: 1.0\n")
    
    def load_settings(self):
        """加载设置"""
        # 这里可以添加设置加载逻辑
        pass
    
    def closeEvent(self, event):
        """关闭事件"""
        # 保存设置等清理工作
        event.accept()
# UI组件

def main():
    """主函数"""

    system = get_platform_info()
    if system == "linux":
        os.environ['QT_QPA_PLATFORM'] = 'xcb'
    
    app = QApplication(sys.argv)
    
    # 设置应用程序属性
    app.setApplicationName("STL Manager")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("STL Tools")
    
    # 创建并显示主窗口
    window = STLManagerMainWindow()
    primary_screen = app.primaryScreen()
    screen_rect = primary_screen.availableGeometry()
    window.setGeometry(int(screen_rect.x() + screen_rect.width()*0.05),
                       int(screen_rect.y() + screen_rect.height()*0.05),
                       int(screen_rect.width()*0.9),
                       int(screen_rect.height()*0.9))
    
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
# %%
