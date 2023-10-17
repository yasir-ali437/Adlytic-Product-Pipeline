from enums import GENERAL as gnrl
from memory import Memory
from yolov5_trt_handler import YoloV5v6
import yaml as yaml
#import torch
from helper import Helper as hlp


class PersonYoloV5DetectorModuleTrT:
    def __init__(self, stream_id):
        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)    
        #self._detector = YoloV5v6('person', device = torch.device('cuda:0'), weights = hlp.read_model_path_args('person_detector_trt'))
        self._detector = YoloV5v6('person', device = '0', weights = hlp.read_model_path_args('person_detector_trt'))

    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME]
        detections = self._detector.detect(frame)
        self.data[gnrl.DETECTIONS] = detections