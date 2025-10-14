import os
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