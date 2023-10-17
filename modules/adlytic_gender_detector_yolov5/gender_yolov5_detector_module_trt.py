from enums import GENERAL as gnrl
from memory import Memory
from yolov5_trt_handler import YoloV5v6
#from yolov5_trt_handler_gpu import YOLOV5_TRT_Handler
import yaml as yaml
#import torch
from helper import Helper as hlp


class GenderYoloV5DetectorModuleTrT:
    def __init__(self, stream_id):
        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)    
        #self._detector = YoloV5v6('gender', device = torch.device('cuda:0'), weights = hlp.read_model_path_args('gender_detector_trt'))
        self._detector = YoloV5v6('gender', device = '0', weights = hlp.read_model_path_args('gender_detector_trt'))
        #self._detector = YOLOV5_TRT_Handler(weights = hlp.read_model_path_args('gender_detector_trt'))

    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME]
        detections = self._detector.detect(frame)
        self.data[gnrl.DETECTIONS] = detections