import sys
sys.path.append("..")

from skill import Skill
from shapely.geometry import Point, Polygon
from statistics import mode 
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer
from memory import Memory
from pathlib import Path
import numpy as np
import cv2
from collections import defaultdict
import json

class Entry_Exit_Module(Skill):

    def __init__(self, stream_id):
        self.stream_id = stream_id

        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)

        self.visualizer = Visualizer(stream_id)

        self.json_data = []
        self.track_data = []

        self.frame_count = 0

        # video_width = 512
        # video_height = 512
        # size = (video_width, video_height)
        # fourcc = cv2.VideoWriter_fourcc(*'MPEG')
   
        # self.write_video = cv2.VideoWriter('tracker-output-unze.avi', fourcc, 25, size)

        self.jsonFile = open("/opt/test.json", "w")

    def update_entry_exit_stats(self, frame, tracked_objects, momentum_term = 0.3):

        self.frame_count += 1

        self.current_tracks = []
        self.track_data = []
        self.json_data = []

        # Add all track ids in dt to current_tracks dict
        for track in tracked_objects:
            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            #print(xmin, ymin, xmax, ymax)

            track_id = track.track_id

            # For writing to json
            bbox_coords = [xmin, ymin, xmax, ymax]
            self.track_data.append({track_id: bbox_coords})

        self.json_data.append({self.frame_count: self.track_data})
        #self.json_data.append(self.track_data)
        #print(self.json_data)

    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME].copy()
        #frame = cv2.resize(frame, (512, 512))

        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]

        self.update_entry_exit_stats(frame, tracked_objects)

        json_object = json.dumps(self.json_data, indent=2)
        self.jsonFile.write(json_object)
        #self.jsonFile.close()

        # # with open('/opt/unze_frame_information.json', mode='w') as f:
        # #       f.write(json_object)

        #self.visualizer.show_custom_enx(frame, self.write_video, self.data)

        #self.visualizer.show_trackids_bboxes(frame, self.write_video, self.data)
        
        #return frame
        #return self.json_data