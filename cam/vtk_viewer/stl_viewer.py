import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QSplitter, QTreeWidget, QTreeWidgetItem,
                             QListWidget, QListWidgetItem, QTabWidget, QPushButton,
                             QToolBar, QAction, QFileDialog, QMessageBox, QLabel,
                             QStatusBar, QDockWidget, QMenu, QMenuBar, QSlider,
                             QFrame, QColorDialog, QCheckBox, QGroupBox)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QPalette, QColor
import vtk
from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from vtk.util.colors import *
from vtk_viewer.vtk_axis_show import *

from vtk_viewer.advanced_rendering import AdvancedRendering
from vtk_viewer.measurement_tools import MeasurementTools
from vtk_viewer.model_analysis import ModelAnalysis
from vtk_viewer.model_processing import ModelProcessing
from vtk_viewer.visualization_enhancements import VisualizationEnhancements

class STLViewer3D(QWidget):
    """3D STL 查看器组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.renderer = vtk.vtkRenderer()
        self.render_window = vtk.vtkRenderWindow()
        self.interactor = None
        self.current_actors = {}
        self.current_file = None
        self.axes_widget = None

        self.reader = None
        self.mapper = None
        self.actor = None
        self.polydata = None

        self.cl_data = None

        self.center_axes_widget = []

        self.measurement_tools = MeasurementTools(self.renderer, self.render_window)
        self.analysis_tools = ModelAnalysis(self.renderer, self.render_window)
        self.visualization_enhancements = VisualizationEnhancements(self.renderer, self.render_window)
        self.processing_tools = ModelProcessing(self.renderer, self.render_window)
        self.rendering_tools = AdvancedRendering(self.renderer, self.render_window)
        
        self.setup_ui()
        self.setup_renderer()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建VTK渲染窗口
        self.vtk_widget = QVTKRenderWindowInteractor(self)
        self.render_window = self.vtk_widget.GetRenderWindow()
        self.render_window.AddRenderer(self.renderer)
        
        self.interactor = self.render_window.GetInteractor()
        self.interactor.SetInteractorStyle(vtk.vtkInteractorStyleTrackballCamera())
        
        layout.addWidget(self.vtk_widget)
    
    def setup_renderer(self):
        """设置渲染器"""
        self.renderer.SetBackground(0.1, 0.1, 0.2)
        self.renderer.GradientBackgroundOn()
        self.renderer.SetBackground2(0.3, 0.3, 0.5)
        
        self.render_window.Render()
    
    def load_stl_file(self, file_path):
        """加载STL文件"""
        if not os.path.exists(file_path):
            QMessageBox.warning(self, "错误", f"文件不存在: {file_path}")
            return False
        
        try:
            # 清除之前的模型
            self.clear_scene()
            
            # 读取STL文件
            self.reader = vtk.vtkSTLReader()
            self.reader.SetFileName(file_path)
            self.reader.Update()

            # 创建映射器和演员
            self.mapper = vtk.vtkPolyDataMapper()
            self.polydata = self.reader.GetOutput()
            self.mapper.SetInputData(self.polydata)

            self.actor = vtk.vtkActor()
            self.actor.SetMapper(self.mapper)
            self.actor.GetProperty().SetColor(0.8, 0.8, 0.9)
            self.actor.GetProperty().SetSpecular(0.5)
            self.actor.GetProperty().SetSpecularPower(30)

            # 添加到场景
            self.renderer.AddActor(self.actor)
            self.current_actors['main'] = self.actor
            self.current_file = file_path

            self.add_corner_axes()
            self.set_view_isometric()
            
            return True
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载STL文件失败: {str(e)}")
            return False

    def load_cl_points(self, cl_points):
        """加载CL点"""
        try:
            point_polydata = vtk.vtkPolyData()
            points = vtk.vtkPoints()
            cellArr = vtk.vtkCellArray()

            n=0
            for p in cl_points:
                vert = vtk.vtkVertex()
                points.InsertNextPoint(p.x, p.y, p.z)
                vert.GetPointIds().SetId(0,n)
                cellArr.InsertNextCell( vert )
                n=n+1

            polydata= vtk.vtkPolyData()
            polydata.SetPoints(points)
            polydata.SetVerts( cellArr )

            polydata.Modified()

            # 创建Mapper
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputData(polydata)
            
            # 创建Actor
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetPointSize(2)
            actor.GetProperty().SetColor(1,0,0)  # 红色
            self.renderer.AddActor(actor)

            self.render_window.Render()
            
            return True
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载CL点失败: {str(e)}")
            return False
    
    def clear_scene(self):
        """清除场景"""
        if self.actor:
            self.renderer.RemoveActor(self.actor)
        
        for value in self.current_actors.values():
            self.renderer.RemoveActor(value)
        self.current_actors.clear()
        self.current_file = None
        self.render_window.Render()
    
    def set_background_color(self, color):
        """设置背景颜色"""
        self.renderer.SetBackground(color.redF(), color.greenF(), color.blueF())
        self.render_window.Render()
    
    def set_model_color(self, color):
        """设置模型颜色"""
        for actor in self.current_actors.values():
            actor.GetProperty().SetColor(color.redF(), color.greenF(), color.blueF())
        self.render_window.Render()
    
    def set_wireframe_mode(self, enabled):
        """设置线框模式"""
        for actor in self.current_actors.values():
            if enabled:
                actor.GetProperty().SetRepresentationToWireframe()
            else:
                actor.GetProperty().SetRepresentationToSurface()
        self.render_window.Render()
    
    def set_transparency(self, value):
        """设置透明度"""
        opacity = value / 100.0
        for actor in self.current_actors.values():
            actor.GetProperty().SetOpacity(opacity)
        self.render_window.Render()

    def add_corner_axes(self, style="axes"):
        """
        在左下角添加坐标轴
        style: "axes", "cube"
        """
        if style == "axes":
            self.axes_widget = add_axes_bottom_left(
                self.renderer, self.render_window, self.interactor
            )
        elif style == "cube":
            self.axes_widget = add_cube_axes_bottom_left(
                self.renderer, self.render_window, self.interactor
            )
        

    def add_axes_center(self, method="custom"):
        """
        可靠的坐标轴显示方法
        method: "simple", "widget", "cube", "custom"
        """
        if method == "simple":
            self.center_axes_widget = add_axes_simple(self.renderer)
        elif method == "widget":
            self.center_axes_widget = add_axes_widget_fixed(self.renderer, self.render_window, self.interactor)
        elif method == "cube":
            self.center_axes_widget = add_cube_axes(self.renderer, self.mapper)
        elif method == "custom":
            self.center_axes_widget = add_custom_axes(self.renderer)
        else:
            self.center_axes_widget = add_axes_simple(self.renderer)

    def show_axes_widget(self):
        if self.axes_widget is None:
            return
        self.axes_widget.SetEnabled(1)
        self.interactor.Render()

    def hide_axes_widget(self):
        if self.axes_widget is None:
            return
        self.axes_widget.SetEnabled(0)
        self.interactor.Render()

    def toggle_axes_widget(self):
        if self.axes_widget is None:
            return
        if self.axes_widget.GetEnabled():
            self.axes_widget.SetEnabled(0)
        else:
            self.axes_widget.SetEnabled(1)
        self.interactor.Render()

    def show_center_axes_widget(self):
        if self.axes_widget is None:
            return
        
        if len(self.center_axes_widget) == 0:
            self.add_axes_center()
            self.interactor.Render()

    def hide_center_axes_widget(self):
        if self.axes_widget is None:
            return
        for actor in self.center_axes_widget:
            self.renderer.RemoveActor(actor)

        self.center_axes_widget.clear()
        self.interactor.Render()

    def set_view_xy(self,):
        """设置XY平面视图（俯视图）"""
        camera = self.renderer.GetActiveCamera()
        camera.SetPosition(0, 0, 1)    # 在Z轴正上方
        camera.SetFocalPoint(0, 0, 0)  # 看向原点
        camera.SetViewUp(0, 1, 0)      # Y轴向上
        self.renderer.ResetCamera()
        self.render_window.Render()

    def set_view_xz(self):
        """设置XZ平面视图（前视图）"""
        camera = self.renderer.GetActiveCamera()
        camera.SetPosition(0, 1, 0)    # 在Y轴正前方
        camera.SetFocalPoint(0, 0, 0)  # 看向原点
        camera.SetViewUp(0, 0, 1)      # Z轴向上
        self.renderer.ResetCamera()
        self.render_window.Render()

    def set_view_yz(self):
        """设置YZ平面视图（右视图）"""
        camera = self.renderer.GetActiveCamera()
        camera.SetPosition(1, 0, 0)    # 在X轴正右方
        camera.SetFocalPoint(0, 0, 0)  # 看向原点
        camera.SetViewUp(0, 0, 1)      # Z轴向上
        self.renderer.ResetCamera()
        self.render_window.Render()

    def set_view_isometric(self):
        """设置等轴测视图"""
        camera = self.renderer.GetActiveCamera()
        camera.SetPosition(1, 1, 1)    # 等轴测位置
        camera.SetFocalPoint(0, 0, 0)  # 看向原点
        camera.SetViewUp(0, 0, 1)      # Z轴向上
        self.renderer.ResetCamera()
        self.render_window.Render()

    def update_model_display(self, new_polydata):
        """更新模型显示"""
        if self.actor:
            self.renderer.RemoveActor(self.actor)
            self.current_actors.pop('main', None)
        
        self.polydata = new_polydata
        self.mapper.SetInputData(self.polydata)
        
        self.actor = vtk.vtkActor()
        self.actor.SetMapper(self.mapper)
        self.actor.GetProperty().SetColor(0.8, 0.8, 0.9)
        
        self.renderer.AddActor(self.actor)
        self.current_actors['main'] = self.actor
        
        self.render_window.Render()

    def get_model_statistics(self):
        """获取模型统计信息"""
        if self.polydata:
            return self.analysis_tools.show_statistics(self.polydata)
        return "No model loaded."

    def smooth_model(self):
        """平滑模型"""
        if self.polydata:
            self.polydata = self.processing_tools.smooth_model(self.polydata)
            self.update_model_display(self.polydata)

    def decimate_model(self):
        """简化模型"""
        if self.polydata:
            self.polydata = self.processing_tools.decimate_model(self.polydata)
            self.update_model_display(self.polydata)
        
    def fill_holes(self):
        """填补孔洞"""
        if self.polydata:
            self.polydata = self.processing_tools.fill_holes(self.polydata)
            self.update_model_display(self.polydata)
    
    def clean_model(self):
        """清理模型"""
        if self.polydata:
            self.polydata = self.processing_tools.clean_model(self.polydata)
            self.update_model_display(self.polydata)

    def create_outline(self):
        """创建模型轮廓"""
        print("Creating outline...")
        if self.polydata:
            outline_actor = self.rendering_tools.create_outline(self.polydata)
            self.current_actors['outline'] = outline_actor
            self.render_window.Render()

    def remove_outline(self):
        """移除模型轮廓"""
        print("Removing outline...")
        outline_actor = self.current_actors.pop('outline', None)
        if outline_actor:
            self.renderer.RemoveActor(outline_actor)
            self.render_window.Render()

    def tool_path_generation(self, toolpath_data, postprocessor_data):
        """刀路生成"""
        print("Starting tool path generation...")
        from cam_lib.cam_processor import CAMProcessor
        process = CAMProcessor()
        self.cl_poly = process.load_stl_file(self.current_file)
        process.set_cutter("ball", 10, 10)
        print("tool and stl loaded.")
        process.generate_cl_points_grid(-100, 100, -100, 100, -20, 0.3, 0.3)
        print("tool grid generation completed.")
        self.cl_data = process.calculate_toolpaths()
        

        points = vtk.vtkPoints()
        cellArr = vtk.vtkCellArray()
        #Colors = vtk.vtkUnsignedCharArray()
        #Colors.SetNumberOfComponents(3)
        #Colors.SetName("Colors")

        n=0
        for p in self.cl_data:
            vert = vtk.vtkVertex()
            points.InsertNextPoint(p.x, p.y, p.z)
            vert.GetPointIds().SetId(0,n)
            cellArr.InsertNextCell( vert )
            #col = clColor(p.cc())
            #Colors.InsertNextTuple3( float(255)*col[0], float(255)*col[1], float(255)*col[2] )
            n=n+1

        polydata= vtk.vtkPolyData()
        polydata.SetPoints(points)
        polydata.SetVerts( cellArr )
        #polydata.GetPointData().SetScalars(Colors)

        polydata.Modified()
        #polydata.Update() # https://www.vtk.org/Wiki/VTK/VTK_6_Migration/Removal_of_Update
        # mapper = vtk.vtkPolyDataMapper()
        # mapper.SetInputData()
        # self.SetMapper(self.mapper)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(polydata)
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        self.renderer.AddActor(actor)
        self.current_actors['toolpath'] = actor

        print("Tool path rendering completed.")
        #self.SetColor(color)
    
    def generate_nc_code(self, filename):
        """生成NC代码"""
        if self.cl_data is None:
            print("No CL data available for NC code generation.")
            return False
        
        print(f"Generating NC code to {filename}...")
        from cam_lib.post_processor import PostProcessor
        post = PostProcessor(self.cl_data, output_file=filename)
        success = post.generate_nc_code(feed_rate=200, plunge_rate=100, safe_height=5)
        if success:
            print(f"NC code generated successfully: {filename}")
        else:
            print("Failed to generate NC code.")
        return success

    def create_cube_workpiece(self):
        """创建立方体工件"""

        outline = vtk.vtkOutlineFilter()
        outline.SetInputData(self.polydata)
        
        outline_mapper = vtk.vtkPolyDataMapper()
        outline_mapper.SetInputConnection(outline.GetOutputPort())
        
        outline_actor = vtk.vtkActor()
        outline_actor.SetMapper(outline_mapper)
        outline_actor.GetProperty().SetColor(1, 1, 1)
        outline_actor.GetProperty().SetLineWidth(2)
        
        self.renderer.AddActor(outline_actor)


        self.update_status("创建工件...")
        
        # 创建立方体
        cube = vtk.vtkCubeSource()
        cube.SetXLength(100)
        cube.SetYLength(100)
        cube.SetZLength(50)
        cube.Update()
        
        self.workpiece_data = cube.GetOutput()
        self.original_workpiece = self.workpiece_data
        
        # 创建mapper和actor
        workpiece_mapper = vtk.vtkPolyDataMapper()
        workpiece_mapper.SetInputData(self.workpiece_data)
        
        self.workpiece_actor = vtk.vtkActor()
        self.workpiece_actor.SetMapper(workpiece_mapper)
        self.workpiece_actor.GetProperty().SetColor(0.8, 0.8, 0.9)
        self.workpiece_actor.GetProperty().SetOpacity(0.8)
        
        self.renderer.AddActor(self.workpiece_actor)
        
        # 创建刀具几何
        self.update_tool_geometry()
        
        # 启用按钮
        self.start_btn.setEnabled(True)
        self.single_cut_btn.setEnabled(True)
        self.reset_btn.setEnabled(True)
        
        self.update_volume_display()
        self.render_window.Render()
        self.update_status("工件创建完成")

    def vtk_control(self, key):
        """设置键盘控制"""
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
        

        
