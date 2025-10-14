import vtk
from vtk.util.colors import *

class ModelProcessing:
    def __init__(self, renderer, render_window):
        self.renderer = renderer
        self.render_window = render_window
        
    def smooth_model(self, polydata, iterations=50, relaxation=0.01):
        """平滑模型"""
        smoother = vtk.vtkSmoothPolyDataFilter()
        smoother.SetInputData(polydata)
        smoother.SetNumberOfIterations(iterations)
        smoother.SetRelaxationFactor(relaxation)
        smoother.FeatureEdgeSmoothingOff()
        smoother.BoundarySmoothingOn()
        smoother.Update()
        
        return smoother.GetOutput()
    
    def decimate_model(self, polydata, reduction=0.5):
        """简化模型（减少面片数量）"""
        decimator = vtk.vtkDecimatePro()
        decimator.SetInputData(polydata)
        decimator.SetTargetReduction(reduction)
        decimator.PreserveTopologyOn()
        decimator.Update()
        
        print(f"Reduced from {polydata.GetNumberOfPolys()} to "
              f"{decimator.GetOutput().GetNumberOfPolys()} polygons")
        
        return decimator.GetOutput()
    
    def fill_holes(self, polydata, hole_size=1000):
        """填充孔洞"""
        fill_holes = vtk.vtkFillHolesFilter()
        fill_holes.SetInputData(polydata)
        fill_holes.SetHoleSize(hole_size)
        fill_holes.Update()
        
        return fill_holes.GetOutput()
    
    def compute_normals(self, polydata):
        """计算法向量"""
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(polydata)
        normals.ComputePointNormalsOn()
        normals.ComputeCellNormalsOn()
        normals.SplittingOff()
        normals.Update()
        
        return normals.GetOutput()
    
    def clean_model(self, polydata):
        """清理模型（移除重复点等）"""
        cleaner = vtk.vtkCleanPolyData()
        cleaner.SetInputData(polydata)
        cleaner.Update()
        
        return cleaner.GetOutput()