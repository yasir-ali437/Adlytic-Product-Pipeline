import enum
from enums import GENERAL as gnrl
from memory import Memory
from adlytic_detector_torch import Adlytic_Yolov5_Detector
from helper import Helper as hlp
import yaml as yaml


class GenderYoloV5_Classes(enum.Enum):
    MALE = 0
    FEMALE = 1

class GenderYoloV5DetectorModuleTorch:
    def __init__(self, stream_id):
        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)    
        self._detector = Adlytic_Yolov5_Detector(model_path = hlp.read_model_path_args('gender_detector'))
        self.classid_to_include = [GenderYoloV5_Classes.MALE.value, GenderYoloV5_Classes.FEMALE.value]

    def apply(self,):
        frame = self.data[gnrl.CURRENT_FRAME]
        detections = self._detector.infer(frame)
        filtered_detections = hlp.filter_detections_on_classes(
            detections=detections, 
            classid_to_include= self.classid_to_include
            )
        self.data[gnrl.DETECTIONS] = filtered_detections
        
