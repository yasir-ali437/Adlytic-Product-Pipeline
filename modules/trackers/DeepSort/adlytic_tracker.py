import numpy as np
from memory import Memory
from helper import Helper as hlp
from enums import COLOR as cl, GENERAL as gnrl
import time
import datetime
from objects import Objects as obj
from modules.trackers.DeepSort.deep_sort import DeepSort

class Adlytic_Tracker_DeepSort():

    def __init__(self, stream_id):
        self.stream_id      = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)  
        self.deepsort_tracker   = DeepSort()

    def track(self, detections):
        self.frame = self.data[gnrl.CURRENT_FRAME].copy()
        track_bbs_ids = self.deepsort_tracker.infer(detections=detections, ori_img=self.frame, cached_features=None)
        return track_bbs_ids

    def write_person_objects(self, tracked_people):
        person_objects = dict()
        for track in tracked_people:
            identity = track.track_id
            time_now = str(datetime.datetime.now()).replace(' ', 'T') + 'Z'
            person_info = obj.create_person_object(id=identity, T=time_now, MK=-1, EMP=0)
            person_objects[identity] = person_info

        self.data[gnrl.PERSON_OBJECTS] = person_objects

    def apply(self):
        detections = self.data[gnrl.DETECTIONS]
        # print("detections", type(detections))

        tracked_people  = self.track(detections)
        # print("tracklets", type(tracked_people))

        self.data[gnrl.TRACKED_OBJECTS] = tracked_people
        bboxes, class_ids =  hlp.tpeople_to_dict(tracked_people)
        self.data[gnrl.TRACKED_PEOPLE] = bboxes
        self.data[gnrl.CLASS_IDS] = class_ids

        self.write_person_objects(tracked_people)