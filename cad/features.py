from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict

from OCC.Core.TopAbs import TopAbs_FACE, TopAbs_EDGE
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.BRepAdaptor import BRepAdaptor_Surface
from OCC.Core.GeomAbs import GeomAbs_Plane, GeomAbs_Cylinder
from OCC.Core.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
# from OCC.Core.TopExp import TopExp
from OCC.Core import TopExp                          # ← 子模块（用于 MapShapesAndAncestors）
from OCC.Core.TopExp import TopExp_Explorer, topexp  # ← 类 & 辅助函数（First/LastVertex）
from OCC.Core.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
from OCC.Core.BRep import BRep_Tool
from OCC.Core.GeomLProp import GeomLProp_SLProps, GeomLProp_CLProps
from OCC.Core.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCC.Core.TopoDS import TopoDS_Face, TopoDS_Edge, topods
from OCC.Core.TopLoc import TopLoc_Location
from OCC.Core.gp import gp_Pnt, gp_Vec, gp_Dir
import math

@dataclass
class HoleFeat:
    kind: str             # 'through_hole' | 'blind_hole' | 'stepped_hole' (留口)
    axis_dir: Tuple[float,float,float]
    axis_pt: Tuple[float,float,float]
    radius: float
    depth: float          # -1 代表“可能是直通”
    faces: List[TopoDS_Face]

@dataclass
class CavityFeat:
    kind: str             # 'planar_cavity'
    bottom_face: TopoDS_Face
    depth: float
    is_closed: bool
    normal: Tuple[float,float,float]
    rim_edges: List[TopoDS_Edge]
    side_faces: List[TopoDS_Face]

@dataclass
class EdgeFeat:
    kind: str             # 'convex_sharp' | 'concave_sharp'
    edge: TopoDS_Edge
    dihedral_deg: float

# ---------- 公用：邻接表 ----------
def build_edge2faces(shape) -> TopTools_IndexedDataMapOfShapeListOfShape:
    m = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors(shape, TopAbs_EDGE, TopAbs_FACE, m)
    return m

# ---------- 公用：取面上某处法向 ----------
def face_normal_at_mid(face: TopoDS_Face) -> gp_Dir:
    # 用参数空间中心估计法向（严谨可改为：取面重心或边界平均）
    umin, umax, vmin, vmax = BRep_Tool.UVBounds(face)
    u, v = 0.5*(umin+umax), 0.5*(vmin+vmax)
    surf = BRep_Tool.Surface(face)
    props = GeomLProp_SLProps(surf, u, v, 1, 1e-6)
    n = props.Normal()
    if face.Orientation() != 1:  # TopAbs_FORWARD=1；反向时翻转
        n.Reverse()
    return gp_Dir(n)

# ---------- 公用：二面角&凹凸性 ----------
def dihedral_and_concavity(edge: TopoDS_Edge, f1: TopoDS_Face, f2: TopoDS_Face) -> Tuple[float, bool]:
    """返回：(二面角(度), 是否内凹concave)；定义：<180 视为锐。"""
    # 取边在任一面上的中点参数与切向
    loc = TopLoc_Location()
    curve, f_first, f_last = BRep_Tool.CurveOnSurface(edge, f1, loc)
    t_mid = 0.5*(f_first+f_last)
    cl = GeomLProp_CLProps(curve, t_mid, 1, 1e-6)
    tan = gp_Dir(cl.Tangent().XYZ())

    # 取两面法向
    n1 = face_normal_at_mid(f1)
    n2 = face_normal_at_mid(f2)

    # 二面角（0~180）：用 n1 与 n2 的夹角
    cosang = max(-1.0, min(1.0, n1.Dot(n2)))
    angle = math.degrees(math.acos(cosang))

    # 凹凸性符号：看 (n1 x n2) 与边切向 tan 的相对方向
    cross = gp_Vec(n1.XYZ()) ^ gp_Vec(n2.XYZ())
    concave = gp_Dir(cross).Dot(tan) < 0  # 约定：<0 为内凹（你也可反过来，统一使用即可）
    return angle, concave

# ---------- Hole 识别（圆柱孔雏形） ----------
def detect_holes(shape) -> List[HoleFeat]:
    feats = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        f = topods.Face(exp.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Cylinder:
            cyl = s.Cylinder()
            r = cyl.Radius()
            ax = cyl.Axis()
            d, p = ax.Direction(), ax.Location()
            # TODO：端面判深度/直通（此处简化为 -1）
            feats.append(HoleFeat(
                kind="through_hole",
                axis_dir=(d.X(), d.Y(), d.Z()),
                axis_pt=(p.X(), p.Y(), p.Z()),
                radius=r,
                depth=-1.0,
                faces=[f]
            ))
        exp.Next()
    return feats

# ---------- Planar Cavity 识别 ----------
def detect_planar_cavities(shape, sharp_angle_thresh_deg: float = 175.0) -> List[CavityFeat]:
    cavities = []
    edge2faces = build_edge2faces(shape)

    # 遍历平面候选做“底面”
    fexp = TopExp_Explorer(shape, TopAbs_FACE)
    while fexp.More():
        bf = topods.Face(fexp.Current())
        s = BRepAdaptor_Surface(bf)
        if s.GetType() != GeomAbs_Plane:
            fexp.Next(); continue

        # 收集与底面相邻的所有面 & 边
        rim_edges, side_faces = [], []
        # 用底面的外边界环
        eexp = TopExp_Explorer(bf, TopAbs_EDGE)
        concave_ok = True
        while eexp.More():
            e = topods.Edge(eexp.Current())
            rim_edges.append(e)
            # 邻接到 bf 的另一面
            adj = edge2faces.FindFromKey(e)
            # 可能有 1 或 2 个相邻面；我们想要“另一面”
            neighbors = [topods.Face(x) for x in adj if not x.IsSame(bf)]
            if len(neighbors) == 0:
                # 自由边：开放口袋可能性增加；先不否定
                eexp.Next(); continue
            nf = neighbors[0]
            # 要求二面角为“内凹”
            ang, concave = dihedral_and_concavity(e, bf, nf)
            if not concave:
                concave_ok = False
                break
            side_faces.append(nf)
            eexp.Next()
        if not concave_ok or len(side_faces) == 0:
            fexp.Next(); continue

        # 判断闭式/开式（自由边/外连通）
        # 用一个小子体 Compound{底面 + 侧面} 求 FreeBounds
        sa = ShapeAnalysis_FreeBounds()
        # 直接用底面做判断：若有开放自由边，多半是“开式口袋”
        # 这里简单：以是否出现“只邻接 1 个面的 rim edge”为开式判据
        is_closed = True
        for e in rim_edges:
            adj = edge2faces.FindFromKey(e)
            if adj.Extent() < 2:  # 只有底面一侧
                is_closed = False; break

        # 深度估计：沿底面法向，计算边界顶点到底面距离均/最大值
        # 取底面法向
        n = face_normal_at_mid(bf)
        # 底面平面方程 n·(X - X0)=0
        plane_p = s.Plane().Location()
        nx, ny, nz = n.X(), n.Y(), n.Z()
        px, py, pz = plane_p.X(), plane_p.Y(), plane_p.Z()

        def point_plane_dist_signed(P: gp_Pnt):
            return ( (P.X()-px)*nx + (P.Y()-py)*ny + (P.Z()-pz)*nz )

        # 边界顶点距离统计
        dists = []
        for e in rim_edges:
            v1, v2 = TopExp.FirstVertex(e), TopExp.LastVertex(e)
            p1, p2 = BRep_Tool.Pnt(v1), BRep_Tool.Pnt(v2)
            dists += [abs(point_plane_dist_signed(p1)), abs(point_plane_dist_signed(p2))]
        depth = max(dists) if dists else 0.0

        cavities.append(CavityFeat(
            kind="planar_cavity",
            bottom_face=bf,
            depth=depth,
            is_closed=is_closed,
            normal=(nx, ny, nz),
            rim_edges=rim_edges,
            side_faces=side_faces
        ))
        fexp.Next()
    return cavities

# ---------- Edge（锐边）识别 ----------
def detect_edges_for_chamfer(shape, convex=True, thresh_deg: float = 150.0) -> List[EdgeFeat]:
    feats = []
    edge2faces = build_edge2faces(shape)
    keys = edge2faces.Keys()
    for i in range(1, keys.Extent()+1):
        e = topods.Edge(keys.FindKey(i))
        faces = edge2faces.FindFromIndex(i)
        if faces.Extent() < 2:
            continue
        f1, f2 = topods.Face(faces.First()), topods.Face(faces.Last())
        ang, concave = dihedral_and_concavity(e, f1, f2)
        is_convex = not concave
        if ang < thresh_deg and ((convex and is_convex) or ((not convex) and concave)):
            feats.append(EdgeFeat(
                kind="convex_sharp" if is_convex else "concave_sharp",
                edge=e,
                dihedral_deg=ang
            ))
    return feats
