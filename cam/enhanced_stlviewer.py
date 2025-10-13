# %%
import vtk
from vtk.util.colors import *
import os

from cam.stl_tools.advanced_rendering import AdvancedRendering
from cam.stl_tools.measurement_tools import MeasurementTools
from cam.stl_tools.model_analysis import ModelAnalysis
from cam.stl_tools.model_processing import ModelProcessing
from cam.stl_tools.visualization_enhancements import VisualizationEnhancements

class EnhancedSTLViewer:
    def __init__(self):
        self.renderer = vtk.vtkRenderer()
        self.render_window = vtk.vtkRenderWindow()
        self.interactor = vtk.vtkRenderWindowInteractor()
        
        self.reader = None
        self.mapper = None
        self.actor = None
        self.polydata = None
        
        # 初始化功能模块
        self.measurement_tools = MeasurementTools(self.renderer, self.render_window)
        self.analysis_tools = ModelAnalysis(self.renderer, self.render_window)
        self.visualization_enhancements = VisualizationEnhancements(self.renderer, self.render_window)
        self.processing_tools = ModelProcessing(self.renderer, self.render_window)
        self.rendering_tools = AdvancedRendering(self.renderer, self.render_window)
        
        self.setup_ui()
    
    def setup_ui(self):
        """设置用户界面"""
        self.renderer.SetBackground(0.1, 0.1, 0.2)
        self.renderer.GradientBackgroundOn()
        self.renderer.SetBackground2(0.3, 0.3, 0.5)
        
        self.render_window.AddRenderer(self.renderer)
        self.render_window.SetSize(1400, 900)
        self.render_window.SetWindowName("Enhanced STL Viewer")
        
        self.interactor.SetRenderWindow(self.render_window)
        
        # 设置交互样式
        style = vtk.vtkInteractorStyleTrackballCamera()
        self.interactor.SetInteractorStyle(style)
        
        # 绑定键盘事件
        self.setup_keyboard_controls()
    
    def setup_keyboard_controls(self):
        """设置键盘控制"""
        def key_press(obj, event):
            key = obj.GetKeySym()
            
            if key == 's':  # 显示统计信息
                if self.polydata:
                    self.analysis_tools.show_statistics(self.polydata)
            
            elif key == 'h':  # 检测孔洞
                if self.polydata:
                    self.analysis_tools.find_holes(self.polydata)
            
            elif key == 'm':  # 检查流形
                if self.polydata:
                    self.analysis_tools.check_manifold(self.polydata)
            
            elif key == 'd':  # 简化模型
                if self.polydata:
                    self.polydata = self.processing_tools.decimate_model(self.polydata, 0.5)
                    self.update_model_display(self.polydata)
            
            elif key == 'o':  # 显示轮廓
                if self.polydata:
                    self.rendering_tools.create_outline(self.polydata)
            
            elif key == 't':  # 切换透明度
                if self.actor:
                    current_opacity = self.actor.GetProperty().GetOpacity()
                    new_opacity = 0.3 if current_opacity > 0.5 else 1.0
                    self.rendering_tools.set_transparency(self.actor, new_opacity)
            
            elif key == 'c':  # 清除测量
                self.measurement_tools.clear_measurements()
            
            elif key == 'q':  # 退出
                obj.GetRenderWindow().Finalize()
                obj.TerminateApp()
        
        self.interactor.AddObserver("KeyPressEvent", key_press)
    
    def load_stl(self, file_path):
        """加载STL文件"""
        self.reader = vtk.vtkSTLReader()
        self.reader.SetFileName(file_path)
        self.reader.Update()
        
        self.polydata = self.reader.GetOutput()
        
        # 清理和计算法向量
        self.polydata = self.processing_tools.clean_model(self.polydata)
        self.polydata = self.processing_tools.compute_normals(self.polydata)
        
        # 创建映射器和actor
        self.mapper = vtk.vtkPolyDataMapper()
        self.mapper.SetInputData(self.polydata)
        
        self.actor = vtk.vtkActor()
        self.actor.SetMapper(self.mapper)
        self.actor.GetProperty().SetColor(0.8, 0.8, 0.9)
        self.actor.GetProperty().SetSpecular(0.5)
        self.actor.GetProperty().SetSpecularPower(30)
        
        self.renderer.AddActor(self.actor)
        self.renderer.ResetCamera()
        
        print(f"Loaded STL: {file_path}")
        self.analysis_tools.show_statistics(self.polydata)
    
    def update_model_display(self, new_polydata):
        """更新模型显示"""
        if self.actor:
            self.renderer.RemoveActor(self.actor)
        
        self.polydata = new_polydata
        self.mapper.SetInputData(self.polydata)
        
        self.actor = vtk.vtkActor()
        self.actor.SetMapper(self.mapper)
        self.actor.GetProperty().SetColor(0.8, 0.8, 0.9)
        
        self.renderer.AddActor(self.actor)
        self.render_window.Render()
    
    def start(self):
        """启动查看器"""
        self.render_window.Render()
        
        print("\n=== Enhanced STL Viewer Controls ===")
        print("S - Show model statistics")
        print("H - Detect holes in model")
        print("M - Check manifold")
        print("D - Decimate model (reduce polygons)")
        print("O - Show outline/bounding box")
        print("T - Toggle transparency")
        print("C - Clear measurements")
        print("Q - Quit application")
        print("=====================================")
        
        self.interactor.Start()

# 使用示例
def main():
    viewer = EnhancedSTLViewer()
    viewer.load_stl("../stl/03_design.stl")  # 替换为你的STL文件
    viewer.start()

if __name__ == "__main__":
    main()
# %%
