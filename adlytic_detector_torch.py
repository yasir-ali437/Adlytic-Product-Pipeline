import time
import cv2
import torch
import numpy as np

from yolov5.models.experimental import attempt_load
from yolov5.utils.general import non_max_suppression, scale_boxes
from yolov5.utils.torch_utils import select_device, time_sync

from helper import Helper as hlp

class Adlytic_Yolov5_Detector():
 
    def __init__(self, model_path):
        self.model_path = model_path

        self.device = select_device('0')
        self.model = attempt_load(self.model_path, device=self.device)

        self.model.eval()
        self.model.cuda()

        self.stride = int(self.model.stride.max())
        self.auto = True

        self.img_size = hlp.read_skill_args('yolov5')['img_size']
        self.conf_thres = hlp.read_skill_args('yolov5')['conf_thres']
        self.iou_thres = hlp.read_skill_args('yolov5')['iou_thres']

    def load_image(self, img):
        img0 = img

        # Padded resize
        img = self.letterbox(img0, self.img_size, stride=self.stride, auto=self.auto)[0]

        # Convert
        img = img.transpose((2, 0, 1))[::-1]  # HWC to CHW, BGR to RGB
        img = np.ascontiguousarray(img)

        return img, img0

    def letterbox(self, im, new_shape=(640, 640), color=(114, 114, 114), auto=True, scaleFill=False, scaleup=True, stride=32):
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


    @torch.no_grad()
    def infer(self, img):
    
        dataset = self.load_image(img)
        output = []

        img = dataset[0]
        im0s = dataset[1]

        img = torch.from_numpy(img).to(self.device)

        img = img / 255.0  # 0 - 255 to 0.0 - 1.0
        if len(img.shape) == 3:
            img = img[None]

        # Inference
        #t1 = time_sync()
        pred = self.model(img)[0]

        # NMS
        pred = non_max_suppression(pred, self.conf_thres, self.iou_thres)
        #t2 = time_sync()

        #print("Inference time: ", t2 - t1)

        # Process predictions
        for i, det in enumerate(pred):

            im0, frame = im0s.copy(), getattr(dataset, 'frame', 0)

            if len(det):
                # Rescale boxes from img_size to im0 size
                det[:, :4] = scale_boxes(img.shape[2:], det[:, :4], im0.shape).round()

                # Extract detection values
                for *xyxy, conf, cls in reversed(det):

                    # Bounding box coordinates
                    x1 = int(xyxy[0])
                    y1 = int(xyxy[1])
                    x2 = int(xyxy[2])
                    y2 = int(xyxy[3])

                    # x, y, w, h, cls, conf
                    #output.append([x1, y1, x2-x1, y2-y1, int(cls.item()), conf.item()])

                    # x1, y1, x2, y2, conf, cls
                    output.append([x1, y1, x2, y2, conf.item(), int(cls.item())])

        return output

if __name__ == "__main__":
    img = cv2.imread("tag.jpg")
    model_path="./weights/yolov5s-kd-v5x-crowdhuman-adlytic-gender-22-Feb-2022.pt"

    yolov5 = Adlytic_Yolov5_Detector(model_path)

    output = yolov5.infer(img)

    for i in output:
        print(i)

        #p1, p2 = (int(i[0]), int(i[1])), (int(i[2] + i[0]), int(i[3] + i[1]))
        p1, p2 = (int(i[0]), int(i[1])), (int(i[2]), int(i[3]))
        cv2.rectangle(img, p1, p2, (0,0,255) , thickness=2, lineType=cv2.LINE_AA)

    cv2.imwrite("test_output.jpg", img)
