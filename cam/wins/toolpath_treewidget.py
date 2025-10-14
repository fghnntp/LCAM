from PyQt5.QtWidgets import (QTreeWidget, QTreeWidgetItem, QMenu, QAction, 
                             QHeaderView, QMessageBox, QInputDialog, QLineEdit)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QFont

class ToolpathTreeWidget(QTreeWidget):
    """刀具路径树形导航控件"""
    
    # 自定义信号
    item_selected = pyqtSignal(dict)  # 选中项改变
    item_double_clicked = pyqtSignal(dict)  # 双击项
    context_menu_requested = pyqtSignal(str, dict)  # 右键菜单请求
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_signals()
        self.create_context_menu()
        
        # 模拟数据
        self.load_sample_data()
    
    def setup_ui(self):
        """设置UI"""
        self.setHeaderLabels(["刀具路径", "状态", "时间", "刀具"])
        self.setColumnCount(4)
        
        # 设置列宽
        header = self.header()
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # 名称列自适应
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # 状态列适应内容
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # 时间列适应内容
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # 刀具列适应内容
        
        # 设置样式
        self.setStyleSheet("""
            QTreeWidget {
                font-size: 10pt;
                border: 1px solid #cccccc;
                border-radius: 3px;
            }
            QTreeWidget::item {
                height: 25px;
                padding: 2px;
            }
            QTreeWidget::item:selected {
                background-color: #0078d4;
                color: white;
            }
        """)
    
    def setup_signals(self):
        """连接信号"""
        self.itemSelectionChanged.connect(self.on_selection_changed)
        self.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def create_context_menu(self):
        """创建右键菜单"""
        self.context_menu = QMenu(self)
        
        # 工序级菜单
        self.operation_menu = {
            "calculate": QAction("重新计算", self),
            "simulate": QAction("模拟刀路", self),
            "post_process": QAction("后处理", self),
            "sep1": None,  # 分隔符
            "copy": QAction("复制", self),
            "delete": QAction("删除", self),
            "sep2": None,  # 分隔符
            "export_gcode": QAction("导出G代码", self),
            "export_step": QAction("导出STEP", self)
        }
        
        # 刀具路径级菜单
        self.toolpath_menu = {
            "edit": QAction("编辑参数", self),
            "simulate": QAction("模拟", self),
            "sep1": None,
            "delete": QAction("删除", self)
        }
        
        # 连接动作
        self.operation_menu["calculate"].triggered.connect(lambda: self.handle_operation_action("calculate"))
        self.operation_menu["simulate"].triggered.connect(lambda: self.handle_operation_action("simulate"))
    
    def load_sample_data(self):
        """加载示例数据"""
        # 清空现有数据
        self.clear()
        
        # 创建工件
        workpiece = self.create_tree_item("工件_001", "completed", "02:30:00", "多刀具")
        self.addTopLevelItem(workpiece)
        
        # 创建工序
        operations = [
            ("粗加工", "completed", "01:15:00", "Φ10立铣刀"),
            ("半精加工", "completed", "00:45:00", "Φ6立铣刀"),
            ("精加工", "calculating", "00:30:00", "Φ4立铣刀")
        ]
        
        for op_name, status, time, tool in operations:
            operation_item = self.create_tree_item(op_name, status, time, tool)
            workpiece.addChild(operation_item)
            
            # 为每个工序添加刀具路径
            if op_name == "粗加工":
                toolpaths = [
                    ("平面铣削", "completed", "00:30:00", "Φ10立铣刀"),
                    ("轮廓铣削", "completed", "00:45:00", "Φ10立铣刀")
                ]
            elif op_name == "半精加工":
                toolpaths = [
                    ("等高铣削", "completed", "00:30:00", "Φ6立铣刀"),
                    ("清角加工", "completed", "00:15:00", "Φ6立铣刀")
                ]
            else:
                toolpaths = [
                    ("精铣底面", "calculating", "00:20:00", "Φ4立铣刀"),
                    ("精铣侧面", "pending", "00:10:00", "Φ4立铣刀")
                ]
            
            for tp_name, tp_status, tp_time, tp_tool in toolpaths:
                toolpath_item = self.create_tree_item(tp_name, tp_status, tp_time, tp_tool)
                operation_item.addChild(toolpath_item)
        
        # 展开所有项
        self.expandAll()
    
    def create_tree_item(self, name, status, time, tool):
        """创建树形项"""
        item = QTreeWidgetItem([name, status, time, tool])
        
        # 根据状态设置图标和颜色
        status_colors = {
            "completed": ("✓", "#28a745"),
            "calculating": ("⏳", "#ffc107"),
            "pending": ("⏸️", "#6c757d"),
            "error": ("❌", "#dc3545")
        }
        
        if status in status_colors:
            icon, color = status_colors[status]
            item.setText(1, f"{icon} {status}")
            item.setForeground(1, QtGui.QColor(color))
        
        # 设置数据
        item.setData(0, Qt.UserRole, {
            "name": name,
            "status": status,
            "time": time,
            "tool": tool,
            "type": "toolpath" if "铣" in name else "operation" if "加工" in name else "workpiece"
        })
        
        return item
    
    def on_selection_changed(self):
        """选中项改变"""
        current_item = self.currentItem()
        if current_item:
            item_data = current_item.data(0, Qt.UserRole)
            self.item_selected.emit(item_data)
    
    def on_item_double_clicked(self, item, column):
        """双击项"""
        item_data = item.data(0, Qt.UserRole)
        self.item_double_clicked.emit(item_data)
    
    def show_context_menu(self, position):
        """显示右键菜单"""
        item = self.itemAt(position)
        if not item:
            return
            
        item_data = item.data(0, Qt.UserRole)
        menu = QMenu(self)
        
        if item_data["type"] == "operation":
            menu.addAction(self.operation_menu["calculate"])
            menu.addAction(self.operation_menu["simulate"])
            menu.addSeparator()
            menu.addAction(self.operation_menu["copy"])
            menu.addAction(self.operation_menu["delete"])
            menu.addSeparator()
            menu.addAction(self.operation_menu["export_gcode"])
            menu.addAction(self.operation_menu["export_step"])
        elif item_data["type"] == "toolpath":
            menu.addAction(self.toolpath_menu["edit"])
            menu.addAction(self.toolpath_menu["simulate"])
            menu.addSeparator()
            menu.addAction(self.toolpath_menu["delete"])
        
        menu.exec_(self.viewport().mapToGlobal(position))
    
    def handle_operation_action(self, action):
        """处理工序动作"""
        current_item = self.currentItem()
        if current_item:
            item_data = current_item.data(0, Qt.UserRole)
            print(f"执行操作: {action} on {item_data['name']}")
    
    def add_new_operation(self, workpiece_name, operation_name):
        """添加新工序"""
        workpieces = self.findItems(workpiece_name, Qt.MatchExactly, 0)
        if workpieces:
            new_op = self.create_tree_item(operation_name, "pending", "00:00:00", "未选择")
            workpieces[0].addChild(new_op)
            self.expandItem(workpieces[0])