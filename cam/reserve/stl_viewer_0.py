#%%
import vtk
from vtk.util.colors import tomato

def read_and_display_stl_basic(stl_file_path):
    """
    基础STL文件读取和显示函数
    """
    # 1. 创建STL读取器
    reader = vtk.vtkSTLReader()
    reader.SetFileName(stl_file_path)
    
    # 2. 创建映射器（Mapper）
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(reader.GetOutputPort())
    
    # 3. 创建演员（Actor）
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(tomato)  # 设置颜色
    actor.GetProperty().SetOpacity(1.0)   # 设置不透明度
    
    # 4. 创建渲染器（Renderer）
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.2, 0.4)  # 设置背景颜色
    renderer.AddActor(actor)
    
    # 5. 创建渲染窗口（RenderWindow）
    render_window = vtk.vtkRenderWindow()
    render_window.SetWindowName("VTK STL Viewer - Basic")
    render_window.SetSize(800, 600)
    render_window.AddRenderer(renderer)
    
    # 6. 创建交互器（Interactor）
    interactor = vtk.vtkRenderWindowInteractor()
    interactor.SetRenderWindow(render_window)
    
    # 7. 初始化相机并开始渲染
    renderer.ResetCamera()
    render_window.Render()
    
    # 8. 开始交互
    print("使用鼠标进行交互:")
    print("- 左键: 旋转")
    print("- 右键: 缩放") 
    print("- 中键: 平移")
    print("- 按 'q' 退出")
    
    interactor.Start()

# 使用示例
if __name__ == "__main__":
    stl_file = "../stl/mount_rush.stl"  # 替换为你的STL文件路径
    read_and_display_stl_basic(stl_file)
# %%
