# -*- coding: utf-8 -*-
"""
三段式 STEP 查看器 · Qt6/Qt5 + pythonocc-core 7.9.x（双视口 + 自动后端探测）

布局：
┌───────────────┬───────────────────────┬───────────────────────┐
│ 左：控制面板  │   中：3D 视口 A（AIS）  │   右：3D 视口 B（AIS）  │
└───────────────┴───────────────────────┴───────────────────────┘

特点：
- **自动探测 Qt 后端**（优先 pyside6 → pyqt6 → pyqt5），避免循环导入
- 同时加载一个 STEP 模型到两个视口；切换等轴/顶/前/右；线框/着色；边线显示；透明度滑条；一键适配 / 复位
- 采用 OCC 原生 AIS 渲染（无需 VTK）

依赖（建议 conda-forge）：
    conda create -n occ79 python=3.11 -y
    conda activate occ79
    conda install -c conda-forge pythonocc-core=7.9.* -y
    pip install PySide6   # 或改用: pip install PyQt6 / pip install "PyQt5>=5.15"

Windows 双显卡/高 DPI：若窗口发虚，请在系统显示设置里把缩放设为 100% 测试；或保持 HiDPI 选项开启（代码中已启用）。
"""

import os
import sys
import importlib
from dataclasses import dataclass
from typing import Optional

from OCC.Display.backend import load_backend, get_qt_modules

# --------------------------
# 1) 自动探测并加载 Qt 后端
# --------------------------
_LAST_ERR = None
for _backend in ("pyside6", "pyqt6", "pyqt5"):
    try:
        # 仅用于探测是否已安装
        if _backend.startswith("pyqt"):
            importlib.import_module({"pyqt6":"PyQt6","pyqt5":"PyQt5"}[_backend])
        else:
            importlib.import_module("PySide6")
        load_backend(_backend)
        BACKEND = _backend
        break
    except Exception as e:
        _LAST_ERR = e
else:
    raise RuntimeError(
        "未找到可用的 Qt 绑定，请先安装：PySide6 或 PyQt6 或 PyQt5\n" + str(_LAST_ERR)
    )

# 取得 Qt 模块（pythonocc 会按选定后端映射到对应绑定）
QtCore, QtGui, QtWidgets, QtOpenGL = get_qt_modules()

# --------------------------
# 2) 再导入 qtDisplay（避免循环导入）
# --------------------------
import OCC.Display.qtDisplay as qd
qtViewer3d = qd.qtViewer3d

# --------------------------
# 3) OCCT 核心导入
# --------------------------
from OCC.Core.AIS import AIS_Shape
from OCC.Core.Graphic3d import Graphic3d_NOM_ALUMINIUM
from OCC.Core.Prs3d import Prs3d_Drawer
from OCC.Core.Quantity import Quantity_NOC_WHITE
from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.V3d import V3d_TypeOfOrientation
from OCC.Core.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCC.Core.TopoDS import TopoDS_Shape
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.AIS import AIS_Shape
from OCC.Core.Quantity import Quantity_NOC_WHITE
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepBndLib import brepbndlib
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh

def _ctx(display3d):
    # 同时兼容不同封装：属性 Context / 方法 GetContext() / 旧的 Context()
    if hasattr(display3d, "Context"):
        return display3d.Context
    if hasattr(display3d, "GetContext"):
        return display3d.GetContext()
    return display3d.Context()  # 最后兜底


@dataclass
class ShapeBundle:
    ais: Optional[AIS_Shape] = None
    shape: Optional[TopoDS_Shape] = None  # ← 新增：源形体
    bbox_diag: float = 0.0
    path: str = ""


class ViewerPanel(QtWidgets.QWidget):
    """包装一个 qtViewer3d，提供基础相机/显示操作。"""
    def __init__(self, parent=None, title: str = "View"):
        super().__init__(parent)
        self.setObjectName(title)
        self.viewer = qtViewer3d(self)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.viewer)

        v3d = self.viewer._display.View
        self.viewer._display.set_bg_gradient_color([25, 28, 34], [64, 66, 74])
        self.viewer._display.display_triedron()
        self.viewer._display.EnableAntiAliasing()
        v3d.SetShadingModel(Graphic3d_NOM_ALUMINIUM)

    def fit_all(self):
        self.viewer._display.FitAll()

    def set_view(self, orient: str):
        mp = {
            "Iso":    V3d_TypeOfOrientation.V3d_XposYnegZpos,
            "Top":    V3d_TypeOfOrientation.V3d_Zpos,
            "Front":  V3d_TypeOfOrientation.V3d_Ypos,
            "Right":  V3d_TypeOfOrientation.V3d_Xpos,
            "Left":   V3d_TypeOfOrientation.V3d_Xneg,
            "Back":   V3d_TypeOfOrientation.V3d_Yneg,
            "Bottom": V3d_TypeOfOrientation.V3d_Zneg,
        }
        self.viewer._display.View.SetProj(mp.get(orient, mp["Iso"]))
        self.fit_all()

    def toggle_edges(self, on: bool):
        from OCC.Core.Prs3d import Prs3d_Drawer
        ctx = _ctx(self.viewer._display)
        d: Prs3d_Drawer = ctx.DefaultDrawer()
        d.SetFaceBoundaryDraw(bool(on))
        # 可选：调整边线宽度/颜色
        # d.FaceBoundaryAspect().SetWidth(1.0)
        self.viewer._display.Repaint()

    def set_wireframe(self, on: bool):
        if on:
            self.viewer._display.SetModeWireFrame()
        else:
            self.viewer._display.SetModeShaded()
        self.viewer._display.Repaint()

    def set_transparency(self, alpha01: float):
        alpha = max(0.0, min(1.0, alpha01))
        ctx = _ctx(self.viewer._display)
        it = ctx.FirstDisplayedObject()
        if not it.IsNull():
            ctx.SetTransparency(it, alpha, True)
            self.viewer._display.Repaint()


    def display(self, ais):
        self.viewer._display.EraseAll()
        if ais is not None:
            _ctx(self.viewer._display).Display(ais, True)
        self.fit_all()



class ControlPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(280)

        self.btn_open = QtWidgets.QPushButton("打开 STEP…")
        self.lbl_file = QtWidgets.QLabel("未选择文件"); self.lbl_file.setWordWrap(True)

        self.cmb_viewA = QtWidgets.QComboBox(); self.cmb_viewB = QtWidgets.QComboBox()
        for c in ["Iso", "Top", "Front", "Right", "Left", "Back", "Bottom"]:
            self.cmb_viewA.addItem(f"A: {c}", c)
            self.cmb_viewB.addItem(f"B: {c}", c)

        self.chk_edgesA = QtWidgets.QCheckBox("A 显示边线")
        self.chk_edgesB = QtWidgets.QCheckBox("B 显示边线")
        self.chk_wireA  = QtWidgets.QCheckBox("A 线框模式")
        self.chk_wireB  = QtWidgets.QCheckBox("B 线框模式")

        self.sld_alpha = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.sld_alpha.setRange(0, 100); self.sld_alpha.setValue(0)
        self.lbl_alpha = QtWidgets.QLabel("透明度：0%")

        self.btn_fitA = QtWidgets.QPushButton("A 适配视图")
        self.btn_fitB = QtWidgets.QPushButton("B 适配视图")
        self.btn_reset = QtWidgets.QPushButton("两视口复位")

        lay = QtWidgets.QVBoxLayout(self)
        box_file = QtWidgets.QGroupBox("文件"); lf = QtWidgets.QVBoxLayout(box_file)
        lf.addWidget(self.btn_open); lf.addWidget(self.lbl_file)
        lay.addWidget(box_file)

        box_view = QtWidgets.QGroupBox("视图/显示"); lv = QtWidgets.QFormLayout(box_view)
        lv.addRow("视图切换：", self.cmb_viewA); lv.addRow("", self.cmb_viewB)
        lv.addRow(self.chk_edgesA); lv.addRow(self.chk_edgesB)
        lv.addRow(self.chk_wireA);  lv.addRow(self.chk_wireB)
        lv.addRow(self.lbl_alpha, self.sld_alpha)
        lv.addRow(self.btn_fitA, self.btn_fitB)
        lv.addRow(self.btn_reset)
        lay.addWidget(box_view)
        lay.addStretch(1)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"三段式 STEP 查看器  · backend={BACKEND}")
        self.resize(1680, 960)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.ctrl = ControlPanel()
        self.viewA = ViewerPanel(title="ViewA")
        self.viewB = ViewerPanel(title="ViewB")

        splitter.addWidget(self.ctrl)
        splitter.addWidget(self.viewA)
        splitter.addWidget(self.viewB)
        splitter.setSizes([320, 680, 680])
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)
        self.setCentralWidget(splitter)

        # 菜单栏（可选）
        mfile = self.menuBar().addMenu("文件(&F)")
        act_open = mfile.addAction("打开 STEP…")
        act_open.triggered.connect(self.on_open)
        mview = self.menuBar().addMenu("视图(&V)")
        mview.addAction("A 适配视图", self.viewA.fit_all)
        mview.addAction("B 适配视图", self.viewB.fit_all)
        mview.addSeparator()
        mview.addAction("两视口复位", self.reset_views)
        mhelp = self.menuBar().addMenu("帮助(&H)")
        mhelp.addAction("关于", self.on_about)

        self.bundle: ShapeBundle = ShapeBundle()

        # 连接信号
        self.ctrl.btn_open.clicked.connect(self.on_open)
        self.ctrl.cmb_viewA.currentIndexChanged.connect(lambda *_: self.viewA.set_view(self.ctrl.cmb_viewA.currentData()))
        self.ctrl.cmb_viewB.currentIndexChanged.connect(lambda *_: self.viewB.set_view(self.ctrl.cmb_viewB.currentData()))
        self.ctrl.chk_edgesA.toggled.connect(lambda on: self.viewA.toggle_edges(on))
        self.ctrl.chk_edgesB.toggled.connect(lambda on: self.viewB.toggle_edges(on))
        self.ctrl.chk_wireA.toggled.connect(lambda on: self.viewA.set_wireframe(on))
        self.ctrl.chk_wireB.toggled.connect(lambda on: self.viewB.set_wireframe(on))
        self.ctrl.sld_alpha.valueChanged.connect(self.on_alpha_changed)
        self.ctrl.btn_fitA.clicked.connect(self.viewA.fit_all)
        self.ctrl.btn_fitB.clicked.connect(self.viewB.fit_all)
        self.ctrl.btn_reset.clicked.connect(self.reset_views)

    # ---------- 槽函数 ----------
    def on_about(self):
        QtWidgets.QMessageBox.information(
            self, "关于",
            "三段式 STEP 查看器\n"
            "Qt 后端: %s\n"
            "pythonocc-core 用 AIS 渲染\n"
            "作者: 你 (with ChatGPT)" % BACKEND
        )

    def on_alpha_changed(self, v: int):
        self.ctrl.lbl_alpha.setText(f"透明度：{v}%")
        alpha = max(0.0, min(1.0, v / 100.0))

        for vw, obj in ((self.viewA, getattr(self, "_aisA", None)),
                        (self.viewB, getattr(self, "_aisB", None))):
            if obj is None:
                continue
            ctx = vw.viewer._display.Context  # 注意：是属性，不要加 ()
            ctx.SetTransparency(obj, alpha, True)
            vw.viewer._display.Repaint()


    def reset_views(self):
        for vw in (self.viewA, self.viewB):
            vw.set_view("Iso")
            vw.fit_all()
            vw.toggle_edges(False)
            vw.set_wireframe(False)
        self.ctrl.chk_edgesA.setChecked(False)
        self.ctrl.chk_edgesB.setChecked(False)
        self.ctrl.chk_wireA.setChecked(False)
        self.ctrl.chk_wireB.setChecked(False)
        self.ctrl.sld_alpha.setValue(0)

    def on_open(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选择 STEP 文件", "", "STEP Files (*.step *.stp *.STEP *.STP)"
        )
        if not path:
            return
        try:
            bundle = self.load_step(path)
        except Exception as ex:
            QtWidgets.QMessageBox.critical(self, "载入失败", f"读取 STEP 失败：\n{ex}")
            return

        self.bundle = bundle
        self.ctrl.lbl_file.setText(os.path.basename(path))

        # A 视口：用 bundle 自带的 ais
        aisA = self.bundle.ais

        # B 视口：基于同一个 TopoDS_Shape 新建一个 AIS_Shape
        from OCC.Core.AIS import AIS_Shape
        aisB = AIS_Shape(self.bundle.shape)
        # 复制一些外观（可选）
        aisB.SetDisplayMode(1)
        # 如果你对 A 做了 SetColor/Transparency，B 也做同样设置
        # 例如：aisB.SetColor(Quantity_Color(1,1,1,Quantity_TOC_RGB))

        # 先清屏，后显示
        self.viewA.display(aisA)
        self.viewB.display(aisB)

        # 把这两个句柄保存起来，方便后续透明度/线框联动
        self._aisA = aisA
        self._aisB = aisB

        self.reset_views()




    # ---------- 核心：读取 STEP 并构建 AIS（坚固版） ----------
    def load_step(self, path: str) -> ShapeBundle:
        rdr = STEPControl_Reader()
        stat = rdr.ReadFile(path)
        if stat != IFSelect_RetDone:
            raise RuntimeError(f"读取 STEP 失败，状态码: {stat} ({path})")

        # 转全部根，避免装配只取到空形体
        rdr.TransferRoots()
        shape = rdr.OneShape()
        try:
            is_null = shape.IsNull()
        except Exception:
            is_null = True
        if is_null:
            raise RuntimeError("STEP 中未得到有效形体（OneShape() 为空）。")

        # --- 1) 计算包围盒（多重兜底） ---
        box = Bnd_Box()
        bbox_ok = False
        # 1.1 新 API（优先）
        try:
            brepbndlib.Add(shape, box, True, True)  # useTriangulation, useShapeTolerance
            bbox_ok = not box.IsVoid()
        except Exception:
            bbox_ok = False
        # 1.2 尝试无附加参数的重载
        if not bbox_ok:
            try:
                brepbndlib.Add(shape, box)
                bbox_ok = not box.IsVoid()
            except Exception:
                bbox_ok = False
        # 1.3 旧 API 回退（局部导入，避免全局混淆）
        if not bbox_ok:
            try:
                from OCC.Core.BRepBndLib import brepbndlib_Add
                brepbndlib_Add(shape, box, True)     # 旧函数最多 3 个参数
                bbox_ok = not box.IsVoid()
            except Exception:
                bbox_ok = False

        # --- 2) 根据 bbox/兜底计算 deflection，并先行三角化 ---
        if bbox_ok:
            xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
            diag = ((xmax - xmin)**2 + (ymax - ymin)**2 + (zmax - zmin)**2) ** 0.5 or 1.0
            # 自适应：不要太小以免卡死，也不要过粗
            deflection = max(diag / 700.0, 1e-3)
            deflection = min(deflection, diag / 50.0)
        else:
            # 盒子还是空：先用保守值三角化，再重新算 bbox
            diag = 100.0           # 假设尺度（mm 级别），只是为了给个初值
            deflection = 0.1       # 保守、较快
        BRepMesh_IncrementalMesh(shape, deflection, False, 0.5, True)

        # 若一开始 bbox 失败，三角化后再试一次
        if not bbox_ok:
            box = Bnd_Box()
            try:
                brepbndlib.Add(shape, box, True, True)
                if not box.IsVoid():
                    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
                    diag = ((xmax - xmin)**2 + (ymax - ymin)**2 + (zmax - zmin)**2) ** 0.5 or 1.0
            except Exception:
                pass  # 仍失败也不再阻塞渲染

        # --- 3) AIS 外观 ---
        ais = AIS_Shape(shape)
        # ais.SetColor(Quantity_NOC_WHITE)
        ais.SetDisplayMode(1)  # 1=着色
        drawer = ais.Attributes()
        drawer.SetFaceBoundaryDraw(False)
        drawer.SetupOwnShadingAspect()
        drawer.ShadingAspect().SetTransparency(0.0)

        return ShapeBundle(ais=ais, shape=shape, bbox_diag=diag, path=path)


def main():
    # HiDPI 友好
    # QtGui.QGuiApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling)
    # QtGui.QGuiApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps)

    app = QtWidgets.QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
