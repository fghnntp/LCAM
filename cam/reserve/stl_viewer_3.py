#%%
import vtk
from vtk.util.colors import tomato
import os
from vtk_axis_show import  *

class STLViewerWithCornerAxes:
    def __init__(self):
        self.reader = None
        self.mapper = None
        self.actor = None
        self.renderer = vtk.vtkRenderer()
        self.render_window = vtk.vtkRenderWindow()
        self.interactor = vtk.vtkRenderWindowInteractor()
        self.axes_widget = None
        
        self.setup_renderer()
        self.setup_interactor()
        
    def setup_renderer(self):
        """设置渲染器"""
        self.renderer.SetBackground(0.1, 0.1, 0.2)
        self.renderer.GradientBackgroundOn()
        self.renderer.SetBackground2(0.3, 0.3, 0.5)
        
    def setup_interactor(self):
        """设置交互器"""
        self.render_window.AddRenderer(self.renderer)
        self.render_window.SetSize(1200, 800)
        self.render_window.SetWindowName("STL Viewer with Corner Axes")
        
        self.interactor.SetRenderWindow(self.render_window)
        self.interactor_style = vtk.vtkInteractorStyleTrackballCamera()
        self.interactor.SetInteractorStyle(self.interactor_style)
    
    def load_stl(self, file_path):
        """加载STL文件"""
        if not os.path.exists(file_path):
            print(f"错误: 文件 {file_path} 不存在!")
            return False
            
        # 清理之前的actor
        if self.actor:
            self.renderer.RemoveActor(self.actor)
            
        # 创建STL读取器
        self.reader = vtk.vtkSTLReader()
        self.reader.SetFileName(file_path)
        
        # 创建映射器
        self.mapper = vtk.vtkPolyDataMapper()
        self.mapper.SetInputConnection(self.reader.GetOutputPort())
        
        # 创建actor
        self.actor = vtk.vtkActor()
        self.actor.SetMapper(self.mapper)
        self.actor.GetProperty().SetColor(tomato)
        
        # 添加到渲染器
        self.renderer.AddActor(self.actor)
        
        # 重置相机并渲染
        self.renderer.ResetCamera()
        self.render_window.Render()
        
        print(f"成功加载 STL 文件: {file_path}")
        return True
    
    def add_corner_axes(self, style="axes"):
        """
        在左下角添加坐标轴
        style: "axes", "cube", "fixed"
        """
        if style == "axes":
            self.axes_widget = add_axes_bottom_left(
                self.renderer, self.render_window, self.interactor
            )
        elif style == "cube":
            self.axes_widget = add_cube_axes_bottom_left(
                self.renderer, self.render_window, self.interactor
            )
        elif style == "fixed":
            self.axes_actor, self.text_actor = add_fixed_position_axes(
                self.renderer, self.renderer.GetActiveCamera()
            )
        
        print("已在左下角添加坐标轴")
    
    def add_viewport_axes(self):
        """使用视口方法添加坐标轴"""
        self.main_renderer, self.axes_renderer, self.axes_actor = add_axes_using_viewport(
            self.render_window, self.interactor
        )
        
        # 现在需要将STL模型添加到主渲染器而不是原来的渲染器
        if self.actor:
            self.main_renderer.AddActor(self.actor)
            self.renderer.RemoveActor(self.actor)
            self.renderer = self.main_renderer
        
        print("已使用视口方法添加坐标轴")
    
    def start_interaction(self):
        """开始交互"""
        print("\n=== 交互控制 ===")
        print("鼠标控制:")
        print("  - 左键拖动: 旋转模型")
        print("  - 右键拖动: 缩放模型") 
        print("  - 中键拖动: 平移模型")
        print("  - 可以拖动左下角坐标轴进行独立旋转")
        print("  - 按 'q' 退出程序")
        
        self.render_window.Render()
        self.interactor.Start()

# 使用示例
def demo_corner_axes():
    """演示左下角坐标轴"""
    viewer = STLViewerWithCornerAxes()
    
    # 加载STL文件
    stl_file = "../stl/03_design.stl"
    
    # 如果没有STL文件，创建一个测试文件
    if not os.path.exists(stl_file):
        print("创建测试STL文件...")
        create_test_stl()
    
    if viewer.load_stl(stl_file):
        # 方法1: 使用方向标记小部件（推荐）
        viewer.add_corner_axes("axes")
        
        # 方法2: 使用立方体坐标轴
        # viewer.add_corner_axes("cube")
        
        # 方法3: 使用视口方法
        # viewer.add_viewport_axes()
        
        viewer.start_interaction()

def create_test_stl():
    """创建测试STL文件"""
    sphere = vtk.vtkSphereSource()
    sphere.SetRadius(25)
    sphere.SetThetaResolution(50)
    sphere.SetPhiResolution(50)
    
    writer = vtk.vtkSTLWriter()
    writer.SetFileName("example.stl")
    writer.SetInputConnection(sphere.GetOutputPort())
    writer.Write()
    print("已创建测试文件: example.stl")

# 如果上面的方法不工作，使用这个强化的版本
def add_robust_corner_axes(renderer, render_window, interactor):
    """强化的左下角坐标轴方法"""
    
    # 方法1: 尝试使用方向标记小部件
    try:
        axes = vtk.vtkAxesActor()
        axes.SetTotalLength(20, 20, 20)
        
        widget = vtk.vtkOrientationMarkerWidget()
        widget.SetOrientationMarker(axes)
        widget.SetInteractor(interactor)
        widget.SetViewport(0.0, 0.0, 0.15, 0.15)
        widget.SetEnabled(1)
        widget.InteractiveOn()
        
        render_window.Render()
        return widget
    except:
        pass
    
    # 方法2: 如果小部件失败，使用2D文本和线条
    try:
        # 添加2D坐标轴指示器
        text_actor = vtk.vtkTextActor()
        text_actor.SetInput("X Y Z\n←↓→")
        text_actor.GetTextProperty().SetColor(1, 1, 1)
        text_actor.GetTextProperty().SetBackgroundColor(0, 0, 0)
        text_actor.GetTextProperty().SetBackgroundOpacity(0.7)
        text_actor.GetTextProperty().SetFontSize(16)
        text_actor.GetTextProperty().BoldOn()
        text_actor.SetPosition(20, 20)
        
        renderer.AddActor2D(text_actor)
        render_window.Render()
        return text_actor
    except:
        pass
    
    print("警告: 坐标轴小部件创建失败")
    return None

if __name__ == "__main__":
    demo_corner_axes()
# %%
