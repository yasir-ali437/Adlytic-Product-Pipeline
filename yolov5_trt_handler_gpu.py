import cv2
import numpy as np
import torch

from detect_tensorrt_backend_gpu import DetectTensorRTBackend
from yolov5.utils.torch_utils import select_device
from yolov5.utils.general import non_max_suppression, scale_boxes
from helper import Helper as hlp

def letterbox(im, new_shape=(640, 640), color=(114, 114, 114), auto=True, scaleFill=False, scaleup=True, stride=32):
    # Resize and pad image while meeting stride-multiple constraints
    shape = im.shape[:2]  # current shape [height, width]
    if isinstance(new_shape, int):
        new_shape = (new_shape, new_shape)

    # Scale ratio (new / old)
    r = min(new_shape[0] / shape[0], new_shape[1] / shape[1])
    if not scaleup:  # only scale down, do not scale up (for better val mAP)
        r = min(r, 1.0)

    # Compute padding
    ratio = r, r  # width, height ratios
    new_unpad = int(round(shape[1] * r)), int(round(shape[0] * r))
    dw, dh = new_shape[1] - new_unpad[0], new_shape[0] - new_unpad[1]  # wh padding
    if auto:  # minimum rectangle
        dw, dh = np.mod(dw, stride), np.mod(dh, stride)  # wh padding
    elif scaleFill:  # stretch
        dw, dh = 0.0, 0.0
        new_unpad = (new_shape[1], new_shape[0])
        ratio = new_shape[1] / shape[1], new_shape[0] / shape[0]  # width, height ratios

    dw /= 2  # divide padding into 2 sides
    dh /= 2

    if shape[::-1] != new_unpad:  # resize
        im = cv2.resize(im, new_unpad, interpolation=cv2.INTER_LINEAR)
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    im = cv2.copyMakeBorder(im, top, bottom, left, right, cv2.BORDER_CONSTANT, value=color)  # add border
    return im, ratio, (dw, dh)


class YOLOV5_TRT_Handler:
    def __init__(self, 
        weights,
        device='0',
        stride=32, 
        classes = None,
        agnostic_nms = False,
        max_det = 1000
    ):
        self.imgsz = hlp.read_skill_args('yolov5')['img_size']
        #self.device = hlp.get_device(device)
        self.device = select_device(device='0')
        #self.device = device
        self.stride = stride
        self.conf_thres = hlp.read_skill_args('yolov5')['conf_thres']
        self.iou_thres = hlp.read_skill_args('yolov5')['iou_thres']
        self.classes = classes
        self.agnostic_nms = agnostic_nms
        self.max_det = max_det

        self.model = DetectTensorRTBackend(w=weights, device=self.device)
        self.model.warmup()
        
    def preprocess(self, img0):
        img = letterbox(img0, self.imgsz, stride=self.stride, auto=False)[0]
        # Convert
        img = img.transpose((2, 0, 1))[::-1]  # HWC to CHW, BGR to RGB
        img = np.ascontiguousarray(img)
    
        im = torch.from_numpy(img).to(self.device)
        im = im.half() if self.model.fp16 else im.float()  # uint8 to fp16/32
        im /= 255  # 0 - 255 to 0.0 - 1.0
        if len(im.shape) == 3:
            im = im[None]  # expand for batch dim
            
        return im 
    
    def postprocess(self, pred, im, img0):
        # Process predictions
        det = pred[0]
        if len(det):
            # Rescale boxes from img_size to im0 size
            det[:, :4] = scale_boxes(im.shape[2:], det[:, :4], img0.shape).round() 
            #det[:, [4, 5]] = det[:, [5, 4]]
        
        return pred
    
    def visualize(self, pred, img0):
        # Process predictions
        det = pred[0]

        if len(det):
            for *xyxy, conf, cls in reversed(det):
                #label = self.mapping[int(cls.item())]
                print(cls, conf)
                label = str(int(cls.item()))
                box = xyxy
                p1, p2 = (int(box[0]), int(box[1])), (int(box[2]), int(box[3]))
                # print("bbox_coordinates", p1, p2)
                cv2.rectangle(img0, p1, p2, color=(0,255,0), thickness=1, lineType=cv2.LINE_AA)
                cv2.putText(img0, label, (p1[0], p1[1] - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)

    def detect(self, img0, visualize =False):
        im = self.preprocess(img0)
        pred = self.model(im)
        pred = non_max_suppression(pred, self.conf_thres, self.iou_thres, self.classes, self.agnostic_nms, max_det=self.max_det)
        pred = self.postprocess(pred, im, img0)

        if visualize:
            img0_vis = img0.copy()
            self.visualize(pred=pred, img0=img0_vis)
            cv2.imshow("detections", img0_vis)
            cv2.waitKey(0)

        return pred


if __name__ == "__main__":
    #weights = "./weights/yolov5s_fp16.engine"
    weights = "./weights/yolov5s-stile-tag-detector-dha-day-included-04-11-2022.engine"

    device = select_device(device='0')
    yolov5_trt_handler = YOLOV5_TRT_Handler(weights=weights, device=device)

    #img0 = cv2.imread("zidane.jpg")
    img0 = cv2.imread("tag.jpg")

    pred = yolov5_trt_handler.detect(img0, visualize=True)   

