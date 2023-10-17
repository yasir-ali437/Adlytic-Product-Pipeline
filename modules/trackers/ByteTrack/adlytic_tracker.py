import numpy as np
from modules.trackers.ByteTrack.byte_tracker import BYTETracker
from memory import Memory
from helper import Helper as hlp
from enums import GENERAL as gnrl
from objects import Objects as obj
from datetime import timedelta


class Adlytic_YoloX_CPP_ByteTrack():
    def __init__(self, stream_id, in_img_size, out_img_size):
        self.stream_id      = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)  

        self.track_thresh = hlp.read_skill_args('byte_track')['track_thresh']
        self.track_buffer = hlp.read_skill_args('byte_track')['track_buffer']
        self.match_thresh = hlp.read_skill_args('byte_track')['match_thresh']
        self.min_box_area = hlp.read_skill_args('byte_track')['min-box-area']
        self.mot20 = hlp.read_skill_args('byte_track')['mot20']

        self.byte_tracker   = BYTETracker(self.track_thresh, self.track_buffer, self.match_thresh, self.min_box_area, self.mot20)
        self.in_img_size    = in_img_size
        self.out_img_size   = out_img_size

    def to_tlbr(self, tlwh):
        tlbr = np.empty(4)
        xmin = float(tlwh[0])
        ymin = float(tlwh[1])
        tlbr[0] = int(round(xmin, 0))
        tlbr[1] = int(round(ymin, 0))
        tlbr[2] = int(round(xmin + float(tlwh[2]) - 1., 0))
        tlbr[3] = int(round(ymin + float(tlwh[3]) - 1., 0))
        return tlbr

    # for cpu nms trt/torch handler
    def process_detections(self, detections):
        processed_detections = []

        for detection in detections:
            tlbr = detection[:4]

            score = detection[4]
            class_id= detection[5]

            tlbr = np.append(tlbr, score)
            tlbr = np.append(tlbr, class_id)
            processed_detections.append(tlbr)

        processed_detections = np.array(processed_detections)
        return processed_detections
    
    # for gpu trt handler
    def process_detections_gpu(self, detections):
        processed_detections = []

        for detection in detections:
            detection = detection.cpu()

            tlbr = detection[:4]

            class_id= detection[5]
            score = detection[4]

            tlbr = np.append(tlbr, score)
            tlbr = np.append(tlbr, class_id)
            processed_detections.append(tlbr)

        processed_detections = np.array(processed_detections)
        return processed_detections

    def track(self, detections):
        track_bbs_ids = []

        if len(detections):
            processed_detections = self.process_detections(detections=detections)  # for cpu nms trt/torch handler
            #processed_detections = self.process_detections_gpu(detections=detections[0])  # for gpu trt handler

            if len(processed_detections):
                track_bbs_ids = self.byte_tracker.update(processed_detections, self.in_img_size, self.out_img_size)
            else:
                track_bbs_ids=[]

        return track_bbs_ids

    def write_person_objects(self, tracked_people, cid):
        person_objects = dict()
        #global_person_objects = dict()

        for track in tracked_people:
            identity = track.track_id
            #time_now = str(datetime.datetime.now()).replace(' ', 'T') + 'Z'
            time_now = self.video_time_stamp
            #print("Time now: ", time_now)

            person_info = obj.create_person_object(cid, id=identity, T=time_now, MK=-1, EMP=0)
            person_objects[identity] = person_info

            #global_person_objects[self.data[gnrl.FRAME_COUNT]] = person_objects

        self.data[gnrl.PERSON_OBJECTS] = person_objects
        #self.data[gnrl.GLOBAL_PERSON_OBJECTS].update(global_person_objects)

    def apply(self):        
        self.data[gnrl.FRAME_COUNT] += 1
        
        detections = self.data[gnrl.DETECTIONS]

        tracked_people  = self.track(detections)
        self.data[gnrl.TRACKED_OBJECTS] = tracked_people
        bboxes, class_ids =  hlp.tpeople_to_dict(tracked_people)

        self.data[gnrl.TRACKED_PEOPLE] = bboxes
        self.data[gnrl.CLASS_IDS] = class_ids

        #self.write_person_objects(tracked_people, cid)
        