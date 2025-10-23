## -*- coding: utf-8 -*-
"""
三段式 STEP 查看器 · 中间3D视口 + 右侧统计&设置（Qt6/Qt5 + pythonocc-core 7.9.x）

布局：
┌───────────────┬───────────────────────────────┬──────────────────────────────┐
│ 左：文件/视图 │   中：3D 视口（AIS）            │   右：统计信息 + 简单设置       │
└───────────────┴───────────────────────────────┴──────────────────────────────┘

特性：
- 自动探测 Qt 后端（优先 pyside6 → pyqt6 → pyqt5）
- 读取 STEP（装配也可），自适应三角化；显示在中心视口
- 右侧实时显示：实体/面/边/点数量、包围盒尺寸、三角形数、总面积、体积
- 简单设置：线框/边线/透明度、视图切换、三基轴(Trident)开关、背景渐变开关、重算网格质量

依赖（建议 conda-forge）：
    conda create -n occ79 python=3.11 -y
    conda activate occ79
    conda install -c conda-forge pythonocc-core=7.9.* -y
    pip install PySide6   # 或 PyQt6 / "PyQt5>=5.15"
"""

import os
import sys
import importlib
from dataclasses import dataclass
from typing import Optional
import warnings
warnings.filterwarnings("ignore",
    category=DeprecationWarning,
    module=r"OCC\.Display\.qtDisplay")

from OCC.Display.backend import load_backend, get_qt_modules

# --------------------------
# 1) 自动探测并加载 Qt 后端
# --------------------------
_LAST_ERR = None
for _backend in ("pyside6", "pyqt6", "pyqt5"):
    try:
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
    raise RuntimeError("未找到可用的 Qt 绑定，请先安装：PySide6 / PyQt6 / PyQt5" + str(_LAST_ERR))

QtCore, QtGui, QtWidgets, QtOpenGL = get_qt_modules()

# --------------------------
# 2) 再导入 qtDisplay（避免循环导入）
# --------------------------
import OCC.Display.qtDisplay as qd
qtViewer3d = qd.qtViewer3d

# --------------------------
# 3) OCCT 导入
# --------------------------
from OCC.Core.AIS import AIS_Shape
from OCC.Core.Graphic3d import Graphic3d_NOM_ALUMINIUM
from OCC.Core.Prs3d import Prs3d_Drawer
from OCC.Core.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepBndLib import brepbndlib
from OCC.Core.V3d import V3d_TypeOfOrientation
from OCC.Core.TopAbs import TopAbs_SOLID, TopAbs_SHELL, TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.BRepGProp import brepgprop_VolumeProperties, brepgprop_SurfaceProperties
from OCC.Core.GProp import GProp_GProps
from OCC.Core.BRep import BRep_Builder
from OCC.Core.TopoDS import TopoDS_Compound, TopoDS_Shape
from OCC.Core.BRep import BRep_Tool
from OCC.Core.TopLoc import TopLoc_Location


@dataclass
class ShapeBundle:
    shape: Optional[TopoDS_Shape] = None
    ais: Optional[AIS_Shape] = None
    bbox_diag: float = 0.0
    path: str = ""


@dataclass
class ShapeStats:
    solids: int = 0
    shells: int = 0
    faces: int = 0
    edges: int = 0
    vertices: int = 0
    tri_count: int = 0
    bbox_size: tuple = (0.0, 0.0, 0.0)
    area: float = 0.0
    volume: float = 0.0


def _ctx(display3d):
    if hasattr(display3d, "Context"):  # 属性
        return display3d.Context
    if hasattr(display3d, "GetContext"):  # 方法
        return display3d.GetContext()
    return display3d.Context()  # 兜底


class ViewerPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.viewer = qtViewer3d(self)
        self.current_ais = None   # ← 新增：保存当前显示的 AIS 对象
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
        d: Prs3d_Drawer = _ctx(self.viewer._display).DefaultDrawer()
        d.SetFaceBoundaryDraw(bool(on))
        self.viewer._display.Repaint()

    def set_wireframe(self, on: bool):
        if on:
            self.viewer._display.SetModeWireFrame()
        else:
            self.viewer._display.SetModeShaded()
        self.viewer._display.Repaint()

    def set_transparency(self, alpha01: float):
        alpha = max(0.0, min(1.0, alpha01))
        if not self.current_ais:
            return
        ctx = _ctx(self.viewer._display)
        ctx.SetTransparency(self.current_ais, alpha, True)
        self.viewer._display.Repaint()


    def show_triedron(self, on: bool):
        if on:
            self.viewer._display.display_triedron()
        else:
            self.viewer._display.hide_triedron()
        self.viewer._display.Repaint()

    def show_bg_gradient(self, on: bool):
        if on:
            self.viewer._display.set_bg_gradient_color([25,28,34],[64,66,74])
        else:
            self.viewer._display.set_bg_color([30,30,30])
        self.viewer._display.Repaint()

    def display(self, ais: AIS_Shape):
        self.viewer._display.EraseAll()
        if ais is not None:
            _ctx(self.viewer._display).Display(ais, True)
            self.current_ais = ais     # ← 记住当前对象
        else:
            self.current_ais = None
        self.fit_all()


class ControlPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(280)

        self.btn_open = QtWidgets.QPushButton("打开 STEP…")
        self.lbl_file = QtWidgets.QLabel("未选择文件"); self.lbl_file.setWordWrap(True)

        self.cmb_view = QtWidgets.QComboBox()
        for c in ["Iso", "Top", "Front", "Right", "Left", "Back", "Bottom"]:
            self.cmb_view.addItem(c, c)

        self.chk_edges = QtWidgets.QCheckBox("显示边线")
        self.chk_wire  = QtWidgets.QCheckBox("线框模式")

        self.sld_alpha = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.sld_alpha.setRange(0, 100); self.sld_alpha.setValue(0)
        self.lbl_alpha = QtWidgets.QLabel("透明度：0%")

        lay = QtWidgets.QVBoxLayout(self)
        box_file = QtWidgets.QGroupBox("文件"); lf = QtWidgets.QVBoxLayout(box_file)
        lf.addWidget(self.btn_open); lf.addWidget(self.lbl_file)
        lay.addWidget(box_file)

        box_view = QtWidgets.QGroupBox("显示")
        lv = QtWidgets.QFormLayout(box_view)
        lv.addRow("视图：", self.cmb_view)
        lv.addRow(self.chk_edges)
        lv.addRow(self.chk_wire)
        lv.addRow(self.lbl_alpha, self.sld_alpha)
        lay.addWidget(box_view)
        lay.addStretch(1)


class InfoPanel(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(320)
        self.lbl_solids  = QtWidgets.QLabel("-")
        self.lbl_shells  = QtWidgets.QLabel("-")
        self.lbl_faces   = QtWidgets.QLabel("-")
        self.lbl_edges   = QtWidgets.QLabel("-")
        self.lbl_verts   = QtWidgets.QLabel("-")
        self.lbl_tris    = QtWidgets.QLabel("-")
        self.lbl_bbox    = QtWidgets.QLabel("-")
        self.lbl_area    = QtWidgets.QLabel("-")
        self.lbl_volume  = QtWidgets.QLabel("-")

        self.chk_triedron = QtWidgets.QCheckBox("显示三基轴")
        self.chk_bggrad   = QtWidgets.QCheckBox("背景渐变")
        self.chk_bggrad.setChecked(True)

        self.sld_quality = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.sld_quality.setRange(1, 100); self.sld_quality.setValue(60)
        self.lbl_quality = QtWidgets.QLabel("网格质量：60（越大越细）")

        lay = QtWidgets.QVBoxLayout(self)
        box_stats = QtWidgets.QGroupBox("统计信息")
        fs = QtWidgets.QFormLayout(box_stats)
        fs.addRow("Solids：",  self.lbl_solids)
        fs.addRow("Shells：",  self.lbl_shells)
        fs.addRow("Faces：",   self.lbl_faces)
        fs.addRow("Edges：",   self.lbl_edges)
        fs.addRow("Vertices：",self.lbl_verts)
        fs.addRow("Triangles：", self.lbl_tris)
        fs.addRow("BBox (LxWxH)：", self.lbl_bbox)
        fs.addRow("Area：",    self.lbl_area)
        fs.addRow("Volume：",  self.lbl_volume)
        lay.addWidget(box_stats)

        box_opts = QtWidgets.QGroupBox("设置")
        fo = QtWidgets.QFormLayout(box_opts)
        fo.addRow(self.chk_triedron)
        fo.addRow(self.chk_bggrad)
        fo.addRow(self.lbl_quality, self.sld_quality)
        lay.addWidget(box_opts)
        lay.addStretch(1)

    def update_stats(self, s: ShapeStats):
        self.lbl_solids.setText(str(s.solids))
        self.lbl_shells.setText(str(s.shells))
        self.lbl_faces.setText(str(s.faces))
        self.lbl_edges.setText(str(s.edges))
        self.lbl_verts.setText(str(s.vertices))
        self.lbl_tris.setText(str(s.tri_count))
        L, W, H = s.bbox_size
        self.lbl_bbox.setText(f"{L:.3f} × {W:.3f} × {H:.3f}")
        self.lbl_area.setText(f"{s.area:.3f}")
        self.lbl_volume.setText(f"{s.volume:.3f}")


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"STEP 查看器  · backend={BACKEND}")
        self.resize(1680, 960)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.ctrl = ControlPanel()
        self.view = ViewerPanel()
        self.info = InfoPanel()

        splitter.addWidget(self.ctrl)
        splitter.addWidget(self.view)
        splitter.addWidget(self.info)
        splitter.setSizes([320, 1000, 360])
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)

        self.bundle: ShapeBundle = ShapeBundle()
        self._ais: Optional[AIS_Shape] = None

        # 信号连接
        self.ctrl.btn_open.clicked.connect(self.on_open)
        self.ctrl.cmb_view.currentIndexChanged.connect(lambda *_: self.view.set_view(self.ctrl.cmb_view.currentData()))
        self.ctrl.chk_edges.toggled.connect(lambda on: self.view.toggle_edges(on))
        self.ctrl.chk_wire.toggled.connect(lambda on: self.view.set_wireframe(on))
        self.ctrl.sld_alpha.valueChanged.connect(self.on_alpha)

        self.info.chk_triedron.toggled.connect(lambda on: self.view.show_triedron(on))
        self.info.chk_bggrad.toggled.connect(lambda on: self.view.show_bg_gradient(on))
        self.info.sld_quality.valueChanged.connect(self.on_quality)

    # ---------- 槽 ----------
    def on_alpha(self, v: int):
        self.ctrl.lbl_alpha.setText(f"透明度：{v}%")
        self.view.set_transparency(v/100.0)

    def on_quality(self, v: int):
        self.info.lbl_quality.setText(f"网格质量：{v}（越大越细）")
        # 重新三角化并刷新（以当前 bbox 为基准调整 deflection）
        if not self.bundle.shape:
            return
        # 估一个相对 deflection（质量=100 → 细；=1 → 粗）
        base = max(self.bundle.bbox_diag / 700.0, 1e-3)
        # 反比例：质量高 → 更小的 deflection
        factor = max(1, v)
        deflection = max(base * (60.0 / factor), 5e-4)
        BRepMesh_IncrementalMesh(self.bundle.shape, deflection, False, 0.5, True)
        # 更新三角形统计并重绘
        stats = self._compute_stats(self.bundle.shape)
        self.info.update_stats(stats)
        self.view.display(self._ais)

    def on_open(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "选择 STEP 文件", "", "STEP Files (*.step *.stp *.STEP *.STP)"
        )
        if not path:
            return
        try:
            bundle, stats = self._load_step_bundle(path)
        except Exception as ex:
            QtWidgets.QMessageBox.critical(self, "载入失败", f"读取 STEP 失败：{ex}")
            return

        self.bundle = bundle
        self._ais = bundle.ais
        self.ctrl.lbl_file.setText(os.path.basename(path))

        self.view.display(self._ais)
        self.view.set_view("Iso")
        self.ctrl.chk_edges.setChecked(False)
        self.ctrl.chk_wire.setChecked(False)
        self.ctrl.sld_alpha.setValue(0)
        self.info.update_stats(stats)

    # ---------- 核心：读取 + 统计 ----------
    def _load_step_bundle(self, path: str):
        rdr = STEPControl_Reader()
        stat = rdr.ReadFile(path)
        if stat != IFSelect_RetDone:
            raise RuntimeError(f"读取 STEP 失败，状态码: {stat} ({path})")
        rdr.TransferRoots()
        shape = rdr.OneShape()
        if shape.IsNull():
            raise RuntimeError("STEP 中未得到有效形体（OneShape 为空）")

        # 包围盒
        box = Bnd_Box(); bbox_ok = False
        try:
            brepbndlib.Add(shape, box, True, True)
            bbox_ok = not box.IsVoid()
        except Exception:
            pass
        if not bbox_ok:
            try:
                brepbndlib.Add(shape, box)
                bbox_ok = not box.IsVoid()
            except Exception:
                pass
        if not bbox_ok:
            from OCC.Core.BRepBndLib import brepbndlib_Add
            try:
                brepbndlib_Add(shape, box, True)
                bbox_ok = not box.IsVoid()
            except Exception:
                pass

        if bbox_ok:
            xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
            L, W, H = (xmax-xmin, ymax-ymin, zmax-zmin)
            diag = ((L**2 + W**2 + H**2) ** 0.5) or 1.0
        else:
            L=W=H=0.0; diag = 100.0

        # 自适应三角化
        deflection = max(diag/700.0, 1e-3); deflection = min(deflection, max(diag/50.0, 1e-2))
        BRepMesh_IncrementalMesh(shape, deflection, False, 0.5, True)

        # AIS
        ais = AIS_Shape(shape)
        ais.SetDisplayMode(1)
        # ais.SetColor(Quantity_Color(1.0, 1.0, 1.0, Quantity_TOC_RGB))
        drawer = ais.Attributes(); drawer.SetFaceBoundaryDraw(False)
        drawer.SetupOwnShadingAspect(); drawer.ShadingAspect().SetTransparency(0.0)

        stats = self._compute_stats(shape, (L,W,H))
        return ShapeBundle(shape=shape, ais=ais, bbox_diag=diag, path=path), stats

    def _compute_stats(self, shape: TopoDS_Shape, bbox_size: Optional[tuple]=None) -> ShapeStats:
        s = ShapeStats()
        # 计数
        s.solids = sum(1 for _ in self._iter(shape, TopAbs_SOLID))
        s.shells = sum(1 for _ in self._iter(shape, TopAbs_SHELL))
        s.faces  = sum(1 for _ in self._iter(shape, TopAbs_FACE))
        s.edges  = sum(1 for _ in self._iter(shape, TopAbs_EDGE))
        s.vertices = sum(1 for _ in self._iter(shape, TopAbs_VERTEX))

        # 三角形统计
        tri_total = 0
        loc = TopLoc_Location()
        for f in self._iter(shape, TopAbs_FACE):
            tri = BRep_Tool.Triangulation(f, loc)
            if tri is not None:
                tri_total += tri.NbTriangles()
        s.tri_count = tri_total

        # 面积/体积
        # gp = GProp_GProps(); brepgprop_SurfaceProperties(shape, gp)
        # s.area = gp.Mass()
        # gp = GProp_GProps(); brepgprop_VolumeProperties(shape, gp)
        # s.volume = gp.Mass()

        from OCC.Core.BRepGProp import brepgprop
        from OCC.Core.GProp import GProp_GProps

        # 使用新 API：
        gp = GProp_GProps(); brepgprop.SurfaceProperties(shape, gp)
        s.area = gp.Mass()

        gp = GProp_GProps(); brepgprop.VolumeProperties(shape, gp)
        s.volume = gp.Mass()

        # BBox
        if bbox_size is None:
            box = Bnd_Box()
            try:
                brepbndlib.Add(shape, box, True, True)
                if not box.IsVoid():
                    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
                    bbox_size = (xmax-xmin, ymax-ymin, zmax-zmin)
                else:
                    bbox_size = (0.0,0.0,0.0)
            except Exception:
                bbox_size = (0.0,0.0,0.0)
        s.bbox_size = bbox_size
        return s

    @staticmethod
    def _iter(shape: TopoDS_Shape, kind):
        exp = TopExp_Explorer(shape, kind)
        while exp.More():
            yield exp.Current(); exp.Next()


def main():
    # QtGui.QGuiApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling)
    # QtGui.QGuiApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps)

    app = QtWidgets.QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
