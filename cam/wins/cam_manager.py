from PyQt5.QtWidgets import (QTreeWidget, QTreeWidgetItem, QMenu, QAction, 
                             QHeaderView, QMessageBox, QInputDialog, QLineEdit, QMainWindow, QSplitter, QWidget, QVBoxLayout, QLabel,
                             )
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QFont, QColor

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
            QHeaderView::section {
                background-color: #2b5797;  /* 背景色 */
                color: white;               /* 文字颜色 */
                font-weight: bold;          /* 字体粗细 */
                padding: 6px;               /* 内边距 */
                border: 1px solid #1c3f6e;  /* 边框 */
                text-align: center;         /* 文字对齐 */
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
            item.setForeground(1, QColor(color))
        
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


from PyQt5.QtWidgets import (QTabWidget, QWidget, QVBoxLayout, QHBoxLayout, 
                             QListWidget, QTableWidget, QTableWidgetItem,
                             QPushButton, QLabel, QTextEdit, QGroupBox,
                             QSplitter, QScrollArea)
from PyQt5.QtCore import Qt

class ToolpathTabManager(QTabWidget):
    """刀具路径选项卡管理器"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_tabs()
    
    def setup_ui(self):
        """设置UI"""
        self.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #2b2b2b;
                border-radius: 3px;
            }
            QTableWidget {
                border: 2px solid #00a859;
                border-radius: 4px;
                background-color: #2b2b2b;
                gridline-color: #d0e0d0;
            }
            QHeaderView::section {
                background-color: #2b5797;  /* 表头背景色 */
                color: white;               /* 文字颜色 */
                font-weight: bold;          /* 字体粗细 */
                padding: 8px;               /* 内边距 */
                border: 1px solid #1c3f6e;  /* 边框 */
                text-align: center;         /* 文字对齐 */
            }
            QTabBar::tab {
                background: #2b2b2b;
                border: 1px solid #cccccc;
                padding: 8px 12px;
                margin-right: 2px;
                border-top-left-radius: 3px;
                border-top-right-radius: 3px;
            }
            QTabBar::tab:selected {
                background: #0078d4;
                border-bottom: 2px solid #0078d4;
            }
            QTabBar::tab:hover {
                background: #0078d4;
            }
        """)
        
        # 设置选项卡可关闭
        self.setTabsClosable(True)
        self.tabCloseRequested.connect(self.close_tab)
    
    def setup_tabs(self):
        """初始化各个选项卡"""
        # 刀具库选项卡
        self.tool_library_tab = self.create_tool_library_tab()
        self.addTab(self.tool_library_tab, "🗜️ 刀具库")
        
        # 工艺参数模板选项卡
        self.template_tab = self.create_template_tab()
        self.addTab(self.template_tab, "📋 工艺模板")
        
        # 计算日志选项卡
        self.log_tab = self.create_log_tab()
        self.addTab(self.log_tab, "📊 计算日志")
        
        # 后处理选项卡
        self.postprocess_tab = self.create_postprocess_tab()
        self.addTab(self.postprocess_tab, "⚙️ 后处理")
    
    def create_tool_library_tab(self):
        """创建刀具库选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 工具栏
        tool_bar = QHBoxLayout()
        tool_bar.addWidget(QLabel("刀具管理"))
        tool_bar.addStretch()
        
        btn_new = QPushButton("新建刀具")
        btn_import = QPushButton("导入刀具")
        btn_export = QPushButton("导出刀具库")
        
        tool_bar.addWidget(btn_new)
        tool_bar.addWidget(btn_import)
        tool_bar.addWidget(btn_export)
        
        # 刀具表格
        self.tool_table = QTableWidget()
        self.tool_table.setColumnCount(9)
        headers = ["选择", "名称", "类型", "直径(mm)", "刃长(mm)", "总长(mm)", "刃数", "材质", "备注"]
        self.tool_table.setHorizontalHeaderLabels(headers)
        
        # 加载示例数据
        self.load_tool_data()
        
        layout.addLayout(tool_bar)
        layout.addWidget(self.tool_table)
        
        # 连接信号
        btn_new.clicked.connect(self.add_new_tool)
        
        return widget
    
    def create_template_tab(self):
        """创建工艺模板选项卡"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # 左侧模板列表
        left_panel = QVBoxLayout()
        left_panel.addWidget(QLabel("工艺模板"))
        
        self.template_list = QListWidget()
        templates = ["钢料-粗加工", "钢料-精加工", "铝料-高速加工", "铜料-精密加工"]
        self.template_list.addItems(templates)
        
        btn_panel = QHBoxLayout()
        btn_new_tpl = QPushButton("新建模板")
        btn_apply = QPushButton("应用模板")
        
        btn_panel.addWidget(btn_new_tpl)
        btn_panel.addWidget(btn_apply)
        
        left_panel.addWidget(self.template_list)
        left_panel.addLayout(btn_panel)
        
        # 右侧参数表格
        right_panel = QVBoxLayout()
        right_panel.addWidget(QLabel("模板参数"))
        
        self.template_table = QTableWidget()
        self.template_table.setColumnCount(3)
        self.template_table.setHorizontalHeaderLabels(["参数", "数值", "单位"])
        
        # 加载示例参数
        self.load_template_data()
        
        right_panel.addWidget(self.template_table)
        
        # 分割布局
        splitter = QSplitter(Qt.Horizontal)
        left_widget = QWidget()
        left_widget.setLayout(left_panel)
        right_widget = QWidget()
        right_widget.setLayout(right_panel)
        
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([200, 500])
        
        layout.addWidget(splitter)
        return widget
    
    def create_log_tab(self):
        """创建计算日志选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 统计信息
        stats_group = QGroupBox("计算统计")
        stats_layout = QHBoxLayout(stats_group)
        
        stats_labels = [
            ("总工序数:", "15"),
            ("已完成:", "12"),
            ("计算中:", "2"),
            ("错误:", "1"),
            ("总耗时:", "04:22:15")
        ]
        
        for label, value in stats_labels:
            stat_layout = QVBoxLayout()
            stat_layout.addWidget(QLabel(label))
            stat_layout.addWidget(QLabel(f"<b>{value}</b>"))
            stats_layout.addLayout(stat_layout)
        
        stats_layout.addStretch()
        
        # 日志内容
        log_label = QLabel("详细日志")
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        
        # 加载示例日志
        self.load_sample_logs()
        
        layout.addWidget(stats_group)
        layout.addWidget(log_label)
        layout.addWidget(self.log_text)
        
        return widget
    
    def create_postprocess_tab(self):
        """创建后处理选项卡"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 后处理配置
        config_group = QGroupBox("后处理配置")
        config_layout = QVBoxLayout(config_group)
        
        # 这里可以添加后处理参数配置控件
        config_layout.addWidget(QLabel("后处理器: Fanuc_3axis.pp"))
        config_layout.addWidget(QLabel("输出目录: C:/NCPrograms/"))
        config_layout.addWidget(QLabel("文件扩展名: .nc"))
        
        # G代码预览
        code_group = QGroupBox("G代码预览")
        code_layout = QVBoxLayout(code_group)
        
        self.gcode_preview = QTextEdit()
        self.gcode_preview.setFont(QFont("Courier New", 9))
        self.load_sample_gcode()
        
        code_layout.addWidget(self.gcode_preview)
        
        # 操作按钮
        btn_layout = QHBoxLayout()
        btn_process = QPushButton("执行后处理")
        btn_save = QPushButton("保存G代码")
        
        btn_layout.addWidget(btn_process)
        btn_layout.addWidget(btn_save)
        btn_layout.addStretch()
        
        layout.addWidget(config_group)
        layout.addWidget(code_group)
        layout.addLayout(btn_layout)
        
        return widget
    
    def load_tool_data(self):
        """加载刀具示例数据"""
        tool_data = [
            ["✓", "EM-10-75", "立铣刀", "10.0", "25.0", "75.0", "4", "硬质合金", "粗加工用"],
            ["✓", "EM-06-50", "立铣刀", "6.0", "16.0", "50.0", "4", "硬质合金", "半精加工"],
            ["", "EM-04-40", "立铣刀", "4.0", "12.0", "40.0", "2", "硬质合金", "精加工"],
            ["✓", "BM-08-60", "球头刀", "8.0", "20.0", "60.0", "2", "硬质合金", "曲面加工"],
            ["", "DR-05-50", "钻头", "5.0", "30.0", "50.0", "2", "高速钢", "钻孔"]
        ]
        
        self.tool_table.setRowCount(len(tool_data))
        for row, data in enumerate(tool_data):
            for col, value in enumerate(data):
                item = QTableWidgetItem(str(value))
                if col == 0:  # 选择列
                    item.setCheckState(Qt.Checked if value == "✓" else Qt.Unchecked)
                self.tool_table.setItem(row, col, item)
    
    def load_template_data(self):
        """加载模板示例数据"""
        template_params = [
            ["切削速度", "120", "m/min"],
            ["进给速度", "0.15", "mm/齿"],
            ["主轴转速", "3800", "rpm"],
            ["切削深度", "0.8", "mm"],
            ["步距", "6.0", "mm"],
            ["加工余量", "0.2", "mm"]
        ]
        
        self.template_table.setRowCount(len(template_params))
        for row, params in enumerate(template_params):
            for col, value in enumerate(params):
                self.template_table.setItem(row, col, QTableWidgetItem(value))
    
    def load_sample_logs(self):
        """加载示例日志"""
        logs = """
[2024-01-15 10:23:15] INFO: 开始计算工序 '粗加工'
[2024-01-15 10:23:16] INFO: 刀具路径 '平面铣削' 计算完成
[2024-01-15 10:23:45] INFO: 刀具路径 '轮廓铣削' 计算完成
[2024-01-15 10:23:46] INFO: 工序 '粗加工' 计算完成，耗时 31秒
[2024-01-15 10:23:47] INFO: 开始计算工序 '半精加工'
[2024-01-15 10:24:12] WARNING: 刀具 Φ6立铣刀 寿命剩余 15%
[2024-01-15 10:24:30] INFO: 工序 '半精加工' 计算完成，耗时 43秒
[2024-01-15 10:24:31] INFO: 开始计算工序 '精加工'
[2024-01-15 10:24:31] ERROR: 刀具 Φ4立铣刀 未找到，请检查刀具库
        """
        self.log_text.setPlainText(logs.strip())
    
    def load_sample_gcode(self):
        """加载示例G代码"""
        gcode = """
%
O1000
(Program: 工件_001_精加工)
(Date: 2024-01-15 10:25:00)
(Tool: Φ4立铣刀)

G90 G94 G17 G40 G49 G80
G21 G54
G91 G28 Z0.

T4 M06
S4500 M03
G43 H4 Z50.

G00 X-25. Y-15.
Z5.
G01 Z-1. F500
X25. F800
Y15.
X-25.
Y-15.

G00 Z50.
M05
G91 G28 Z0.
G28 X0. Y0.
M30
%
        """
        self.gcode_preview.setPlainText(gcode.strip())
    
    def add_new_tool(self):
        """添加新刀具"""
        row_count = self.tool_table.rowCount()
        self.tool_table.insertRow(row_count)
        
        # 设置默认值
        self.tool_table.setItem(row_count, 0, QTableWidgetItem())
        self.tool_table.item(row_count, 0).setCheckState(Qt.Unchecked)
        self.tool_table.setItem(row_count, 1, QTableWidgetItem("新刀具"))
        self.tool_table.setItem(row_count, 2, QTableWidgetItem("立铣刀"))
        self.tool_table.setItem(row_count, 3, QTableWidgetItem("8.0"))
    
    def close_tab(self, index):
        """关闭选项卡"""
        if index > 3:  # 前4个是固定选项卡，不能关闭
            self.removeTab(index)

from vtk_viewer.stl_viewer import STLViewer3D
class CAMManager(QMainWindow):
    def __init__(self, filename=None):
        super().__init__()
        self.filename = filename
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("CAM工艺管理器")
        self.setGeometry(100, 100, 1920, 1080)
        
        # 创建主分割器
        main_splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：树形导航 + 选项卡
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # 树形导航
        self.toolpath_tree = ToolpathTreeWidget()
        left_layout.addWidget(QLabel("刀具路径导航"))
        left_layout.addWidget(self.toolpath_tree)
        
        # 选项卡管理器
        self.tab_manager = ToolpathTabManager()
        left_layout.addWidget(self.tab_manager)
        
        # 分割布局
        main_splitter.addWidget(left_widget)
        # main_splitter.addWidget(self.right_widget)
        main_splitter.setSizes([400, 800])
        
        self.setCentralWidget(main_splitter)
        
        # 连接信号
        self.toolpath_tree.item_selected.connect(self.on_toolpath_selected)
    
    def on_toolpath_selected(self, item_data):
        """刀具路径选中处理"""
        print(f"选中: {item_data}")

if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    window = CAMManager()
    window.show()
    sys.exit(app.exec_())