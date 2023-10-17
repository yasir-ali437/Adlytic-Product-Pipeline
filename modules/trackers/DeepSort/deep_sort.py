import numpy as np
from modules.trackers.DeepSort.deep.feature_extractor import Extractor
from modules.trackers.DeepSort.sort.preprocessing import non_max_suppression
from modules.trackers.DeepSort.sort.nn_matching import NearestNeighborDistanceMetric
from modules.trackers.DeepSort.sort.detection import Detection
from modules.trackers.DeepSort.sort.tracker import Tracker
import yaml as yaml
import datetime 

def read_model_path_args(model_name):
    # Read the args to run from the yaml file
    with open("./config.yaml") as f:
        headers = yaml.load_all(f, Loader=yaml.FullLoader)
        for header in headers:
            path = header['model_paths'][model_name]
    return path

def read_skill_args(skill_name):
    # Read the args to run from the yaml file
    with open("./config.yaml") as f:
        headers = yaml.load_all(f, Loader=yaml.FullLoader)
        for header in headers:
            args = header['skill_args'][skill_name]
    return args

class TrackedObject:
    def __init__(self, tlwh, track_id, class_id):
        self.tlwh = tlwh
        self.track_id = track_id
        self.class_id = class_id

class DeepSort():

    def __init__(self):
        self.args = read_skill_args('deep_sort')
        self.extractor = Extractor(read_model_path_args('deep_sort_tracker'), self.args['use_cuda'])  
        self.metric = NearestNeighborDistanceMetric("cosine", self.args['max_cosine_dist'], self.args['nn_budget'])
        self.tracker = Tracker(self.metric)
        self.Tracked_Objects = []

    def _txtybxby_to_cxcywh(self, x1, y1, x2, y2):
        cx = (x1+x2)/2
        w = x2-x1
        cy = (y1+y2)/2
        h = y2-y1
        return cx, cy, w, h

    def _cxcywh_to_tlwh(self, bbox_cxcywh):
        bbox_cxcywh[:, 0] = bbox_cxcywh[:, 0] - bbox_cxcywh[:, 2]/2.
        bbox_cxcywh[:, 1] = bbox_cxcywh[:, 1] - bbox_cxcywh[:, 3]/2.
        bbox_tlwh = bbox_cxcywh
        return bbox_tlwh

    def _tlwh_to_txtybxby(self, bbox_tlwh, width, height):
        x, y, w, h = bbox_tlwh
        tx = max(int(x), 0)
        bx = min(int(x+w), width-1)
        ty = max(int(y), 0)
        by = min(int(y+h), height-1)
        return tx, ty, bx, by

    def _cxcywh_to_txtybxby(self, bbox_cxcywh, width, height):
        xc, yc, w, h = bbox_cxcywh
        tx = max(int(xc-w/2), 0)
        bx = min(int(xc+w/2), width-1)
        ty = max(int(yc-h/2), 0)
        by = min(int(yc+h/2), height-1)
        return tx, ty, bx, by

    def _tlwh_to_cxcywh(self, bbox_tlwh, width, height):
        x, y, w, h = bbox_tlwh
        x1 = max(int(x), 0)
        x2 = min(int(x+w), width-1)
        y1 = max(int(y), 0)
        y2 = min(int(y+h), height-1)
        cx = (x1+x2)/2
        w = x2-x1
        cy = (y1+y2)/2
        h = y2-y1
        return cx, cy, w, h

    def preprocess(self, detections):
        bbox_xcycwhs = []
        confs = []
        class_name = []

        for det in detections:
            bbox_xcycwhs.append(np.array(self._tlwh_to_cxcywh(det[:4], self.width, self.height)))   
            confs.append(np.array(det[5]))
            class_name.append(det[4])

        return np.array(bbox_xcycwhs), np.array(confs), class_name

    def infer(self, detections, ori_img, cached_features=None):
        self.Tracked_Objects = []
        self.height, self.width = ori_img.shape[0], ori_img.shape[1]
        bbox_xywh, confidences, class_name = self.preprocess(detections)

        if not cached_features:
            features = self._get_features(bbox_xywh, ori_img)
        else:
            features = cached_features

        bbox_tlwh = self._cxcywh_to_tlwh(bbox_xywh)

        detections = [Detection(bbox_tlwh[i], conf, class_name[i], features[i]) for i, conf in enumerate(
            confidences) if conf > self.args['min_conf_thresh']]

        # run on non-maximum supression
        boxes = np.array([d.tlwh for d in detections])
        scores = np.array([d.confidence for d in detections])
        classes = np.array([d.class_name for d in detections])

        indices = non_max_suppression(boxes, classes, self.args['max_nms_iou'], scores)
        detections = [detections[i] for i in indices]

        # update tracker
        self.tracker.predict()

        # tracker.update returns features...
        self.tracker.update(detections)

        # output bbox identities
        for track in self.tracker.tracks:
   
            if not track.is_confirmed() or track.time_since_update > 1:
                continue
            box = track.to_tlwh()
            track_id = track.track_id
            class_name = track.get_class()

            tracked_obj = TrackedObject(box, track_id, class_name)
            self.Tracked_Objects.append(tracked_obj)

        return self.Tracked_Objects

    def _get_features(self, bbox_xywh, ori_img):
        im_crops = []
        for box in bbox_xywh:
            x1, y1, x2, y2 = self._cxcywh_to_txtybxby(box, self.width, self.height)
            im = ori_img[y1:y2, x1:x2]
            im_crops.append(im)

        if im_crops:
            features = self.extractor(im_crops)
        else:
            features = np.array([])

        return features