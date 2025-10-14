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

class WorkerThread(QThread):
    """工作线程, 用于在UI中启动执行耗时任务"""
    finished = pyqtSignal()
    progress = pyqtSignal(int)  # 进度信号
    result = pyqtSignal(object)  # 结果信号
    
    def __init__(self, heavy_function, *args, **kwargs):
        super().__init__()
        self.heavy_function = heavy_function
        self.args = args
        self.kwargs = kwargs
    
    def run(self):
        """在线程中执行耗时函数"""
        try:
            result = self.heavy_function(*self.args, **self.kwargs)
            self.result.emit(result)
        except Exception as e:
            print(f"Error in worker thread: {e}")
        finally:
            self.finished.emit()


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

from wins.filetree_widget import FileTreeWidget
from wins.tool_manager import ToolManager
from wins.control_panel import ControlPanel
from wins.recentfiles_list import RecentFilesList

class MainWindow(QMainWindow):
    """LCAM主窗口"""
    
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
        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self.control_panel, "显示与控制")
        self.tool_manager = ToolManager(self)
        self.tab_widget.addTab(self.tool_manager, "刀具与路径")
        splitter.addWidget(self.tab_widget)

        self.tool_manager.start_toolpath_generation.connect(self.start_calculation)
    
        self.tool_manager.start_nc_generation.connect(self.start_nc_generation)
        # 设置分割器比例
        splitter.setSizes([300, 800, 300])
        
        main_layout.addWidget(splitter)
        
        # 连接信号
        self.connect_signals()

    def start_calculation(self, tool_params, drop_cutter_params):
        """开始计算"""
        print("开始计算刀路...")
        print("刀具参数:", tool_params)
        print("刀路参数:", drop_cutter_params)
        # 创建工作线程
        self.worker = WorkerThread(self.viewer_3d.tool_path_generation, tool_params, drop_cutter_params)
        self.worker.start()
        print("计算刀路完成")

    def start_nc_generation(self, file_path):
        """开始生成NC代码"""
        print("开始生成NC代码...")
        print("保存路径:", file_path)
        # 创建工作线程
        self.worker = WorkerThread(self.viewer_3d.generate_nc_code, file_path)
        self.worker.start()
        print("NC代码生成完成")
    
    def create_left_panel(self):
        """创建左侧面板"""
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 创建标签页
        self.left_tab_widget = QTabWidget()
        
        # 文件树标签页
        self.file_tree = FileTreeWidget()
        self.left_tab_widget.addTab(self.file_tree, "文件树")
        
        # 最近文件标签页
        self.recent_files_list = RecentFilesList()
        self.left_tab_widget.addTab(self.recent_files_list, "最近文件")
        
        left_layout.addWidget(self.left_tab_widget)

        from wins.cam_manager import CAMManager
        self.cam_manager = CAMManager()
        self.left_tab_widget.addTab(self.cam_manager, "工艺管理")
        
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
