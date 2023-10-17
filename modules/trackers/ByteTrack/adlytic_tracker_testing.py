import numpy as np
import argparse
from modules.trackers.ByteTrack.byte_tracker import BYTETracker
from memory import Memory
from helper import Helper as hlp
from enums import COLOR as cl, GENERAL as gnrl
import time
import datetime
from objects import Objects as obj
from datetime import timedelta
import cv2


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


    def process_detections(self, detections):
        processed_detections = []
        for detection in detections:
            #print("Detection in tracker: ", detection)
            # use for torch detector
            #tlwh = detection[:4]

            # use for trt detector
            tlbr = detection[:4]

            class_id= detection[4]
            score = detection[5]

            # use for torch detector
            #tlbr = self.to_tlbr(tlwh)

            tlbr = np.append(tlbr, score)
            tlbr = np.append(tlbr, class_id)
            processed_detections.append(tlbr)

        processed_detections = np.array(processed_detections)
        return processed_detections


    def track(self, detections):
        #t1=time.time()
        processed_detections = self.process_detections(detections=detections)
        if len(processed_detections):
            track_bbs_ids = self.byte_tracker.update(processed_detections, self.in_img_size, self.out_img_size)
        else:
            track_bbs_ids=[]

        return track_bbs_ids
        #print("total time:", time.time()- t1)

    def write_person_objects(self, tracked_people, cid):
        person_objects = dict()
        global_person_objects = dict()

        #print("Video timestamp in write object: ", self.data[gnrl.VIDEO_TIMESTAMP])

        for track in tracked_people:
            identity = track.track_id
            #time_now = str(datetime.datetime.now()).replace(' ', 'T') + 'Z'
            time_now = self.video_time_stamp
            #print("Time now: ", time_now)

            person_info = obj.create_person_object(cid, id=identity, T=time_now, MK=-1, EMP=0)
            person_objects[identity] = person_info

            global_person_objects[self.data[gnrl.FRAME_COUNT]] = person_objects

        self.data[gnrl.PERSON_OBJECTS] = person_objects
        self.data[gnrl.GLOBAL_PERSON_OBJECTS].update(global_person_objects)

    def apply(self):        
        #print("Video fps in write object: ",  self.data[gnrl.VIDEO_FPS])

        self.data[gnrl.FRAME_COUNT] += 1
        #print("Frame number: ", self.data[gnrl.FRAME_COUNT])

        cid = self.data[gnrl.CID]
        #print("CID: ", cid)

        if self.data[gnrl.FRAME_COUNT] == 1:
            self.video_time_stamp = self.data[gnrl.VIDEO_TIMESTAMP]

        self.video_time_stamp += timedelta(seconds=(1/(self.data[gnrl.VIDEO_FPS])))

        #print("Video timestamp: ", self.video_time_stamp)

        detections = self.data[gnrl.DETECTIONS]
        #detections = self.process_detections(detections)

        '''
        # -----------------------------------------------------------------
        mapper = {0: "Male", 1: "Female"}
        for i in detections:
            #print(i)

            p1, p2 = (int(i[0]), int(i[1])), (int(i[0] + i[2]), int(i[1] + i[3]))
            cv2.rectangle(self.data[gnrl.CURRENT_FRAME], p1, p2, (0,0,255) , thickness=2, lineType=cv2.LINE_AA)

            label = mapper[int(i[4])]
            cv2.putText(self.data[gnrl.CURRENT_FRAME], label, (int(i[0]), int(i[1]) - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)
                
        cv2.imshow('Frame', self.data[gnrl.CURRENT_FRAME])
        cv2.waitKey(1)
        # -----------------------------------------------------------------------
        '''
        
        #print("DETS: ", detections)

        tracked_people  = self.track(detections)
        #print("Tracker Time: ", time.time() - t0)
        self.data[gnrl.TRACKED_OBJECTS] = tracked_people
        bboxes, class_ids =  hlp.tpeople_to_dict(tracked_people)
        #print(bboxes, class_ids)

        '''
        mapper = {0: "Male", 1: "Female"}

        for item in bboxes.items():
            print(item)
            print(item[0], item[1])

            i = item[1]

            p1, p2 = (int(i[0]), int(i[1])), (int(i[2]), int(i[3]))
            cv2.rectangle(self.data[gnrl.CURRENT_FRAME], p1, p2, (0,0,255) , thickness=2, lineType=cv2.LINE_AA)

            label = mapper[int(class_ids[item[0]])]
            cv2.putText(self.data[gnrl.CURRENT_FRAME], label, (int(i[0]), int(i[1]) - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)
                
        cv2.imshow('Frame', self.data[gnrl.CURRENT_FRAME])
        cv2.waitKey(1)
        '''
        
        self.data[gnrl.TRACKED_PEOPLE] = bboxes
        self.data[gnrl.CLASS_IDS] = class_ids

        self.write_person_objects(tracked_people, cid)
        