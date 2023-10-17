#from ctypes import sizeof
#import os
#import cv2
#import numpy as np
#from os import listdir
#from os.path import isfile, join
#import datetime
import time
from shapely.geometry import Point, Polygon
from skill import Skill
from memory import Memory
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer


class Zonal_Footfall_Dwell_Module(Skill):

    def __init__(self, stream_id):

        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)
        self.dt_region = self.data[gnrl.POLYGON].get('dt')
        self.sec_id, self.dt_region = self.extract_dwell_regions(self.dt_region)
        self.last_count = 0
        self.dwell_region_times_list = []
        self.visualizer = Visualizer(stream_id)

    def extract_dwell_regions(self, dt_regions): # this function is tailor-made for a single entry-exit region pair, can be extended for multiple regions

        dt_region = dt_regions[0]

        cam = dt_region.get('cam') # entry region coordinates
        sec_id = dt_region.get('sec_id') # entry region coordinates

        x_en = []
        y_en = []

        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        p_en = Polygon(list(zip(x_en, y_en))) # entry region polygon

        return sec_id, p_en

    def update_dwell_stats_zonal_single_region(self, tracked_objects):
        region_count = 0

        for track in tracked_objects:

            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            lower_center = (((xmax - xmin)/2) + xmin, ymax) 
            lower_center = Point(lower_center)
            identity = track.track_id

            if self.dt_region.contains(lower_center):
                region_count += 1

            person_info = self.data[gnrl.PERSON_OBJECTS][identity]

        if self.last_count < region_count: #If new person added in dwell_region
            person_added = region_count - self.last_count

            for i in range(person_added):
                self.dwell_region_times_list.append(time.time())

        elif self.last_count  > region_count or region_count == 0: #If someone left the dwell_region
            if len(self.dwell_region_times_list) > 0:
                dwell_seconds =  time.time() - self.dwell_region_times_list.pop(0)

                if dwell_seconds > 2:
                    person_info[gnrl.dt] = round(dwell_seconds, 2)
                    person_info[gnrl.sec] = self.sec_id
                    person_info[gnrl.SKILL] = 'dwelltime'
                    self.data[gnrl.DATA][-1] = person_info
     

        self.last_count = region_count

    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        self.update_dwell_stats_zonal_single_region(tracked_objects)
        self.visualizer.show_custom_dt(frame, self.data)
        return frame
