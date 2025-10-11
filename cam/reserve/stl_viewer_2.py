# %%
import vtk
from vtk.util.colors import tomato, white, red, blue, green
import os
from vtk_axis_show import add_axes_simple, add_axes_widget_fixed, add_cube_axes, add_custom_axes

class FixedSTLViewer:
    def __init__(self):
        self.reader = None
        self.mapper = None
        self.actor = None
        self.renderer = vtk.vtkRenderer()
        self.render_window = vtk.vtkRenderWindow()
        self.interactor = vtk.vtkRenderWindowInteractor()
        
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
        self.render_window.SetWindowName("VTK STL Viewer with Fixed Axes")
        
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
        
        # 设置材质属性
        self.set_material_properties()
        
        # 添加到渲染器
        self.renderer.AddActor(self.actor)
        
        # 重置相机并渲染
        self.renderer.ResetCamera()
        self.render_window.Render()
        
        print(f"成功加载 STL 文件: {file_path}")
        self.print_model_info()
        
        return True
    
    def set_material_properties(self, color=None, opacity=1.0):
        """设置材质属性"""
        if color is None:
            color = (0.8, 0.8, 0.8)  # 默认灰色
            
        self.actor.GetProperty().SetColor(color)
        self.actor.GetProperty().SetOpacity(opacity)
        self.actor.GetProperty().SetAmbient(0.1)
        self.actor.GetProperty().SetDiffuse(0.7)
        self.actor.GetProperty().SetSpecular(0.4)
        self.actor.GetProperty().SetSpecularPower(20)
    
    def add_axes_reliable(self, method="simple"):
        """
        可靠的坐标轴显示方法
        method: "simple", "widget", "cube", "custom"
        """
        if method == "simple":
            return add_axes_simple(self.renderer)
        elif method == "widget":
            return add_axes_widget_fixed(self.renderer, self.render_window, self.interactor)
        elif method == "cube":
            return add_cube_axes(self.renderer, self.mapper)
        elif method == "custom":
            return add_custom_axes(self.renderer)
        else:
            return add_axes_simple(self.renderer)  # 默认方法
    
    def add_floor(self, size=200):
        """添加地板平面"""
        plane_source = vtk.vtkPlaneSource()
        plane_source.SetOrigin(-size, -size, 0)
        plane_source.SetPoint1(size, -size, 0)
        plane_source.SetPoint2(-size, size, 0)
        
        plane_mapper = vtk.vtkPolyDataMapper()
        plane_mapper.SetInputConnection(plane_source.GetOutputPort())
        
        plane_actor = vtk.vtkActor()
        plane_actor.SetMapper(plane_mapper)
        plane_actor.GetProperty().SetColor(0.3, 0.3, 0.3)
        plane_actor.GetProperty().SetOpacity(0.3)
        
        self.renderer.AddActor(plane_actor)
        return plane_actor
    
    def print_model_info(self):
        """打印模型信息"""
        self.reader.Update()
        polydata = self.reader.GetOutput()
        
        print("\n=== 模型信息 ===")
        print(f"顶点数量: {polydata.GetNumberOfPoints()}")
        print(f"面片数量: {polydata.GetNumberOfPolys()}")
        
        bounds = polydata.GetBounds()
        print(f"边界框:")
        print(f"  X: {bounds[0]:.2f} 到 {bounds[1]:.2f}")
        print(f"  Y: {bounds[2]:.2f} 到 {bounds[3]:.2f}") 
        print(f"  Z: {bounds[4]:.2f} 到 {bounds[5]:.2f}")
        
        width = bounds[1] - bounds[0]
        height = bounds[3] - bounds[2]
        depth = bounds[5] - bounds[4]
        print(f"尺寸: {width:.2f} x {height:.2f} x {depth:.2f}")
    
    def start_interaction(self):
        """开始交互"""
        print("\n=== 交互控制 ===")
        print("鼠标控制:")
        print("  - 左键拖动: 旋转模型")
        print("  - 右键拖动: 缩放模型") 
        print("  - 中键拖动: 平移模型")
        print("  - 滚轮: 缩放")
        print("  - 按 'q' 退出程序")
        
        self.render_window.Render()
        self.interactor.Start()

# 使用示例
def demo_fixed_viewer():
    """修复版查看器演示"""
    viewer = FixedSTLViewer()
    
    # 加载STL文件
    stl_file = "../stl/03_design.stl"  # 替换为你的STL文件路径
    
    # 如果没有STL文件，创建一个测试文件
    if not os.path.exists(stl_file):
        print("创建测试STL文件...")
        create_test_stl()
    
    if not viewer.load_stl(stl_file):
        return
    
    # 添加坐标轴 - 选择其中一种方法
    print("添加坐标轴...")
    viewer.add_axes_reliable("cube")  # 使用简单方法
    
    # 添加地板
    viewer.add_floor()
    
    # 开始交互
    viewer.start_interaction()

def create_test_stl():
    """创建测试STL文件"""
    cube = vtk.vtkCubeSource()
    cube.SetXLength(30)
    cube.SetYLength(20)
    cube.SetZLength(10)
    cube.Update()
    
    writer = vtk.vtkSTLWriter()
    writer.SetFileName("example.stl")
    writer.SetInputConnection(cube.GetOutputPort())
    writer.Write()
    print("已创建测试文件: example.stl")

if __name__ == "__main__":
    demo_fixed_viewer()
# %%
