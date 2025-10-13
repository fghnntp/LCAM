import vtk
from vtk.util.colors import *

class ModelAnalysis:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        
    def show_statistics(self, polydata):
        """显示模型统计信息"""
        info = "=== Model Statistics ===\n"
        info += f"Number of Points: {polydata.GetNumberOfPoints()}\n"
        info += f"Number of Cells: {polydata.GetNumberOfCells()}\n"
        info += f"Number of Polys: {polydata.GetNumberOfPolys()}\n"
        
        # 边界框信息
        bounds = polydata.GetBounds()
        info += f"Bounds:\nX({bounds[0]:.2f}, {bounds[1]:.2f})\n"
        info += f"Y({bounds[2]:.2f}, {bounds[3]:.2f})\n"
        info += f"Z({bounds[4]:.2f}, {bounds[5]:.2f})\n"
        
        # 计算尺寸
        width = bounds[1] - bounds[0]
        height = bounds[3] - bounds[2]
        depth = bounds[5] - bounds[4]
        info += f"Dimensions: {width:.2f} x {height:.2f} x {depth:.2f}\n"
        
        # 表面积和体积
        mass_properties = vtk.vtkMassProperties()
        mass_properties.SetInputData(polydata)
        info += f"Surface Area: {mass_properties.GetSurfaceArea():.2f}\n"
        info += f"Volume: {mass_properties.GetVolume():.2f}\n"

        print(info)

        return info
    
    def check_manifold(self, polydata):
        """检查模型是否为流形"""
        feature_edges = vtk.vtkFeatureEdges()
        feature_edges.SetInputData(polydata)
        feature_edges.BoundaryEdgesOn()
        feature_edges.ManifoldEdgesOff()
        feature_edges.NonManifoldEdgesOn()
        feature_edges.FeatureEdgesOff()
        feature_edges.Update()
        
        non_manifold_edges = feature_edges.GetOutput().GetNumberOfCells()
        if non_manifold_edges > 0:
            print(f"Warning: Model has {non_manifold_edges} non-manifold edges")
        else:
            print("Model is manifold")
    
    def find_holes(self, polydata):
        """检测孔洞"""
        feature_edges = vtk.vtkFeatureEdges()
        feature_edges.SetInputData(polydata)
        feature_edges.BoundaryEdgesOn()
        feature_edges.ManifoldEdgesOff()
        feature_edges.NonManifoldEdgesOff()
        feature_edges.FeatureEdgesOff()
        feature_edges.Update()
        
        boundary_edges = feature_edges.GetOutput()
        num_holes = boundary_edges.GetNumberOfCells()
        
        print(f"Number of holes detected: {num_holes}")
        
        # 高亮显示边界边
        if num_holes > 0:
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputData(boundary_edges)
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetColor(1, 0, 0)  # 红色
            actor.GetProperty().SetLineWidth(3)
            
            self.renderer.AddActor(actor)
            self.render_window.Render()
            
        return num_holes
    
    def calculate_curvature(self, polydata):
        """计算曲率"""
        curvature_filter = vtk.vtkCurvatures()
        curvature_filter.SetInputData(polydata)
        curvature_filter.SetCurvatureTypeToGaussian()  # 高斯曲率
        curvature_filter.Update()
        
        curved_polydata = curvature_filter.GetOutput()
        
        # 创建颜色映射
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(curved_polydata)
        mapper.SetScalarRange(curved_polydata.GetPointData().GetScalars().GetRange())
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        
        return actor