import cv2
import numpy as np
import os

from yolov5.utils.augmentations import letterbox
#from yolov5.utils.torch_utils import select_device
from yolov5.utils.general import scale_boxes
from helper import Helper as hlp

import pycuda.autoinit
import tensorrt as trt

import pycuda.driver as cuda

from cvu.postprocess.nms.yolov5 import non_max_suppression_np

gpu = '0'
os.environ['CUDA_VISIBLE_DEVICES'] = gpu

class HostDeviceMem(object):
    def __init__(self, host_mem, device_mem):
        # cuda.init()
        self.host = host_mem
        self.device = device_mem

    def __str__(self):
        return "Host:\n" + str(self.host) + "\nDevice:\n" + str(self.device)

    def __repr__(self):
        return self.__str__()

class YoloV5v6():
    def __init__(self, detector, device, weights):

        self.img_size = hlp.read_skill_args('yolov5')['img_size']
        self.device = device
        self.stride = 32
        self.conf_thres = hlp.read_skill_args('yolov5')['conf_thres']
        self.iou_thres = hlp.read_skill_args('yolov5')['iou_thres']
        self.classes = None
        self.agnostic_nms = False
        self.max_det = 1000
        self.model = None

        if detector == "gender":
            self.names = {0: "male", 1: "female"}
        elif detector == "person":
            self.names = {0: "person"}

        max_batch_size=1
        self.dtype=np.float16
        self.engine_path = weights
        self.logger = trt.Logger(trt.Logger.INFO)
        self.engine = self.load_engine(self.logger, self.engine_path)
        self.max_batch_size = max_batch_size
        self.inputs, self.outputs, self.bindings, self.stream = self.allocate_buffers()
        self.context = self.engine.create_execution_context()

    @staticmethod
    def load_engine(logger, engine_path):     
        with open(engine_path, 'rb') as engine_file:
            with trt.Runtime(logger) as runtime:
                engine = runtime.deserialize_cuda_engine(engine_file.read())
        return engine
    
    def xywh2xyxy(self, xywh):
        xyxy = np.empty(4)
        xyxy[0] = abs(round(xywh[0] - xywh[2] / 2))
        xyxy[1] = abs(round(xywh[1] - xywh[3] / 2))
        xyxy[2] = abs(round(xywh[0] + xywh[2] / 2))
        xyxy[3] = abs(round(xywh[1] + xywh[3] / 2))
        return xyxy
    
    def allocate_buffers(self):
        
        inputs = []
        outputs = []
        bindings = []
        stream = cuda.Stream()
        
        for binding in self.engine:
            size = trt.volume(self.engine.get_binding_shape(binding)) * self.max_batch_size
            host_mem = cuda.pagelocked_empty(size, self.dtype)
            device_mem = cuda.mem_alloc(host_mem.nbytes)
            
            bindings.append(int(device_mem))

            if self.engine.binding_is_input(binding):
                inputs.append(HostDeviceMem(host_mem, device_mem))
            else:
                outputs.append(HostDeviceMem(host_mem, device_mem))
        
        return inputs, outputs, bindings, stream

    def preprocess(self, img0):
     
        img = letterbox(img0, self.img_size, stride=32, auto=False)[0]

        img = img[:, :, ::-1].transpose(2, 0, 1)  # BGR to RGB, to 3x416x416
        img = np.ascontiguousarray(img)

        return img

    def process_detections(self, detections):
        processed_detections = []
        for detection in detections:
            tlbr = detection[:4]
            class_id= detection[4]
            score = detection[5]

            #tlbr = self.to_tlbr(tlwh)
            tlbr = np.append(tlbr, score)
            tlbr = np.append(tlbr, class_id)
            processed_detections.append(tlbr)

        processed_detections = np.array(processed_detections)
        return processed_detections

    def detect(self, frame):
        """
            This function take a frame and infers on that single image
            Returns an object detection results object.
        """
        batch_size = 1
   
        im0 = frame.copy()

        image = self.preprocess(im0)
        img = image

        img = img.astype(np.float16)
        img /= 255.0  # 0 - 255 to 0.0 - 1.0
    
        if len(img.shape) == 3:
            img = img[None]  # expand for batch dim

        # Inference
        x = img
        x = x.astype(self.dtype)
        
        np.copyto(self.inputs[0].host,x.ravel())
        
        for inp in self.inputs:
            cuda.memcpy_htod_async(inp.device, inp.host, self.stream)
        # batch_size=batch_size for execute_sync

        self.context.execute_async_v2(bindings=self.bindings, stream_handle=self.stream.handle)

        for out in self.outputs:
            cuda.memcpy_dtoh_async(out.host, out.device, self.stream) 
            
        self.stream.synchronize()
    
        pred = [out.host.reshape(batch_size,-1) for out in self.outputs]

        pred = pred[0].reshape((1,-1,len(self.names)+5))
        pred = non_max_suppression_np(pred)

        det = pred[0]

        if len(det):
            det[:, :4] = scale_boxes(img.shape[2:], det[:, :4], im0.shape).round()
            det=[de for de in det if de[4]>self.conf_thres]
        
        return det
   
    def visualize(self, pred, img0):
        # Process predictions
        #det = pred[0]

        color=(0,255,0)

        '''
        if len(det):
            p1, p2 = (int(det[0]), int(det[1])), (int(det[2]), int(det[3]))
            cls = int(det[5])

            cv2.rectangle(img0, p1, p2, color, 1)
            cv2.putText(img0, str(cls), (p1[0], p1[1] - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)
        
        return img0
        '''
        
        if len(pred):
            for det in pred:
                #xyxy = np.array(xyxy, dtype=np.int32)
                #print(det)
                box = det[:4]
                p1, p2 = (int(box[0]), int(box[1])), (int(box[2]), int(box[3]))
                cv2.rectangle(img0, p1, p2, color, thickness=2, lineType=cv2.LINE_AA)
        return img0
        

if __name__ == "__main__":
    engine_path = './weights/yolov5s-kd-v5x-crowdhuman-adlytic-gender-22-Feb-2022-640.engine'
    handler = YoloV5v6('gender', '0', engine_path)
    #print("Model: ", model)
    image = "./tag.jpg"

    input = cv2.imread(image)
    #print(input)

    pred = handler.detect(input)
    print("Pred: ", pred)

    img = handler.visualize(pred, input)
    cv2.imshow('result', img)
    cv2.waitKey(0)