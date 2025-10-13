import vtk
import time
from typing import List, Tuple, Optional
import numpy as np
from opencamlib import ocl, pyocl, camvtk

class CAMProcessor():
    """OpenCAMLib CAM处理器基类"""
    def __init__(self):
        self.stl_surface = None
        self.cutter = None
        self.batch_drop_cutter = None
        self.cl_points = []

    def version(self):
        print(ocl.version())
        return ocl.version()
        
    def load_stl_file(self, file_path: str) -> bool:
        """加载STL文件"""
        try:
            stl = camvtk.STLSurf(file_path)
            polydata = stl.src.GetOutput()
            self.stl_surface = ocl.STLSurf()
            camvtk.vtkPolyData2OCLSTL(polydata, self.stl_surface)
            return True
        except Exception as e:
            print(f"加载STL文件失败: {e}")
            return False
    
    def load_stl_from_vtk_polydata(self, polydata: vtk.vtkPolyData) -> bool:
        """从VTK PolyData加载STL"""
        try:
            self.stl_surface = ocl.STLSurf()
            camvtk.vtkPolyData2OCLSTL(polydata, self.stl_surface)
            return True
        except Exception as e:
            print(f"从VTK数据加载STL失败: {e}")
            return False

    def set_cutter(self, cutter_type: str, diameter: float, length: float, **kwargs) -> bool:
        """设置刀具"""
        try:
            if cutter_type.lower() == "ball":
                self.cutter = ocl.BallCutter(diameter, length)
            elif cutter_type.lower() == "flat":
                # 平底刀
                self.cutter = ocl.CylCutter(diameter, length)
            elif cutter_type.lower() == "bullnose":
                corner_radius = kwargs.get('corner_radius', 1.0)
                self.cutter = ocl.BullCutter(diameter, corner_radius, length)
            else:
                raise ValueError(f"不支持的刀具类型: {cutter_type}")
            
            print(f"刀具设置: {self.cutter}")
            return True
            
        except Exception as e:
            print(f"设置刀具失败: {e}")
            return False
    
    def generate_cl_points_grid(self, minx, maxx, miny, maxy, z, step_x, step_y):
        """生成网格状CL点"""
        print(f"生成网格点: X({minx}, {maxx}, step={step_x}), Y({miny}, {maxy}, step={step_y}), Z={z}")

        cl_points = pyocl.CLPointGrid(minx, step_x, maxx, miny, step_y, maxy, z)
        self.cl_points = cl_points
        return cl_points
    
    def generate_cl_points_custom(self, points: List[Tuple[float, float, float]]) -> List[ocl.CLPoint]:
        """生成自定义CL点"""
        self.cl_points = [ocl.CLPoint(x, y, z) for x, y, z in points]
        return self.cl_points
    
    def calculate_toolpaths(self) -> Tuple[List[ocl.CLPoint], float]:
        """计算刀具路径"""
        if not all([self.stl_surface, self.cutter, self.cl_points]):
            raise ValueError("请先设置STL模型、刀具和CL点")
        
        self.batch_drop_cutter = ocl.BatchDropCutter()
        self.batch_drop_cutter.setSTL(self.stl_surface)
        self.batch_drop_cutter.setCutter(self.cutter)
        
        # 添加CL点
        for point in self.cl_points:
            self.batch_drop_cutter.appendPoint(point)
        
        # 执行计算
        start_time = time.time()
        self.batch_drop_cutter.run()
        end_time = time.time()
        
        calc_time = end_time - start_time
        result_points = self.batch_drop_cutter.getCLPoints()
        
        print(f"刀具路径计算完成，耗时: {calc_time:.2f} 秒")
        return result_points, calc_time
    
    def get_bounds_from_polydata(self, polydata: vtk.vtkPolyData, margin: float = 5.0) -> Tuple:
        """从PolyData获取边界"""
        bounds = polydata.GetBounds()
        minx, maxx, miny, maxy, minz, maxz = bounds
        return (minx - margin, maxx + margin, miny - margin, maxy + margin, minz)