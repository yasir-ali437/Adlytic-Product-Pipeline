from collections import OrderedDict, namedtuple

import cv2
import numpy as np
import torch
import torch.nn as nn

from yolov5.utils.augmentations import letterbox
from yolov5.utils.torch_utils import select_device
from yolov5.utils.general import (LOGGER, check_version, non_max_suppression, scale_boxes)


class DetectTensorRTBackend(nn.Module):
    def __init__(self, w='yolov5s.engine', device=torch.device('cpu'), dnn=False, data=None, fp16=False, fuse=True):
        super().__init__()
        LOGGER.info(f'Loading {w} for TensorRT inference...')
        import tensorrt as trt  # https://developer.nvidia.com/nvidia-tensorrt-download
        check_version(trt.__version__, '7.0.0', hard=True)  # require tensorrt>=7.0.0
        if device.type == 'cpu':
            device = torch.device('cuda:0')
        Binding = namedtuple('Binding', ('name', 'dtype', 'shape', 'data', 'ptr'))
        logger = trt.Logger(trt.Logger.INFO)
        with open(w, 'rb') as f, trt.Runtime(logger) as runtime:
            model = runtime.deserialize_cuda_engine(f.read())
        context = model.create_execution_context()
        bindings = OrderedDict()
        output_names = []
        fp16 = False  # default updated below
        dynamic = False
        for i in range(model.num_bindings):
            name = model.get_binding_name(i)
            dtype = trt.nptype(model.get_binding_dtype(i))
            if model.binding_is_input(i):
                if -1 in tuple(model.get_binding_shape(i)):  # dynamic
                    dynamic = True
                    context.set_binding_shape(i, tuple(model.get_profile_shape(0, i)[2]))
                if dtype == np.float16:
                    fp16 = True
            else:  # output
                output_names.append(name)
            shape = tuple(context.get_binding_shape(i))
            im = torch.from_numpy(np.empty(shape, dtype=dtype)).to(device)
            bindings[name] = Binding(name, dtype, shape, im, int(im.data_ptr()))
        binding_addrs = OrderedDict((n, d.ptr) for n, d in bindings.items())
        batch_size = bindings['images'].shape[0]  # if dynamic, this is instead max batch size

        self.__dict__.update(locals())  # assign all variables to self

    def forward(self, im):
        # YOLOv5 MultiBackend inference

        if self.dynamic and im.shape != self.bindings['images'].shape:
            i = self.model.get_binding_index('images')
            self.context.set_binding_shape(i, im.shape)  # reshape if dynamic
            self.bindings['images'] = self.bindings['images']._replace(shape=im.shape)
            for name in self.output_names:
                i = self.model.get_binding_index(name)
                self.bindings[name].data.resize_(tuple(self.context.get_binding_shape(i)))
        s = self.bindings['images'].shape
        assert im.shape == s, f"input size {im.shape} {'>' if self.dynamic else 'not equal to'} max model size {s}"
        self.binding_addrs['images'] = int(im.data_ptr())
        self.context.execute_v2(list(self.binding_addrs.values()))
        y = [self.bindings[x].data for x in sorted(self.output_names)]

        # if isinstance(y, (list, tuple)):
        #     return self.from_numpy(y[0]) if len(y) == 1 else [self.from_numpy(x) for x in y]
        # else:
        #     return self.from_numpy(y)
        
        if isinstance(y, np.ndarray):
            y = torch.tensor(y, device=self.device)

        return y

    def warmup(self, imgsz=(1, 3, 640, 640)):
        # Warmup model by running inference once
        if (self.device.type != 'cpu' or self.triton):
            im = torch.empty(*imgsz, dtype=torch.half if self.fp16 else torch.float, device=self.device)  # input
            self.forward(im)  # warmup

        print(f'Warmup completed...')
        #LOGGER.info(f'Warmup completed...')


if __name__ == "__main__":
    weights = "./weights/yolov5s_fp16.engine"
    device = select_device(device='0')
    model = DetectTensorRTBackend(w=weights, device=device)

    # stride, names, pt = model.stride, model.names, model.pt

    model.warmup()
    img0 = cv2.imread("zidane.jpg")

    imgsz=(640, 640)
    stride = 32
    img = letterbox(img0, imgsz, stride=stride, auto=False)[0]

    # Convert
    img = img.transpose((2, 0, 1))[::-1]  # HWC to CHW, BGR to RGB
    img = np.ascontiguousarray(img)

    im = torch.from_numpy(img).to(device)
    im = im.half() if model.fp16 else im.float()  # uint8 to fp16/32
    im /= 255  # 0 - 255 to 0.0 - 1.0
    if len(im.shape) == 3:
        im = im[None]  # expand for batch dim

    pred = model(im)
    print(pred.shape)

    conf_thres=0.25
    iou_thres=0.45
    classes = None
    agnostic_nms=False
    max_det = 1000
    pred = non_max_suppression(pred, conf_thres, iou_thres, classes, agnostic_nms, max_det=max_det)
    print(pred)

    # Process predictions
    for i, det in enumerate(pred):  # per image
        gn = torch.tensor(img0.shape)[[1, 0, 1, 0]]  # normalization gain whwh
        if len(det):
            # Rescale boxes from img_size to im0 size
            det[:, :4] = scale_boxes(im.shape[2:], det[:, :4], img0.shape).round()

            print(det)

            for *xyxy, conf, cls in reversed(det):
                print(xyxy, conf, cls)
                box = xyxy
                p1, p2 = (int(box[0]), int(box[1])), (int(box[2]), int(box[3]))
                cv2.rectangle(img0, p1, p2, color=(0,0,0), thickness=1, lineType=cv2.LINE_AA)

    cv2.imshow('img0', img0)
    cv2.waitKey(0)