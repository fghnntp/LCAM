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

